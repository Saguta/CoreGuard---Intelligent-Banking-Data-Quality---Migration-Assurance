"""Bronze: load source files unchanged (all strings) with lineage columns."""

from pyspark.sql import functions as F

EXPECTED_COLUMNS = {
    "legacy_customers": ("legacy/customers.csv", ["cif", "full_name", "date_of_birth", "national_id",
                                                  "customer_type", "status_code", "branch_code", "address"]),
    "target_customers": ("target/customers.csv", ["target_cif", "customer_name", "dob", "id_number",
                                                  "customer_category", "status", "branch", "address"]),
    "legacy_documents": ("legacy/documents.csv", ["document_id", "cif", "doc_type", "file_name",
                                                  "sha256", "issue_date", "expiry_date"]),
    "target_documents": ("target/documents.csv", ["document_id", "cif", "doc_type", "file_name",
                                                  "sha256", "issue_date", "expiry_date"]),
    "customer_mapping": ("mapping/customer_mapping.csv", ["legacy_cif", "target_cif"]),
}


def ingest(spark, input_dir, batch_id):
    """Return {table name: DataFrame}. Fails loudly if a file's columns are not as expected."""
    bronze = {}
    for name, (relative, columns) in EXPECTED_COLUMNS.items():
        frame = spark.read.csv(f"{input_dir}/{relative}", header=True, inferSchema=False)
        if frame.columns != columns:
            raise ValueError(f"{relative}: expected columns {columns}, found {frame.columns}")
        bronze[name] = (frame
                        .withColumn("_source_file", F.lit(relative))
                        .withColumn("_batch_id", F.lit(batch_id))
                        .withColumn("_ingested_at", F.current_timestamp()))
    return bronze
