"""Every customer, legacy beside migrated, for a person to check.

Deliberately independent of the rules engine: it reads the source files itself and compares
values and file bytes directly, so a record the engine passed can be verified by eye.
"""

import csv
import hashlib
import os
from html import escape
from pathlib import Path
from urllib.parse import quote

# (label, legacy column, target column)
FIELDS = [("Name", "full_name", "customer_name"), ("Date of birth", "date_of_birth", "dob"),
          ("ID number", "national_id", "id_number"), ("Customer type", "customer_type", "customer_category"),
          ("Status", "status_code", "status"), ("Branch", "branch_code", "branch"),
          ("Address", "address", "address")]
CARD = "rounded-xl border border-brand-100 bg-white"
GOOD = '<span class="font-semibold text-green-700">&#10003; {}</span>'
BAD = '<span class="font-bold text-red-700">&#10005; {}</span>'
PILL = '<span class="whitespace-nowrap rounded-full px-3 py-1 text-sm font-bold text-white {}">{} {}</span>'
NO_EXCEPTION = PILL.format("bg-green-700", "&#10003;", "No exception")
NOTED = PILL.format("bg-red-700", "&#10005;", "Exception noted")


def _read(data_dir, *parts):
    path = Path(data_dir, *parts)
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        return [{key: (value or "").strip() for key, value in row.items() if key} for row in csv.DictReader(handle)]


def _file(data_dir, side, document):
    """The document's file, or None if the inventory points at nothing."""
    path = Path(data_dir) / side / "files" / document.get("file_name", "")
    return path if path.is_file() else None


def _link(path, out_dir):
    if not path:
        return BAD.format("file not found")
    relative = os.path.relpath(path.resolve(), Path(out_dir).resolve())
    return (f'<a href="{quote(Path(relative).as_posix())}" target="_blank" rel="noopener" '
            'class="font-semibold text-brand-700 hover:underline">open &#8599;</a>')


def _table(headings, rows):
    head = "".join(f'<th class="px-3 py-1.5 text-left font-medium">{name}</th>' for name in headings)
    body = "".join('<tr class="border-t border-brand-100 align-top dark:border-slate-800">'
                   + "".join(f'<td class="px-3 py-1.5">{cell}</td>' for cell in row) + "</tr>" for row in rows)
    return (f'<div class="overflow-x-auto"><table class="w-full text-sm"><thead class="text-brand-700">'
            f"<tr>{head}</tr></thead><tbody>{body}</tbody></table></div>")


def _fields(legacy, targets, status_map):
    """Rows of the field comparison, and how many fields differ."""
    rows, differences = [], 0
    for label, old_column, new_column in FIELDS:
        old = legacy.get(old_column, "")
        expected = status_map.get(old, old) if label == "Status" else old
        new = [t.get(new_column, "") for t in targets]
        same = len(new) > 0 and all(value == expected and value != "" for value in new)
        differences += not same
        shown = escape(old) + (f" &rarr; {escape(expected)}" if expected != old else "")
        rows.append([label, shown, "<br>".join(escape(v) or "<i>blank</i>" for v in new) or "<i>no record</i>",
                     GOOD.format("same") if same else BAD.format("differs")])
    return rows, differences


def _documents(cif, target_cifs, legacy_docs, target_docs, data_dir, out_dir):
    """Rows of the document comparison, and how many documents differ."""
    old = {d["document_id"]: d for d in legacy_docs if d["cif"] == cif}
    legacy_ids = {d["document_id"] for d in legacy_docs}
    ids = list(old) + [d["document_id"] for d in target_docs
                       if d["cif"] in target_cifs and d["document_id"] not in legacy_ids]
    new = {d["document_id"]: d for d in target_docs}
    rows, differences = [], 0
    for document_id in ids:
        before, after = old.get(document_id), new.get(document_id)
        before_file = _file(data_dir, "legacy", before) if before else None
        after_file = _file(data_dir, "target", after) if after else None
        problems = []
        if not before:
            problems.append("only in the new system")
        elif not after:
            problems.append("not migrated")
        else:
            if after["cif"] not in target_cifs:
                problems.append(f"linked to {after['cif']}")
            problems += [f"{name} differs" for name, column in
                         (("type", "doc_type"), ("issue date", "issue_date"), ("expiry date", "expiry_date"))
                         if before[column] != after[column]]
            if not before_file or not after_file:
                problems.append("file missing")
            elif hashlib.sha256(before_file.read_bytes()).digest() != hashlib.sha256(after_file.read_bytes()).digest():
                problems.append("file content differs")
        differences += bool(problems)
        kind = (before or after)["doc_type"].replace("_", " ").capitalize().replace(" id", " ID")
        rows.append([f'{escape(kind)}<br><span class="font-mono text-xs text-brand-700">{escape(document_id)}</span>',
                     _link(before_file, out_dir) if before else "<i>none</i>",
                     _link(after_file, out_dir) if after else "<i>none</i>",
                     BAD.format(escape(", ".join(problems))) if problems else GOOD.format("identical file")])
    return rows, differences


