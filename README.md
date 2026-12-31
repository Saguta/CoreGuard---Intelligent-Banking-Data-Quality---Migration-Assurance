# CoreGuard

**Data quality and migration assurance for KYC records in a core banking migration.**

When a bank moves to a new core system, customer records and their documents must arrive complete,
accurate, correctly linked and unaltered. CoreGuard checks every record and every document, not a
sample, explains each problem in plain English and reports whether the batch is ready for review.

Built with PySpark for Microsoft Fabric. **All data is synthetic.**

![CoreGuard summary dashboard](docs/images/dashboard.png)

## What it checks

24 deterministic rules in seven areas:

| Area | Examples |
| --- | --- |
| Completeness | Customer or document not migrated, required document missing, blank mandatory field |
| Accuracy | Name, ID number or date of birth changed; name cut short; date replaced by a placeholder |
| Validity | Expired identity document, missing expiry date, impossible issue date, wrong customer type |
| Consistency | Status code translated wrongly, document filed as the wrong type |
| Referential integrity | Document linked to the wrong customer or to no customer |
| Uniqueness | Duplicate customer or document |
| Document integrity | File missing, altered, corrupt, wrong format or too blurred to read |

A batch with any critical exception is `BLOCKED`. The best outcome is `READY_FOR_REVIEW`:
CoreGuard never approves a migration, a person does.

## The web report

- **Summary:** the verdict, sample size, how the document counts add up and where the problems are.
- **Issues:** each exception with the customer, old and new values, a suggested fix and the document.
- **Customers:** every customer side by side, old system and new, marked *No exception* or
  *Exception noted*. This view compares the source files directly, without using the rules, so the
  results can be checked independently.

## How it works

```mermaid
flowchart LR
  S[Legacy, target and mapping files] --> B[Bronze: raw + lineage] --> V[Silver: typed] --> R[Rules]
  F[Document files] --> I[File inspection] --> R
  R --> E[Exceptions] --> C[Scorecard] --> W[Web report]
```

## Built with

| Technology | Used for |
| --- | --- |
| Python 3.11 | Pipeline, rules, data generator, report and local server |
| PySpark 3.5 | Reconciliation and data quality rules (Bronze and Silver layers) |
| Delta Lake | Output tables, written locally with `deltalake` |
| HTML, CSS (Tailwind CSS 4), JavaScript | Web report |
| PowerShell | Windows setup script |
| pytest | Automated tests |

The page layout, theme and browser script are in `src/coreguard/web/`.

## Demo results

The default dataset (seed 42) has 50 customers and about 150 PDF, JPEG and PNG documents.

| Measure | Result |
| --- | --- |
| Documents in the old system / new system | 149 / 146 |
| Exceptions raised / defects planted | 24 / 24 |
| Critical exceptions | 11 |
| Customers with no exception | 26 of 50 |

The same author wrote the rules and planted the defects, so this shows the rules work as intended.
It is **not** an estimate of accuracy on a real migration.

## Run it (Windows)

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1
$py = "$env:LOCALAPPDATA\coreguard\venv\Scripts\python.exe"
& $py -m coreguard serve      # web report with a Run button at http://127.0.0.1:8765
& $py -m coreguard run --open # same checks from the terminal
& $py -m coreguard generate   # rebuild the demo data in data/demo
& $py -m pytest
```

`setup.ps1` downloads Python 3.11, JDK 17 and the packages if they are not already installed.
A run takes about a minute or two. Results are written to `output/` as Delta tables and
`report.html`.

## Run in Microsoft Fabric

1. `& $py scripts/build_fabric.py` writes `dist/coreguard_fabric.py`.
2. Create a Lakehouse and attach it to a new notebook.
3. Upload the `legacy`, `target` and `mapping` folders of `data/demo` to `Files/coreguard/demo`.
4. Paste `dist/coreguard_fabric.py` into one cell and run it.

This path has been run locally with table writes stubbed out, not yet in a Fabric workspace.
The web report is local only.

## Project layout

| Path | Contents |
| --- | --- |
| `src/coreguard/` | Data generator, pipeline, rules, web report and local server |
| `configuration/rules.json` | Severity, descriptions, thresholds and required documents |
| `data/demo/` | Synthetic customers, documents and the planted defects |
| `tests/` | Rule accuracy, clean-data, report and server tests |
| `docs/BLUEPRINT.md` | Design, data model, roadmap and limitations |

## Roadmap

Fabric deployment, then 10,000 customers with Power BI reporting, document text extraction (OCR)
and fuzzy matching, machine learning models, and an AI investigation assistant.
None of these are built yet.

## Windows troubleshooting

`No module named 'coreguard'` after renaming or moving the project folder: run `setup.ps1` again.

`WinError 10048` or `Python worker failed to connect back` means Windows has run out of network
ports. Check with `netstat -an -p tcp | find /c "TIME_WAIT"`, wait a few minutes and rerun.
If the count stays in the thousands, restart Windows (use Restart, not Shut down).

## Credits

The web report uses [Tailwind CSS](https://tailwindcss.com) (MIT licence, included in
`src/coreguard/assets`).
