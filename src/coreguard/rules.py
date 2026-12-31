"""Deterministic quality and reconciliation rules.

Each check yields (rule_code, entity_key, cif, details), where cif is the legacy CIF.
Downstream symptoms of a root cause are suppressed: a missing customer raises one
exception, not one more for each of their documents.
"""

from functools import reduce

from pyspark.sql import functions as F


def _found(frame, rule, key, cif, details):
    return frame.select(F.lit(rule).alias("rule_code"), key.alias("entity_key"),
                        cif.alias("cif"), details.alias("details"))


def _pair(label, left, right):
    return F.concat(F.lit(f"{label}: legacy="), F.coalesce(left.cast("string"), F.lit("<blank>")),
                    F.lit(", target="), F.coalesce(right.cast("string"), F.lit("<blank>")))


def customer_checks(silver, config):
    legacy = silver["legacy_customers"]
    target = silver["target_customers"]
    mapping = silver["customer_mapping"]
    mapped = legacy.join(mapping, legacy.cif == mapping.legacy_cif, "left").drop("legacy_cif")
    one_target = target.dropDuplicates(["target_cif"]).select(
        "target_cif", "customer_name", "dob", "id_number", "customer_category", "status",
        F.col("address").alias("t_address"))
    joined = mapped.join(one_target.withColumn("present", F.lit(True)), "target_cif", "left")
    present = joined.filter("present")
    cif = F.col("cif")
    checks = [_found(joined.filter(F.col("present").isNull()), "CUSTOMER_MISSING", cif, cif,
                     F.concat(F.lit("no target record for "), F.coalesce("target_cif", F.lit("<unmapped>"))))]

    # Duplicates: report the legacy customer behind the mapped record of each repeated identity.
    repeated = (target.filter(F.col("id_number").isNotNull() & F.col("dob").isNotNull())
                .groupBy("id_number", "dob")
                .agg(F.count("*").alias("copies"), F.collect_list("target_cif").alias("target_cifs"))
                .filter("copies > 1")
                .select(F.explode("target_cifs").alias("target_cif"), "copies"))
    duplicates = (mapped.join(repeated, "target_cif")
                  .groupBy("cif").agg(F.max("copies").alias("copies")))
    checks.append(_found(duplicates, "CUSTOMER_DUPLICATE", cif, cif,
                         F.concat(F.col("copies").cast("string"), F.lit(" target records share one identity"))))

    blanks = F.concat_ws(", ", *[
        F.when(F.col("t_address" if field == "address" else field).isNull(), F.lit(field))
        for field in config["mandatory_fields"]])
    checks.append(_found(present.withColumn("blanks", blanks).filter("blanks != ''"),
                         "MANDATORY_FIELD_MISSING", cif, cif, F.concat(F.lit("blank: "), F.col("blanks"))))

    checks.append(_found(present.filter(F.col("national_id") != F.col("id_number")),
                         "ID_NUMBER_MISMATCH", cif, cif,
                         _pair("id", F.col("national_id"), F.col("id_number"))))

    legacy_name, target_name = F.upper("full_name"), F.upper("customer_name")
    differs = present.filter(legacy_name != target_name)
    truncated = legacy_name.startswith(target_name)
    names = _pair("name", F.col("full_name"), F.col("customer_name"))
    checks.append(_found(differs.filter(truncated), "NAME_TRUNCATED", cif, cif, names))
    checks.append(_found(differs.filter(~truncated), "NAME_MISMATCH", cif, cif, names))

    defaulted = F.col("dob").cast("string").isin(config["default_dates"])
    changed = present.filter(F.col("date_of_birth") != F.col("dob"))
    dates = _pair("date of birth", F.col("date_of_birth"), F.col("dob"))
    checks.append(_found(changed.filter(defaulted), "DEFAULT_VALUE_SUBSTITUTED", cif, cif, dates))
    checks.append(_found(changed.filter(~defaulted), "DOB_MISMATCH", cif, cif, dates))

    wrong_type = (F.col("customer_category").isNull()
                  | ~F.col("customer_category").isin(config["customer_types"])
                  | (F.col("customer_category") != F.col("customer_type")))
    checks.append(_found(present.filter(wrong_type), "CUSTOMER_TYPE_INCORRECT", cif, cif,
                         _pair("type", F.col("customer_type"), F.col("customer_category"))))

    status_map = F.create_map(*[F.lit(x) for pair in config["status_map"].items() for x in pair])
    bad_status = ~status_map[F.col("status_code")].eqNullSafe(F.col("status"))
    checks.append(_found(present.filter(bad_status), "STATUS_MISTRANSLATED", cif, cif,
                         _pair("status", F.col("status_code"), F.col("status"))))
    return checks