def population(data_dir, out_dir, exceptions, status_map):
    """HTML section listing every legacy customer. Empty if the source files are absent."""
    customers = _read(data_dir, "legacy", "customers.csv")
    if not customers:
        return ""
    targets = _read(data_dir, "target", "customers.csv")
    mapping = {}
    for row in _read(data_dir, "mapping", "customer_mapping.csv"):
        mapping.setdefault(row["legacy_cif"], []).append(row["target_cif"])
    legacy_docs = _read(data_dir, "legacy", "documents.csv")
    target_docs = _read(data_dir, "target", "documents.csv")

    cards, clean, confirmed, used = [], 0, 0, set()
    for legacy in customers:
        cif = legacy["cif"]
        target_cifs = mapping.get(cif, [])
        records = [t for t in targets if t["target_cif"] in target_cifs]
        used.update(target_cifs)
        field_rows, field_differences = _fields(legacy, records, status_map)
        document_rows, document_differences = _documents(cif, target_cifs, legacy_docs, target_docs, data_dir, out_dir)
        raised = [e for e in exceptions if e["cif"] == cif]
        differences = field_differences + document_differences
        clean += not raised
        confirmed += not raised and not differences

        if raised:
            state, badge = "flagged", NOTED
        elif differences:
            # The engine passed it but the direct comparison did not: worth a person's attention.
            state, badge = "flagged", BAD.format("passed, but values differ: please check")
        else:
            state, badge = "clean", NO_EXCEPTION
        reasons = "".join(f'<li>{escape(e["rule_code"].replace("_", " ").capitalize())}: '
                          f'{escape(str(e["details"] or ""))}</li>' for e in raised)
        cards.append(
            f'<details data-state="{state}" class="customer border-t border-brand-100 dark:border-slate-800">'
            '<summary class="flex cursor-pointer flex-wrap items-center gap-x-4 gap-y-1 px-2 py-2.5 text-sm hover:bg-brand-50 dark:hover:bg-slate-800/50">'
            f'<span class="font-mono text-xs text-brand-700">{escape(cif)} &rarr; {escape(", ".join(target_cifs) or "none")}</span>'
            f'<span class="mr-auto font-medium">{escape(legacy["full_name"])}</span>{badge}</summary>'
            '<div class="space-y-4 px-2 pt-2 pb-5">'
            + (f'<ul class="list-disc pl-5 text-sm font-semibold text-red-700">{reasons}</ul>' if reasons else "")
            + _table(["Field", "Legacy", "Migrated", "Check"], field_rows)
            + _table(["Document", "Legacy file", "Migrated file", "Check"], document_rows)
            + "</div></details>")

    extra = [t for t in targets if t["target_cif"] not in used]
    extras = ""
    if extra:
        extras = ('<h3 class="mt-6 mb-2 font-semibold">New system records with no legacy mapping</h3>'
                  + _table(["Target CIF", "Name", "Date of birth", "ID number"],
                           [[escape(t[c]) for c in ("target_cif", "customer_name", "dob", "id_number")] for t in extra]))
    button = ('<button type="button" data-show="{}" class="cursor-pointer rounded-lg border border-brand-100 px-3 '
              'py-1.5 text-sm aria-pressed:bg-brand-900 aria-pressed:text-white dark:border-slate-700" '
              'aria-pressed="{}">{}</button>')
    buttons = (button.format("", "true", f"All {len(customers)}")
               + button.format("clean", "false", "No exception")
               + button.format("flagged", "false", "Exception noted"))
    return (f'<section class="{CARD} p-6"><div class="flex flex-wrap items-center gap-2">'
            '<h2 class="mr-auto text-lg font-semibold">All customers: old and new system</h2>'
            f'{buttons}<input id="find" type="search" placeholder="Name or CIF" aria-label="Find a customer" '
            'class="rounded-lg border border-brand-100 bg-white px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-900"></div>'
            f'<p class="mt-1 mb-3 text-sm text-brand-700">{clean} customers have no exceptions. For {confirmed} of them, '
            'a direct comparison of the source files also finds every field and document file the same. '
            'Open a customer to check.</p>'
            f'{"".join(cards)}{extras}</section>')
