"""Command line: python -m coreguard generate | run | serve"""

import argparse
import json
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(prog="coreguard")
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("generate", help="write the synthetic demo dataset")
    make.add_argument("--customers", type=int, default=50)
    make.add_argument("--seed", type=int, default=42)
    make.add_argument("--out", default=str(ROOT / "data" / "demo"))
    run = commands.add_parser("run", help="validate a dataset and write local Delta tables")
    run.add_argument("--data", default=str(ROOT / "data" / "demo"))
    run.add_argument("--out", default=str(ROOT / "output"))
    run.add_argument("--batch-id", default="DEMO-001")
    run.add_argument("--open", action="store_true", help="open the HTML report in your browser")
    web = commands.add_parser("serve", help="open the web page with a Run button")
    web.add_argument("--port", type=int, default=8765)
    web.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    if args.command == "serve":
        from coreguard.serve import serve
        serve(ROOT, args.port, open_browser=not args.no_browser)
        return

    if args.command == "generate":
        from coreguard.generate import generate
        truth = generate(args.out, customers=args.customers, seed=args.seed)
        print(f"Wrote {args.customers} customers and {len(truth)} injected defects to {args.out}")
        return

    from deltalake import write_deltalake

    from coreguard.evaluate import evaluate, read_truth
    from coreguard.pipeline import run_pipeline
    from coreguard.report import write_report
    from coreguard.session import local_spark

    config = json.loads((ROOT / "configuration" / "rules.json").read_text(encoding="utf-8"))
    spark = local_spark()
    spark.sparkContext.setLogLevel("ERROR")
    try:
        files = [p.as_posix() for p in sorted((Path(args.data) / "target" / "files").iterdir())]
        tables = run_pipeline(spark, Path(args.data).as_posix(), config, args.batch_id, files)
        # Spark cannot write locally on Windows without winutils, so write through deltalake.
        for name, frame in tables.items():
            write_deltalake(str(Path(args.out) / name), frame.toPandas(), mode="overwrite",
                            schema_mode="overwrite")
        tables["migration_quality_score"].drop("batch_id").orderBy("dimension").show(truncate=False)

        report = write_report(
            [r.asDict() for r in tables["migration_quality_score"].collect()],
            [r.asDict() for r in tables["quality_exceptions"].collect()],
            args.data, args.out, config["status_map"])
        print(f"Report: {report.resolve()}")
        if args.open:
            webbrowser.open(report.resolve().as_uri())

        truth_file = Path(args.data) / "ground_truth" / "defects.csv"
        if truth_file.exists():
            found = {(r.rule_code, r.entity_key) for r in tables["quality_exceptions"].collect()}
            print(json.dumps(evaluate(found, read_truth(truth_file)), indent=2))
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
