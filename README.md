# Support Tickets API

A local FastAPI and SQLite demo for SonarQube Cloud. Use sample tickets and keep the server on localhost. SQLite creates `tickets.sqlite3` on startup.

## Run it locally [~2 min]

From the repository root with Python 3.13:

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn tickets_api:app
```

Open [Swagger UI](http://127.0.0.1:8000/docs). Expand **POST /tickets**, click **Try it out**, and create a ticket titled `Printer offline`. Then use **GET /tickets** to find it and **PATCH /tickets/{ticket_id}/close** to close it.

## Review and fix a finding [~5 min]

1. Push a commit containing the demo to `master` or open a PR targeting `master`. The existing GitHub Actions workflow scans the Python source.
2. In your SonarQube Cloud project, open **Issues** and filter to `tickets_api.py`. The Python profile lists the rules below as security issues. Compare the message with how the value is actually used.
3. Try a change on a PR, then compare its scan with the baseline. If neither pattern appears, check the Python quality profile and look at **Overall Code** on the baseline scan.

| Review target | Why it's here | Demo change |
| --- | --- | --- |
| `python:S4790` · SHA-1 | The ticket detail response uses a fingerprint as an HTTP cache validator. | Replace `hashlib.sha1` with `hashlib.sha256`, then check that closing a ticket still changes its ETag. |
| `python:S2245` · Pseudorandom routing | Password reset reports go to technical support. Other sample tickets are distributed across queues. The queue grants no access. | Replace `random.choice` with `secrets.choice` and verify that tickets still reach the right queues. |

For a clean comparison, trace the search text in `list_tickets`. It reaches SQLite as a bound parameter, so the query treats it as data.
