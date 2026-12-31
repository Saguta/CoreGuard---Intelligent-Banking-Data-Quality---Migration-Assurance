# CoreGuard: working notes

Full requirements: `docs/PROJECT_BRIEF.md`.

## What the user asked for
- Build CoreGuard in VS Code with PySpark now, publish to GitHub, and keep it easy to copy into Microsoft Fabric.
- Demo data: about 50 KYC customers and about 50 account documents (PDF, JPEG, PNG). Synthetic only.
- Blueprint (spec, requirements, architecture, ERD, dataset design, defect scenarios, first milestone) before code.
- The user is careful about internet data: state the download size and ask before downloading anything sizeable.

## Environment (done and tested on 2026-12-31)
- Python 3.11.9 from python.org, venv at `%LOCALAPPDATA%\coreguard\venv` (outside OneDrive).
- Temurin JDK 17 at `%LOCALAPPDATA%\coreguard\jdk-17*`. JAVA_HOME is not set system-wide, so the code must find it.
- PySpark 3.5.10 smoke test passed, including a Python UDF. Set `PYSPARK_PYTHON` to the venv Python.
- Windows Smart App Control is on and blocks unsigned executables (uv's Python builds). Leave it on.
- No winutils/HADOOP_HOME: local runs should not write through Spark. Plan: write local Delta tables with
  the `deltalake` package; use Spark `saveAsTable` in Fabric.
- Not installed: Tesseract (OCR), GitHub CLI.

## State (2026-12-31)
Milestone 1 written: blueprint (`docs/BLUEPRINT.md`), generator, pipeline, 24 rules, tests,
Fabric build (`dist/coreguard_fabric.py`). Demo data is the full document set (user's choice).
No git repo yet.

Pending: rerun `pytest` and `python -m coreguard run` after a Windows restart. Sockets stuck in
TIME_WAIT (PC up 97 days) stopped Spark from starting. Last full run: 10 passed, 1 failed;
`test_blank_or_garbled_values_do_not_pass_silently` has never passed or reached its assertion.
The built file has not run in real Fabric.

Next: milestone 2 (Fabric deployment), see the blueprint. Not installed: Tesseract, GitHub CLI.

## Git
No Claude attribution in commits or PRs. The user's GitHub account is Saguta. Commit or push only when asked.
