"""Task specs, the registry, and the @defer decorator."""
from __future__ import annotations

import functools
import json
from dataclasses import dataclass, field
from typing import Any, Callable, Optional


@dataclass(frozen=True)
class TaskSpec:
    """Static definition of a deferred task."""

    name: str
    fn: Callable[..., Any]
    retries: int = 3
    timeout: Optional[float] = None
    queue: str = "default"


@dataclass
class Task:
    """A scheduled invocation of a task, as persisted in the store."""

    id: int
    name: str
    args: tuple = ()
    kwargs: dict = field(default_factory=dict)
    state: str = "pending"  # pending | running | done | failed | dead
    attempts: int = 0
    run_at: float = 0.0
    result: Optional[str] = None
    error: Optional[str] = None

    def result_value(self, timeout: Optional[float] = None):
        """Block until the task finishes and return its deserialized result."""
        from .store import get_store
        from .scheduler import wait_for_task
        return wait_for_task(self.id, timeout=timeout)

    @property
    def ok(self) -> bool:
        return self.state == "done"


_REGISTRY: dict[str, TaskSpec] = {}


def register(spec: TaskSpec) -> TaskSpec:
    _REGISTRY[spec.name] = spec
    return spec


def get_spec(name: str) -> TaskSpec:
    try:
        return _REGISTRY[name]
    except KeyError:
        raise KeyError(f"task {name!r} is not registered; import the module that defines it")


def enqueue(name: str, args=(), kwargs=None) -> Task:
    from .store import get_store
    spec = get_spec(name)
    return get_store().insert(
        name=name,
        args_json=json.dumps(list(args)),
        kwargs_json=json.dumps(kwargs or {}),
        run_at=_now(),
        queue=spec.queue,
    )


def _now():
    import time
    return time.time()


def defer(fn: Optional[Callable] = None, *, name: Optional[str] = None,
          retries: int = 3, timeout: Optional[float] = None, queue: str = "default"):
    """Mark a function as a deferred task.

    Usage::

        @defer
        def work(x): ...

        @defer(retries=5, timeout=30, queue="emails")
        def send(x): ...

    The decorated object stays callable (runs inline) and gains a `.delay()`
    method that schedules it in the background.
    """

    def wrap(f: Callable) -> Callable:
        spec = register(TaskSpec(
            name=name or f.__name__, fn=f, retries=retries,
            timeout=timeout, queue=queue,
        ))

        @functools.wraps(f)
        def wrapper(*args, **kwargs):
            return spec.fn(*args, **kwargs)

        def delay(*args, **kwargs):
            return enqueue(spec.name, args=args, kwargs=kwargs)

        wrapper.delay = delay
        wrapper.spec = spec
        return wrapper

    if fn is None:
        return wrap
    return wrap(fn)


def _guard_reimport(name: str) -> None:
    """No-op guard kept for symmetry with the store reimport path."""
