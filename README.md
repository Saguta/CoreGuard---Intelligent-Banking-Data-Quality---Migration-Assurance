# CoreGuard

Data quality and migration assurance for KYC records in a core banking migration, built with
PySpark for Microsoft Fabric. All data is synthetic.

CoreGuard reconciles legacy and target customers and documents, inspects document files, raises an
exception for each defect with its evidence, and produces a scorecard. A migration with critical
exceptions is `BLOCKED`; the best outcome is `READY_FOR_REVIEW`, never automatic approval.

Design, data model, defect scenarios, roadmap and limitations: [docs/BLUEPRINT.md](docs/BLUEPRINT.md).

## Run locally (Windows)

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1
$py = "$env:LOCALAPPDATA\coreguard\venv\Scripts\python.exe"
& $py -m coreguard generate   # demo data in data/demo
& $py -m coreguard run --open # Delta tables and report.html in output/, opens the report
& $py -m coreguard serve      # web page with a Run button at http://127.0.0.1:8765
& $py -m pytest
```

`setup.ps1` downloads Python 3.11, JDK 17 and the packages if they are not already installed.

## Run in Microsoft Fabric

1. `& $py scripts/build_fabric.py` writes `dist/coreguard_fabric.py`.
2. Create a Lakehouse and attach it to a new notebook.
3. Upload the `legacy`, `target` and `mapping` folders of `data/demo` to `Files/coreguard/demo`.
4. Paste `dist/coreguard_fabric.py` into one cell and run it.

This path has been run locally with table writes stubbed out, not yet in a Fabric workspace.

## Demo result

On the default dataset (50 customers, seed 42) the run raises 24 exceptions for 24 injected
defects. Rules and defects share an author, so this is a correctness check, not an estimate of
real-world accuracy.

## Windows troubleshooting

`No module named 'coreguard'` after renaming or moving the project folder: run `setup.ps1` again.

`WinError 10048` or `Python worker failed to connect back` means Windows has run out of network
ports. Check with `netstat -an -p tcp | find /c "TIME_WAIT"`, wait a few minutes and rerun.
If the count stays in the thousands, restart Windows (use Restart, not Shut down).
