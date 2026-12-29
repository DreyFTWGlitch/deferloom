"""deferloom command line interface."""
from __future__ import annotations

import argparse
import sys
import time


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="deferloom", description="Run and inspect deferred tasks.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    run = sub.add_parser("run", help="run a worker loop")
    run.add_argument("--queue", default="default")
    run.add_argument("--db", default=None)

    status = sub.add_parser("status", help="show task counts by state")
    status.add_argument("--db", default=None)

    prune = sub.add_parser("prune", help="delete finished tasks older than N days")
    prune.add_argument("--days", type=int, default=7)
    prune.add_argument("--db", default=None)

    args = parser.parse_args(argv)

    if args.cmd == "prune" and args.days < 0:
        parser.error("--days must be zero or greater")

    from .store import get_store
    store = get_store(args.db)

    if args.cmd == "run":
        from .scheduler import Scheduler
        sched = Scheduler(queue=args.queue)
        sched.start()
        print(f"deferloom worker running (queue={args.queue}, db={store.path})", flush=True)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            sched.stop()
        return 0

    if args.cmd == "status":
        for state in ("pending", "running", "done", "failed", "dead"):
            n = store.count_state(state)
            print(f"{state:>8}: {n}")
        return 0

    if args.cmd == "prune":
        cutoff = time.time() - args.days * 86400
        n = store.prune(cutoff)
        print(f"pruned {n} tasks older than {args.days} days")
        return 0

    return 1
