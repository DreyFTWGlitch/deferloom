# Changelog

## [Unreleased]

### Fixed

- `delay()` accepts keyword arguments directly: `task.delay(user_id=7)` works alongside `task.delay(kwargs={...})`.
- `retrying()` with `retries=0` no longer crashes with `None`; retries below 1 now means a single attempt.
- `Store.mark_done()` serializes non-JSON results with `default=str` instead of raising.
- `Cron.next_after()` rewritten on `datetime`: fixes the hour carry when crossing minute 59 and drops the locale-dependent `ctime` roundtrip.
- `retrying()` preserves the wrapped function's metadata via `functools.wraps`.
- `deferloom prune --days` rejects negative values instead of deleting everything.

### Changed

- `enqueue`, `retrying`, `Backoff` and `get_store` are exported from the package root.

## [1.0.0] - 2026-09-06

- Stable task semantics: `pending -> running -> done|failed|dead`.
- `Task.result_value()` blocking API.
- Cron scheduling via `@schedule`.
- CLI: `run`, `status`, `prune`.
- asyncio support for task functions.

## [0.9.0] - 2026-08-14

- Docs site and examples.
- Retry backoff with jitter.
- Per-task queues.

## [0.5.0] - 2026-06-20

- CLI worker (`deferloom run`).
- SQLite persistence, crash-safe re-queueing.
- Thread pool for sync tasks.

## [0.1.0] - 2026-04-11

- Initial scaffold: `@defer` decorator, in-memory scheduler.
