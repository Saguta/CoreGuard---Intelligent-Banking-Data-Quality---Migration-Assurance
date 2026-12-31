"""Seeded synthetic KYC migration dataset with deliberately injected defects.

Everything here is fictional. The ground-truth file is written for evaluation only;
the validation pipeline never reads it.
"""

import csv
import hashlib
import io
import random
import shutil
from datetime import date, timedelta
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

BANK = "Kestrel Specimen Bank"
COUNTRY = "Republic of Veltria"
WATERMARK = "SYNTHETIC SPECIMEN - NOT A REAL DOCUMENT"

FIRST = ["Amara", "Bren", "Cadel", "Dalia", "Eron", "Fenna", "Galo", "Hesper", "Ilan", "Jora",
         "Kesi", "Lior", "Mirel", "Nadim", "Orla", "Pavo", "Quilla", "Rafe", "Sanna", "Tovi"]
LAST = ["Ashgrove", "Brannock", "Corvale", "Dunmere", "Elstow", "Farrowind", "Greymarsh",
        "Halloran", "Ivescott", "Jessamine", "Kettering", "Lowbridge", "Marrowby", "Netherfield",
        "Oakhanger", "Pellworth", "Quenby", "Rosswyn", "Stallard", "Thornquist"]
STREETS = ["Harbour Lane", "Mill Road", "Cedar Walk", "Station Rise", "Orchard Close"]
TOWNS = ["Port Ellery", "Vance Hollow", "Marlow Reach", "Sedge Cross"]

CUSTOMER_DEFECTS = [
    "CUSTOMER_MISSING", "CUSTOMER_DUPLICATE", "MANDATORY_FIELD_MISSING", "ID_NUMBER_MISMATCH",
    "NAME_TRUNCATED", "NAME_MISMATCH", "DOB_MISMATCH", "DEFAULT_VALUE_SUBSTITUTED",
    "CUSTOMER_TYPE_INCORRECT", "STATUS_MISTRANSLATED",
]
DOCUMENT_DEFECTS = [
    "DOC_NOT_MIGRATED", "REQUIRED_DOC_MISSING", "DOC_WRONG_CUSTOMER", "DOC_ORPHANED",
    "DOC_MISCLASSIFIED", "DOC_DUPLICATE", "FILE_MISSING", "CHECKSUM_MISMATCH", "INVALID_FORMAT",
    "FILE_CORRUPT", "IMAGE_BLURRED", "DOC_EXPIRED", "EXPIRY_MISSING", "DOC_INVALID_DATE",
]
ALL_DEFECTS = CUSTOMER_DEFECTS + DOCUMENT_DEFECTS
STATUS = {"A": "ACTIVE", "D": "DORMANT", "C": "CLOSED", "F": "FROZEN"}

LEGACY_CUSTOMER_COLUMNS = ["cif", "full_name", "date_of_birth", "national_id", "customer_type",
                           "status_code", "branch_code", "address"]
TARGET_CUSTOMER_COLUMNS = ["target_cif", "customer_name", "dob", "id_number",
                           "customer_category", "status", "branch", "address"]
DOCUMENT_COLUMNS = ["document_id", "cif", "doc_type", "file_name", "sha256", "issue_date",
                    "expiry_date"]


def _image_bytes(lines, fmt):
    image = Image.new("RGB", (900, 560), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle([10, 10, 889, 549], outline="black", width=4)
    font = ImageFont.load_default(size=26)
    for i, line in enumerate(lines):
        draw.text((40, 40 + i * 55), line, fill="black", font=font)
    draw.text((40, 495), WATERMARK, fill="red", font=font)
    buffer = io.BytesIO()
    image.save(buffer, format=fmt)
    return buffer.getvalue()


def _pdf_bytes(lines):
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4, invariant=1)
    y = 780
    for line in lines + ["", WATERMARK]:
        pdf.drawString(60, y, line)
        y -= 24
    pdf.save()
    return buffer.getvalue()


def _render(document_id, doc_type, extension, customer, issue, expiry):
    lines = [f"{COUNTRY} / {BANK}", doc_type.replace("_", " "), f"Reference: {document_id}",
             f"Name: {customer['full_name']}", f"Date of birth: {customer['date_of_birth']}",
             f"ID number: {customer['national_id']}", f"Issued: {issue}   Expires: {expiry or '-'}"]
    if extension == "pdf":
        return _pdf_bytes(lines)
    return _image_bytes(lines, "PNG" if extension == "png" else "JPEG")


