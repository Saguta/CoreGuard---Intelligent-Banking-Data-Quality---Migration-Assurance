"""Silver: trim text, turn blanks into nulls and parse dates."""

from pyspark.sql import functions as F

DATE_COLUMNS = {"date_of_birth", "dob", "issue_date", "expiry_date"}


def standardise(bronze):
    silver = {}
    for name, frame in bronze.items():
        columns = []
        for column in frame.columns:
            if column.startswith("_"):
                columns.append(F.col(column))
                continue
            value = F.trim(F.col(column))
            value = F.when(value != "", value)
            if column in DATE_COLUMNS:
                value = F.to_date(value, "yyyy-MM-dd")
            columns.append(value.alias(column))
        silver[name] = frame.select(*columns)
    return silver
