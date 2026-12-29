# Usage guide

## Defining tasks

Any function can become a task:

```python
from deferloom import defer

@defer
def my_task(x):
    return x * 2
```

Options: `retries` (default 3), `timeout` (seconds), `queue` (default),
`name` (defaults to the function name).

## Scheduling

Call `.delay()` to enqueue:

```python
task = my_task.delay(args=(21,))
task.id        # database row id
task.state     # pending | running | done | failed | dead
```

Block for the result when you need it:

```python
value = task.result_value(timeout=60)
```

## Running work

Two modes:

1. **Separate worker process** (recommended for durability):

   ```bash
   deferloom run --queue default
   ```

2. **In-process** (fine for tests and small apps):

   ```python
   from deferloom import Scheduler
   sched = Scheduler()
   sched.start()
   ...
   sched.stop()
   ```

## Async tasks

Task functions may be coroutines. The scheduler detects them and runs each
on its own event loop via `asyncio.run()`, so `await` works as usual:

```python
from deferloom import defer

@defer(queue="io")
async def fetch(url):
    async with httpx.AsyncClient() as client:
        r = await client.get(url)
        return r.status_code

task = fetch.delay("https://example.com")
task.result_value(timeout=30)   # works the same for async tasks
```

Sync functions keep running in the worker thread; the two styles can mix
freely across queues.

## Cron schedules

```python
from deferloom import schedule

@schedule(cron="0 7 * * *")
def morning_job():
    ...
```

Five-field cron: minute hour day-of-month month day-of-week. `*`, lists
(`1,5`), ranges (`10-20`) and steps (`*/15`) are supported.

## Queues

Tasks carry a queue name; run one worker per queue:

```bash
deferloom run --queue emails
deferloom run --queue default
```