def _write_csv(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def generate(output_dir, customers=50, seed=42, defects=True, as_of=date(2026, 12, 31)):
    """Write legacy, target, mapping and ground-truth files. Returns the ground-truth rows."""
    if defects and customers < len(ALL_DEFECTS):
        raise ValueError(f"need at least {len(ALL_DEFECTS)} customers to inject every defect once")
    rng = random.Random(seed)
    root = Path(output_dir)
    for part in ("legacy", "target", "mapping", "ground_truth"):
        shutil.rmtree(root / part, ignore_errors=True)
    for system in ("legacy", "target"):
        (root / system / "files").mkdir(parents=True)

    legacy, target, mapping = [], [], []
    for i in range(1, customers + 1):
        cif, target_cif = f"L{i:06d}", f"T{i:06d}"
        record = {
            "cif": cif,
            "full_name": f"{rng.choice(FIRST)} {rng.choice(FIRST)} {rng.choice(LAST)}",
            "date_of_birth": str(date(1955, 1, 1) + timedelta(days=rng.randrange(18000))),
            "national_id": f"VX{rng.randrange(10**6):06d}{i:05d}",
            "customer_type": rng.choice(["INDIVIDUAL", "INDIVIDUAL", "SELF_EMPLOYED", "STUDENT"]),
            "status_code": rng.choice("AAAADCF"),
            "branch_code": f"BR{rng.randrange(1, 6):02d}",
            "address": f"{rng.randrange(1, 200)} {rng.choice(STREETS)} {rng.choice(TOWNS)}",
        }
        legacy.append(record)
        mapping.append({"legacy_cif": cif, "target_cif": target_cif})
        target.append(dict(zip(TARGET_CUSTOMER_COLUMNS, [
            target_cif, record["full_name"], record["date_of_birth"], record["national_id"],
            record["customer_type"], STATUS[record["status_code"]], record["branch_code"],
            record["address"]])))

    # One defect per customer, so the expected exceptions never interact.
    assigned = dict(zip(rng.sample(range(customers), len(ALL_DEFECTS)), ALL_DEFECTS)) if defects else {}

    truth, legacy_docs, target_docs, removed_customers, extra_customers = [], [], [], set(), []

    def expect(rule_code, entity_key):
        truth.append({"rule_code": rule_code, "entity_key": entity_key})

    for index, customer in enumerate(legacy):
        defect = assigned.get(index)
        row = target[index]
        cif = customer["cif"]

        if defect == "CUSTOMER_MISSING":
            removed_customers.add(row["target_cif"])
        elif defect == "CUSTOMER_DUPLICATE":
            extra_customers.append({**row, "target_cif": f"T9{index:05d}"})
        elif defect == "MANDATORY_FIELD_MISSING":
            row["address"] = ""
        elif defect == "ID_NUMBER_MISMATCH":
            row["id_number"] = row["id_number"][:-1] + str((int(row["id_number"][-1]) + 1) % 10)
        elif defect == "NAME_TRUNCATED":
            row["customer_name"] = row["customer_name"][:-4]
        elif defect == "NAME_MISMATCH":
            row["customer_name"] = "Zed " + row["customer_name"].split(" ", 1)[1]
        elif defect == "DOB_MISMATCH":
            row["dob"] = str(date.fromisoformat(row["dob"]) + timedelta(days=31))
        elif defect == "DEFAULT_VALUE_SUBSTITUTED":
            row["dob"] = "1900-01-01"
        elif defect == "CUSTOMER_TYPE_INCORRECT":
            row["customer_category"] = "UNKNOWN"
        elif defect == "STATUS_MISTRANSLATED":
            row["status"] = "CLOSED" if row["status"] != "CLOSED" else "ACTIVE"
        if defect in CUSTOMER_DEFECTS:
            expect(defect, cif)

        third = "STUDENT_LETTER" if customer["customer_type"] == "STUDENT" else "PROOF_OF_INCOME"
        identity = rng.choice(["NATIONAL_ID", "NATIONAL_ID", "PASSPORT"])
        plan = [
            (identity, rng.choice(["png", "jpg"])),
            # Blur detection needs an image, so that customer gets a scanned proof of residence.
            ("PROOF_OF_RESIDENCE", "jpg" if defect == "IMAGE_BLURRED" else rng.choice(["pdf", "pdf", "jpg"])),
            (third, "pdf"),
        ]
        # Which of the three documents a document defect applies to.
        slot = {"DOC_EXPIRED": 0, "EXPIRY_MISSING": 0, "DOC_INVALID_DATE": 0,
                "DOC_MISCLASSIFIED": 1, "IMAGE_BLURRED": 1}.get(defect, 2)

        for position, (doc_type, extension) in enumerate(plan):
            document_id = f"DOC{index + 1:06d}{position + 1}"
            hit = defect if defect in DOCUMENT_DEFECTS and position == slot else None
            if hit == "REQUIRED_DOC_MISSING":
                expect(hit, f"{cif}|{doc_type}")
                continue

            issue = as_of - timedelta(days=rng.randrange(30, 900))
            expiry = as_of + timedelta(days=rng.randrange(200, 2500)) if position == 0 else None
            if hit == "DOC_EXPIRED":
                issue, expiry = as_of - timedelta(days=2000), as_of - timedelta(days=30)
            elif hit == "EXPIRY_MISSING":
                expiry = None
            elif hit == "DOC_INVALID_DATE":
                issue = as_of + timedelta(days=90)

            data = _render(document_id, doc_type, extension, customer, issue, expiry)
            doc = {"document_id": document_id, "cif": cif, "doc_type": doc_type,
                   "file_name": f"{document_id}.{extension}",
                   "sha256": hashlib.sha256(data).hexdigest(),
                   "issue_date": str(issue), "expiry_date": str(expiry or "")}
            legacy_docs.append(doc)
            (root / "legacy" / "files" / doc["file_name"]).write_bytes(data)

            if defect == "CUSTOMER_MISSING":
                continue
            copy = {**doc, "cif": row["target_cif"]}
            target_data = data
            if hit == "DOC_NOT_MIGRATED":
                expect(hit, document_id)
                continue
            if hit == "DOC_WRONG_CUSTOMER":
                other = next(j for j in range(customers) if j != index and j not in assigned) \
                    if len(assigned) < customers else (index + 1) % customers
                copy["cif"] = target[other]["target_cif"]
            elif hit == "DOC_ORPHANED":
                copy["cif"] = "T999999"
            elif hit == "DOC_MISCLASSIFIED":
                copy["doc_type"] = "PROOF_OF_INCOME" if third == "PROOF_OF_INCOME" else "STUDENT_LETTER"
            elif hit == "CHECKSUM_MISMATCH":
                target_data = data + b"\n% altered after checksum"
            elif hit == "INVALID_FORMAT":
                target_data = b"This is plain text saved with a document extension."
                copy["sha256"] = hashlib.sha256(target_data).hexdigest()
            elif hit == "FILE_CORRUPT":
                target_data = data[: len(data) // 3]
                copy["sha256"] = hashlib.sha256(target_data).hexdigest()
            elif hit == "IMAGE_BLURRED":
                buffer = io.BytesIO()
                Image.open(io.BytesIO(data)).filter(ImageFilter.GaussianBlur(6)).save(buffer, "JPEG")
                target_data = buffer.getvalue()
                copy["sha256"] = hashlib.sha256(target_data).hexdigest()
            if hit and hit != "DOC_DUPLICATE":
                expect(hit, document_id)

            target_docs.append(copy)
            if hit != "FILE_MISSING":
                (root / "target" / "files" / copy["file_name"]).write_bytes(target_data)
            if hit == "DOC_DUPLICATE":
                extra = {**copy, "document_id": f"{document_id}D",
                         "file_name": f"{document_id}D.{extension}"}
                target_docs.append(extra)
                (root / "target" / "files" / extra["file_name"]).write_bytes(target_data)
                expect(hit, extra["document_id"])

    target = [r for r in target if r["target_cif"] not in removed_customers] + extra_customers

    _write_csv(root / "legacy" / "customers.csv", LEGACY_CUSTOMER_COLUMNS, legacy)
    _write_csv(root / "target" / "customers.csv", TARGET_CUSTOMER_COLUMNS, target)
    _write_csv(root / "legacy" / "documents.csv", DOCUMENT_COLUMNS, legacy_docs)
    _write_csv(root / "target" / "documents.csv", DOCUMENT_COLUMNS, target_docs)
    _write_csv(root / "mapping" / "customer_mapping.csv", ["legacy_cif", "target_cif"], mapping)
    _write_csv(root / "ground_truth" / "defects.csv", ["rule_code", "entity_key"], truth)
    return truth
