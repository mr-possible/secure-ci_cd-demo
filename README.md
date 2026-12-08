# Support Tickets API

A local FastAPI and SQLite demo for SonarQube Cloud. Use sample tickets and keep the server on localhost. SQLite creates `tickets.sqlite3` on startup.

## 1. SAST with SonarQube Cloud

**Static Application Security Testing (SAST)** examines source code for potential security issues without running the application. Running SAST in CI helps teams **shift left** by surfacing findings while a change is still in review and easier to fix.

The [SonarQube workflow](.github/workflows/sonarqube.yml) runs on pushes to `master`, pull requests targeting `master`, and manual runs. GitHub Actions checks out the repository and runs the Sonar scanner. SonarQube Cloud applies the project's analysis rules and reports findings with source locations so you can review them in context.

- **Quality gates** evaluate scan results against project conditions. GitHub can block merges if the SonarQube check is configured as a required status check. [SonarQube quality gates](https://docs.sonarsource.com/sonarqube-cloud/standards/quality-gates)
- **Pull request decoration** surfaces the quality gate status and can annotate findings on changed lines when the GitHub integration is configured. [SonarQube GitHub integration](https://docs.sonarsource.com/sonarqube-cloud/managing-your-projects/administering-your-projects/devops-platform-integration/github)

### Run it locally [~2 min]

From the repository root with Python 3.13:

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn tickets_api:app
```

Open [Swagger UI](http://127.0.0.1:8000/docs). Expand **POST /tickets**, click **Try it out**, and create a ticket titled `Printer offline`. Then use **GET /tickets** to find it and **PATCH /tickets/{ticket_id}/close** to close it.

### Review and fix a finding [~5 min]

1. Push a commit containing the demo to `master` or open a PR targeting `master`. The existing GitHub Actions workflow scans the Python source.
2. In your SonarQube Cloud project, open **Issues** and filter to `tickets_api.py`. The Python profile lists the rules below as security issues. Compare the message with how the value is actually used.
3. Try a change on a PR, then compare its scan with the baseline. If neither pattern appears, check the Python quality profile and look at **Overall Code** on the baseline scan.

| Review target | Why it's here | Demo change |
| --- | --- | --- |
| `python:S4790` · SHA-1 | The ticket detail response uses a fingerprint as an HTTP cache validator. | Replace `hashlib.sha1` with `hashlib.sha256`, then check that closing a ticket still changes its ETag. |
| `python:S2245` · Pseudorandom routing | Password reset reports go to technical support. Other sample tickets are distributed across queues. The queue grants no access. | Replace `random.choice` with `secrets.choice` and verify that tickets still reach the right queues. |

For a clean comparison, trace the search text in `list_tickets`. It reaches SQLite as a bound parameter, so the query treats it as data.

## 2. Passive DAST with Nuclei

The [Nuclei workflow](.github/workflows/nuclei.yml) starts FastAPI with a temporary SQLite database, saves normal responses from `/docs` and `/tickets`, and checks the saved responses for a missing `X-Content-Type-Options` header.

1. Open **Actions → Nuclei passive DAST → Run workflow**. The workflow also runs on pushes and pull requests targeting `master`.
2. Open the run's **Summary** to see any findings. Download **nuclei-findings** from **Artifacts** for the JSONL report. Findings are reported without failing the job.
3. Open **Security and quality → Code scanning** and filter by **Nuclei**. The missing-header alert lists the affected routes together and links to the FastAPI app in `tickets_api.py`.
