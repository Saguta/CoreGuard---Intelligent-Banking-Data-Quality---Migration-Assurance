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
Pushed to GitHub (`origin/main`), created private by mistake; the user wants it public.

Verified after a Windows restart: 11 tests passed; `python -m coreguard run` raised 24 of 24 expected
exceptions; under 100 TIME_WAIT sockets afterwards. The built file has not run in real Fabric.

Web page: `python -m coreguard serve` (Run button; Tailwind 4.3.5 vendored in `src/coreguard/assets`).
`population.py` compares source files directly, independent of the rules, so users can verify matches.

If the project folder is renamed, the editable install breaks. Fix offline by putting the new `src`
path in `venv\Lib\site-packages\__editable__.coreguard-0.1.0.pth`.

Next: milestone 2 (Fabric deployment), see the blueprint. Not installed: Tesseract, GitHub CLI.

## Git
No Claude attribution in commits or PRs. The user's GitHub account is Saguta. Commit or push only when asked.
