"""Run Bronze -> Silver -> rules -> scorecard over one migration batch."""

from pyspark.sql import functions as F

from coreguard.files import inspect_files
from coreguard.ingest import ingest
from coreguard.rules import run_rules
from coreguard.standardise import standardise


def scorecard(exceptions, silver, batch_id):
    """One row per dimension, plus an OVERALL row. Critical exceptions are always shown."""
    total = silver["legacy_customers"].count()

    def summarise(frame):
        return frame.agg(
            F.count("*").alias("exceptions"),
            F.count(F.when(F.col("severity") == "CRITICAL", 1)).alias("critical_exceptions"),
            F.countDistinct("cif").alias("customers_affected"))

    by_dimension = summarise(exceptions.groupBy("dimension"))
    overall = summarise(exceptions).select(F.lit("OVERALL").alias("dimension"), "*")
    return (by_dimension.unionByName(overall)
            .withColumn("batch_id", F.lit(batch_id))
            .withColumn("legacy_customers", F.lit(total))
            .withColumn("customer_pass_rate",
                        F.round(1 - F.col("customers_affected") / F.lit(total), 4))
            # The engine never approves a migration: the best outcome is a human review.
            .withColumn("sign_off_status",
                        F.when(F.col("critical_exceptions") > 0, "BLOCKED").otherwise("READY_FOR_REVIEW")))


def run_pipeline(spark, input_dir, config, batch_id, file_paths=None):
    """Return {table name: DataFrame} for every layer.

    `file_paths` replaces folder loading where Spark cannot list folders (local Windows).
    """
    bronze = ingest(spark, input_dir, batch_id)
    silver = standardise(bronze)
    # Materialise once: many rules read these, and re-running the Python UDF for each is costly.
    # localCheckpoint, unlike cache, never serves stale results when a notebook is re-run.
    target_files = inspect_files(spark, file_paths or f"{input_dir}/target/files").localCheckpoint()
    exceptions = run_rules(spark, silver, target_files, config, batch_id).localCheckpoint()

    tables = {f"bronze_{name}": frame for name, frame in bronze.items()}
    tables.update({f"silver_{name}": frame for name, frame in silver.items()})
    tables["quality_exceptions"] = exceptions
    tables["migration_quality_score"] = scorecard(exceptions, silver, batch_id)
    return tables
