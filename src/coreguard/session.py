"""Local Spark session. Not needed in Fabric, where `spark` already exists."""

import os
import sys
from pathlib import Path

from pyspark.sql import SparkSession


def local_spark():
    if not os.environ.get("JAVA_HOME"):
        jdks = sorted(Path(os.environ.get("LOCALAPPDATA", "")).glob("coreguard/jdk-17*"))
        if jdks:
            os.environ["JAVA_HOME"] = str(jdks[-1])
    os.environ["PYSPARK_PYTHON"] = sys.executable
    os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
    return (SparkSession.builder.master("local[2]").appName("coreguard")
            .config("spark.sql.shuffle.partitions", "4")
            .config("spark.driver.host", "127.0.0.1")
            # Pack the many small demo files into few partitions: on Windows every Python task
            # starts a new worker process and uses up network ports.
            .config("spark.sql.files.openCostInBytes", "1")
            .config("spark.ui.enabled", "false")
            .config("spark.sql.session.timeZone", "UTC")
            .getOrCreate())
