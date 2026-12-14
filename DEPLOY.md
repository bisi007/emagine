# Deploy

The Shift Handoff Log runs locally on one machine. There is no hosted
environment and no CI/CD workflow for this project, so nothing here claims a
cloud deployment. The service uses only the Python 3.11+ standard library and
needs no secrets or environment-specific credentials.

## Deployment target

A single local process listening on `127.0.0.1` (localhost only by default),
storing data in one SQLite file. Data survives restarts because it lives in that
file.

## Workflow

Start the service from the repository root:

```bash
python3 -m handoff            # macOS / Linux
python -m handoff             # Windows
```

Defaults: host `127.0.0.1`, port `8080`, database file `handoff.db` in the
current directory. Override with flags or environment variables:

| Setting | Flag | Environment variable | Default |
|---------|------|----------------------|---------|
| Host | `--host` | `HANDOFF_HOST` | `127.0.0.1` |
| Port | `--port` | `HANDOFF_PORT` | `8080` |
| SQLite file | `--db` | `HANDOFF_DB` | `handoff.db` |

Then open <http://127.0.0.1:8080/> for the UI. Stop with Ctrl+C.

API summary (details in `specs/`):

| Method and path | Purpose |
|-----------------|---------|
| `POST /handoffs` | Create an entry (`author`, `severity`, `summary`, optional `timestamp`) |
| `GET /handoffs` | List newest first; filters `since`, `until`, `severity`, `limit` |
| `GET /briefing` | Export a briefing; `since`, `until`, `format` (`markdown` or `json`) |
| `GET /health` | Liveness check |
| `GET /` | Minimal web UI |

## Verification

Run the automated tests (no network, no install step):

```bash
python3 -m unittest discover -s tests -v
```

Smoke checks against a running service (PowerShell users: use `curl.exe`):

```bash
curl -s http://127.0.0.1:8080/health
curl -s -X POST http://127.0.0.1:8080/handoffs \
  -H "Content-Type: application/json" \
  -d '{"author":"alice","severity":"warning","summary":"Queue is backed up"}'
curl -s "http://127.0.0.1:8080/handoffs?severity=warning"
curl -s "http://127.0.0.1:8080/briefing"
```

Expected: `{"status": "ok"}`, an HTTP 201 body with an `id`, a list containing the
new entry, and a markdown briefing for the last 24 hours that includes it.

## Rollback

Stop the process and check out the previous commit or tag. The database file is
not modified by code changes (the schema is created with `CREATE TABLE IF NOT
EXISTS`), so to reset the data, stop the service and delete the `.db` file.

## Linked acceptance criteria

- AC-HANDOFF-CREATE-1, AC-HANDOFF-CREATE-2, AC-HANDOFF-CREATE-3 (`specs/handoff-create.md`)
- AC-HANDOFF-LIST-1, AC-HANDOFF-LIST-2, AC-HANDOFF-LIST-3 (`specs/handoff-list.md`)
- AC-HANDOFF-EXPORT-1, AC-HANDOFF-EXPORT-2 (`specs/handoff-export.md`)
- AC-HANDOFF-UI-1, AC-HANDOFF-UI-2 (`specs/handoff-ui.md`)
