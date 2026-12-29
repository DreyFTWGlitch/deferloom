# Configuration

deferloom is configured by environment variable or argument; there is no
config file.

| Variable | Default | Meaning |
|---|---|---|
| `DEFERLOOM_DB` | `~/.deferloom/deferloom.db` | SQLite database path |
| `DEFERLOOM_POLL` | `0.25` | Worker poll interval in seconds |

Every subcommand also accepts `--db` to override the path for a single
invocation, which wins over the environment variable:

```bash
deferloom status --db /var/lib/deferloom/prod.db
deferloom prune --days 14 --db /var/lib/deferloom/prod.db
```

The store is created on first use. Point it at a network filesystem with
care: SQLite locking over NFS is fragile; use a local path per worker and a
shared one only on the same host.

## Retries

Each task decides its own retry count. The worker currently re-queues failed
tasks manually; automatic backoff-driven re-scheduling lands with the retry
policy refactor.
