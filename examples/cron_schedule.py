"""Cron scheduling: run a job on a wall-clock schedule, re-arming after each run.

@schedule registers the function under the "cron" queue. The scheduler does
not re-insert cron rows automatically, so this example shows the loop:
wait for the run to finish, compute the next boundary from the cron
expression, and enqueue it again.
"""
import time

from deferloom import Scheduler
from deferloom.cron import schedule
from deferloom.store import get_store


@schedule("*/5 * * * *")
def heartbeat():
    print(f"heartbeat at {time.strftime('%H:%M:%S')}")
    return time.time()


def main():
    store = get_store()
    sched = Scheduler(queue="cron")
    sched.start()

    task = heartbeat.delay()  # first run: right now
    while task.state not in ("done", "failed", "dead"):
        time.sleep(0.2)
        task = store.get(task.id)
    print("run finished:", task.state)

    # re-arm for the next cron boundary
    next_run = heartbeat.cron.next_after()
    when = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(next_run))
    print(f"next run at {when}")
    store.insert(
        name=heartbeat.spec.name,
        args_json="[]",
        kwargs_json="{}",
        run_at=next_run,
        queue="cron",
    )
    print("re-armed; a `deferloom run --queue cron` worker will pick it up")

    sched.stop()


if __name__ == "__main__":
    main()
