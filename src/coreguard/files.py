"""Document file inspection: checksum, real format, openability and image sharpness."""

import hashlib
import io

from pyspark.sql import functions as F
from pyspark.sql import types as T

FILE_SCHEMA = T.StructType([
    T.StructField("actual_sha256", T.StringType()),
    T.StructField("format_ok", T.BooleanType()),
    T.StructField("opens", T.BooleanType()),
    T.StructField("sharpness", T.DoubleType()),
])

MAGIC = {"pdf": b"%PDF-", "png": b"\x89PNG\r\n\x1a\n", "jpg": b"\xff\xd8\xff", "jpeg": b"\xff\xd8\xff"}


def inspect_bytes(name, data):
    """Return (sha256, format_ok, opens, sharpness). Sharpness is None for non-images."""
    data = bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    extension = name.rsplit(".", 1)[-1].lower()
    magic = MAGIC.get(extension)
    if magic is None or not data.startswith(magic):
        return digest, False, False, None
    try:
        if extension == "pdf":
            from pypdf import PdfReader
            # pypdf repairs truncated files, so also require the end-of-file marker.
            if b"%%EOF" not in data[-1024:] or len(PdfReader(io.BytesIO(data)).pages) == 0:
                return digest, True, False, None
            return digest, True, True, None
        import numpy as np
        from PIL import Image
        with Image.open(io.BytesIO(data)) as image:
            grey = np.asarray(image.convert("L"), dtype=np.float64)
        laplacian = (grey[:-2, 1:-1] + grey[2:, 1:-1] + grey[1:-1, :-2] + grey[1:-1, 2:]
                     - 4 * grey[1:-1, 1:-1])
        return digest, True, True, float(laplacian.var())
    except Exception:  # any parser failure means the document cannot be opened
        return digest, True, False, None


def inspect_files(spark, paths):
    """One row per file, keyed by file_name. `paths` is a folder, or a list of files."""
    inspect = F.udf(inspect_bytes, FILE_SCHEMA)
    files = spark.read.format("binaryFile").load(paths)
    name = F.element_at(F.split(F.col("path"), "/"), -1)
    return (files.select(name.alias("file_name"), F.col("content"))
            .withColumn("info", inspect("file_name", "content"))
            .select("file_name", "info.*"))