def document_checks(spark, silver, target_files, config):
    legacy_customers = silver["legacy_customers"]
    mapping = silver["customer_mapping"]
    target_cifs = silver["target_customers"].select(F.col("target_cif").alias("cif")).distinct()
    legacy = silver["legacy_documents"]
    target = silver["target_documents"]
    as_of = F.lit(config["as_of_date"]).cast("date")

    # Legacy documents, with the target CIF they should be linked to.
    source = (legacy.join(mapping, legacy.cif == mapping.legacy_cif, "left")
              .select("document_id", F.col("cif"), F.col("doc_type").alias("source_type"),
                      F.col("target_cif").alias("expected_cif")))
    # Target documents, with the legacy CIF they belong to (from legacy, else from the mapping).
    reverse = mapping.select(F.col("target_cif").alias("cif"), "legacy_cif")
    docs = (target.withColumnRenamed("cif", "linked_cif")
            .join(source.withColumnRenamed("cif", "source_cif"), "document_id", "left")
            .join(reverse.withColumnRenamed("cif", "linked_cif"), "linked_cif", "left")
            .withColumn("owner", F.coalesce("source_cif", "legacy_cif", "linked_cif"))
            .join(target_cifs.withColumn("exists", F.lit(True)).withColumnRenamed("cif", "linked_cif"),
                  "linked_cif", "left")
            .join(target_files, "file_name", "left"))
    key, owner = F.col("document_id"), F.col("owner")

    def check(rule, condition, details):
        return _found(docs.filter(condition), rule, key, owner, details)

    present_customers = (legacy_customers.join(mapping, legacy_customers.cif == mapping.legacy_cif)
                         .join(target_cifs.withColumnRenamed("cif", "target_cif"), "target_cif", "left_semi"))
    lost = (source.join(target.select("document_id"), "document_id", "left_anti")
            .join(present_customers.select("cif"), "cif", "left_semi"))
    checks = [_found(lost, "DOC_NOT_MIGRATED", key, F.col("cif"), F.col("source_type"))]

    checks.append(check("DOC_ORPHANED", F.col("exists").isNull(),
                        F.concat(F.lit("linked to unknown customer "), F.col("linked_cif"))))
    checks.append(check("DOC_WRONG_CUSTOMER",
                        F.col("exists") & (F.col("linked_cif") != F.col("expected_cif")),
                        _pair("customer", F.col("expected_cif"), F.col("linked_cif"))))
    checks.append(check("DOC_MISCLASSIFIED", F.col("source_type").isNotNull() & ~F.col("doc_type").eqNullSafe(F.col("source_type")),
                        _pair("type", F.col("source_type"), F.col("doc_type"))))

    shared = target.groupBy("sha256").count().filter("count > 1").select("sha256")
    extra = docs.filter(F.col("source_type").isNull()).join(shared, "sha256", "left_semi")
    checks.append(_found(extra, "DOC_DUPLICATE", key, owner, F.lit("same content as another document")))

    opened = F.col("actual_sha256").isNotNull()
    checks.append(check("FILE_MISSING", F.col("actual_sha256").isNull(), F.col("file_name")))
    checks.append(check("CHECKSUM_MISMATCH", opened & ~F.col("actual_sha256").eqNullSafe(F.col("sha256")),
                        F.col("file_name")))
    checks.append(check("INVALID_FORMAT", ~F.col("format_ok"), F.col("file_name")))
    checks.append(check("FILE_CORRUPT", F.col("format_ok") & ~F.col("opens"), F.col("file_name")))
    checks.append(check("IMAGE_BLURRED", F.col("sharpness") < F.lit(config["blur_threshold"]),
                        F.concat(F.lit("sharpness "), F.round("sharpness", 1).cast("string"))))

    identity = F.col("doc_type").isin(config["identity_types"])
    checks.append(check("DOC_EXPIRED", identity & (F.col("expiry_date") < as_of),
                        F.concat(F.lit("expired "), F.col("expiry_date").cast("string"))))
    checks.append(check("EXPIRY_MISSING", identity & F.col("expiry_date").isNull(), F.col("doc_type")))
    checks.append(check("DOC_INVALID_DATE",
                        F.col("issue_date").isNull() | (F.col("issue_date") > as_of)
                        | (F.col("expiry_date") <= F.col("issue_date")),
                        F.concat(F.lit("issued "), F.coalesce(F.col("issue_date").cast("string"), F.lit("<unreadable>")))))

    # Required documents that neither system holds.
    # Built inside Spark: a DataFrame from a Python list would start extra Python workers.
    groups = F.array(*[
        F.struct(F.lit(customer_type).alias("customer_type"), F.lit(group[0]).alias("requirement"),
                 F.array(*[F.lit(doc_type) for doc_type in group]).alias("accepted"))
        for customer_type, accepted in config["required_documents"].items() for group in accepted])
    needed = spark.range(1).select(F.explode(groups).alias("need")).select("need.*")
    held = (source.select("cif", F.col("source_type").alias("held_type"))
            .unionByName(docs.select(owner.alias("cif"), F.col("doc_type").alias("held_type"))))
    required = present_customers.select("cif", "customer_type").join(needed, "customer_type")
    satisfied = (required.join(held, "cif").filter(F.expr("array_contains(accepted, held_type)"))
                 .select("cif", "requirement"))
    missing = required.join(satisfied, ["cif", "requirement"], "left_anti")
    checks.append(_found(missing, "REQUIRED_DOC_MISSING",
                         F.concat_ws("|", "cif", "requirement"), F.col("cif"), F.col("requirement")))
    return checks


def run_rules(spark, silver, target_files, config, batch_id):
    """Return the quality_exceptions table."""
    checks = customer_checks(silver, config) + document_checks(spark, silver, target_files, config)
    found = reduce(lambda a, b: a.unionByName(b), checks)
    catalogue = F.create_map(*[
        item for code, rule in config["rules"].items()
        for item in (F.lit(code), F.struct(*[F.lit(rule[key]).alias(key)
                                             for key in ("dimension", "severity", "description")]))])
    return (found.withColumn("rule", catalogue[F.col("rule_code")])
            .select("*", "rule.*")
            .withColumn("batch_id", F.lit(batch_id))
            .withColumn("exception_id", F.sha2(F.concat_ws("|", "batch_id", "rule_code", "entity_key"), 256))
            .withColumn("detected_at", F.current_timestamp())
            .select("exception_id", "batch_id", "rule_code", "severity", "dimension", "entity_key",
                    "cif", "description", "details", "detected_at"))
