"""Write the run results as one self-contained HTML page styled with Tailwind CSS."""

import csv
import os
import re
from html import escape
from pathlib import Path
from urllib.parse import quote

from coreguard.population import population

ASSETS = Path(__file__).parent / "assets"
SEVERITIES = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
# Three colours: deep green, bright green and white. Weight and icons carry severity, not extra hues.
BADGES = {
    "CRITICAL": ("▲", "bg-red-700 text-white"),
    "HIGH": ("◆", "border border-brand-900 text-brand-900"),
    "MEDIUM": ("●", "bg-brand-100 text-brand-900"),
    "LOW": ("○", "border border-brand-100 text-brand-900"),
}
CARD = "rounded-xl border border-brand-100 bg-white shadow-[0_1px_3px_rgb(0_56_40/0.08)]"
MEANING = {
    "accuracy": "Details changed during the move",
    "completeness": "Records or documents missing",
    "consistency": "Codes or types translated wrongly",
    "document_integrity": "Files damaged, altered or unreadable",
    "referential_integrity": "Documents linked to the wrong customer",
    "uniqueness": "Records or files duplicated",
    "validity": "Expired or impossible values",
}

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CoreGuard | Migration readiness</title>
<script>__TAILWIND__</script>
<style type="text/tailwindcss">
  @theme {
    --color-brand-950: #00291d;
    --color-brand-900: #004a34;
    --color-brand-700: #00703c;
    --color-brand-500: #009a44;
    --color-brand-100: #d9ebe0;
    --color-brand-50: #f4f8f5;
    --font-sans: "Segoe UI", system-ui, sans-serif;
  }
  /* One light appearance, so the page looks the same on every manager's screen. */
  @custom-variant dark (&:where(.dark, .dark *));
</style>
</head>
<body class="min-h-screen bg-brand-50 text-brand-950 antialiased">

<header class="sticky top-0 z-10 border-b border-brand-100 bg-white print:static">
  <div class="mx-auto flex max-w-6xl flex-wrap items-center gap-x-8 gap-y-2 px-6">
    <div class="flex items-center gap-2.5 py-3">
      <svg viewBox="0 0 24 24" class="size-8" aria-hidden="true"><path class="fill-brand-900" d="M12 2 4 5v6c0 5 3.4 9.3 8 11 4.6-1.7 8-6 8-11V5z"/><path d="m8 12 3 3 5-6" fill="none" stroke="white" stroke-width="2.2"/></svg>
      <span class="text-xl font-bold text-brand-900">CoreGuard</span>
    </div>
    <nav class="flex self-stretch print:hidden" aria-label="Report sections">__TABS__</nav>
    <div class="ml-auto flex items-center gap-3 py-2 print:hidden">
      <p id="run-note" class="max-w-xs text-right text-xs text-brand-700"></p>
      <button id="run" type="button" hidden class="inline-flex cursor-pointer items-center gap-2 rounded-lg bg-brand-700 px-4 py-2 text-sm font-semibold text-white transition hover:bg-brand-900 focus-visible:outline-4 focus-visible:outline-brand-500 disabled:cursor-wait disabled:opacity-70">
        <span id="spinner" hidden class="size-3.5 animate-spin rounded-full border-2 border-white border-t-transparent"></span>
        <span id="run-label">&#9654; Run validation</span>
      </button>
    </div>
  </div>
</header>

__HERO__

<main class="mx-auto max-w-6xl space-y-6 px-6 py-8">
<pre id="error" hidden class="overflow-x-auto rounded-xl bg-brand-950 p-4 text-sm text-white"></pre>
__BODY__
<p class="border-t border-brand-100 pt-4 text-center text-sm text-brand-700">Demonstration on synthetic data. CoreGuard supports human review and never approves a migration.</p>
</main>

<script>
const $ = id => document.getElementById(id);

// Sections are tabs on screen; printing shows all of them.
const tabs = document.querySelectorAll("[data-go]");
function open_tab(name) {
  if (!document.querySelector('[data-panel="' + name + '"]')) name = "summary";
  for (const panel of document.querySelectorAll("[data-panel]"))
    panel.classList.toggle("hidden", panel.dataset.panel !== name);
  for (const tab of tabs) tab.setAttribute("aria-current", tab.dataset.go === name);
}
for (const tab of tabs) tab.onclick = () => { location.hash = tab.dataset.go; open_tab(tab.dataset.go); window.scrollTo(0, 0); };
open_tab(location.hash.slice(1));

// Run button: only works when the page is served by `python -m coreguard serve`.
const run = $("run");
if (location.protocol.startsWith("http")) run.hidden = false;
else $("run-note").textContent = "To run from this page: python -m coreguard serve";

async function follow(started) {
  run.disabled = true;
  $("spinner").hidden = false;
  const seconds = Math.round((Date.now() - started) / 1000);
  $("run-label").textContent = "Running… " + seconds + "s";
  try {
    const status = await (await fetch("/status")).json();
    if (status.state === "running") return setTimeout(() => follow(started), 1000);
    if (status.state === "done") return location.reload();
    fail(status.log);
  } catch (error) { fail("Lost contact with the server: " + error.message); }
}
function fail(message) {
  run.disabled = false;
  $("spinner").hidden = true;
  $("run-label").textContent = "▶ Run validation";
  $("error").textContent = message;
  $("error").hidden = false;
}
run.onclick = async () => {
  $("error").hidden = true;
  $("run-note").textContent = "This usually takes about a minute.";
  try {
    const reply = await fetch("/run", { method: "POST", headers: { "X-CoreGuard": "1" } });
    if (!reply.ok && reply.status !== 409) return fail("Could not start: HTTP " + reply.status);
    follow(Date.now());
  } catch (error) { fail("Is the server still running? " + error.message); }
};

// Filters for the whole population.
const find = $("find"), picks = document.querySelectorAll("[data-show]");
let show = "";
function sift() {
  for (const card of document.querySelectorAll("details.customer")) {
    card.hidden = !((!show || card.dataset.state === show)
      && card.querySelector("summary").textContent.toLowerCase().includes(find.value.toLowerCase()));
  }
  for (const pick of picks) pick.setAttribute("aria-pressed", pick.dataset.show === show);
}
if (find) {
  find.oninput = sift;
  for (const pick of picks) pick.onclick = () => { show = pick.dataset.show; sift(); };
}

// Filters for the exception list.
const text = $("text"), severity = $("severity"), dimension = $("dimension");
function filter() {
  let shown = 0;
  for (const row of $("rows").children) {
    const match = (!severity.value || row.dataset.severity === severity.value)
      && (!dimension.value || row.dataset.dimension === dimension.value)
      && row.textContent.toLowerCase().includes(text.value.toLowerCase());
    row.hidden = !match;
    shown += match;
  }
  $("count").textContent = shown + " shown";
  $("none").hidden = shown > 0;
}
if (text) {
  text.oninput = severity.onchange = dimension.onchange = filter;
  for (const bar of document.querySelectorAll("[data-pick]")) {
    bar.onclick = () => {
      dimension.value = dimension.value === bar.dataset.pick ? "" : bar.dataset.pick;
      filter();
      open_tab("issues");
      $("list").scrollIntoView({ behavior: "smooth" });
    };
  }
  filter();
}
</script>
</body>
</html>
"""


def _document_links(data_dir, out_dir):
    """Map document_id to a relative link, for documents whose file exists."""
    links = {}
    for side in ("legacy", "target"):  # target wins: it is the migrated copy under review
        inventory = Path(data_dir) / side / "documents.csv"
        if not inventory.exists():
            continue
        with inventory.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                path = Path(data_dir) / side / "files" / (row["file_name"] or "")
                if path.is_file():
                    relative = os.path.relpath(path.resolve(), Path(out_dir).resolve())
                    links[row["document_id"]] = (side, quote(Path(relative).as_posix()))
    return links


def _label(name):
    words = {"dob": "date of birth", "id": "ID", "doc": "document"}
    text = " ".join(words.get(word, word) for word in name.lower().split("_"))
    return escape(text[:1].upper() + text[1:])


def _status(value):
    if value == "BLOCKED":
        return ('<span class="inline-flex items-center gap-1 whitespace-nowrap rounded-full bg-red-700 px-2.5 py-0.5 '
                'text-xs font-semibold text-white">&#10005; Blocked</span>')
    return ('<span class="inline-flex items-center gap-1 whitespace-nowrap rounded-full bg-brand-100 px-2.5 py-0.5 '
            'text-xs font-semibold text-brand-900">&#10003; Ready for review</span>')


def _count_rows(path):
    if not path.exists():
        return 0
    with path.open(encoding="utf-8", newline="") as handle:
        return sum(1 for _ in csv.DictReader(handle))


def _reconciliation(data_dir, exceptions):
    """A table taking the expected document count to the count in the new system."""
    sides = {}
    for side in ("legacy", "target"):
        path = Path(data_dir) / side / "documents.csv"
        if not path.exists():
            return ""
        with path.open(encoding="utf-8", newline="") as handle:
            sides[side] = {row["document_id"] for row in csv.DictReader(handle)}
    old, new = sides["legacy"], sides["target"]
    absent = sum(e["rule_code"] == "REQUIRED_DOC_MISSING" for e in exceptions)
    lines = [("Documents expected (required for each customer)", len(old) + absent, True),
             ("Never captured in the old system", f"− {absent}", False),
             ("Documents in the old system", len(old), True),
             ("Not moved to the new system", f"− {len(old - new)}", False),
             ("Extra copies created in the new system", f"+ {len(new - old)}", False),
             ("Documents in the new system", len(new), True)]
    rows = "".join(
        f'<tr class="border-t border-brand-100 {"font-bold" if total else ""}"><td class="py-2 {"" if total else "pl-5"}">{label}</td>'
        f'<td class="py-2 text-right tabular-nums">{value}</td></tr>' for label, value, total in lines)
    return (f'<section class="{CARD} p-6"><h2 class="text-lg font-bold">How the document numbers add up</h2>'
            f'<table class="mt-3 w-full max-w-xl text-sm"><tbody>{rows}</tbody></table></section>')


def _hero(overall, data_dir, detected):
    blocked = overall["sign_off_status"] == "BLOCKED"
    verdict = "Not ready for sign-off" if blocked else "Ready for human review"
    message = (f"{overall['critical_exceptions']} critical issues must be resolved first."
               if blocked else "No critical issues. A person still needs to review and sign off.")
    customers = overall["legacy_customers"]
    old = _count_rows(Path(data_dir) / "legacy" / "documents.csv")
    new = _count_rows(Path(data_dir) / "target" / "documents.csv")
    checked = f"{detected:%d %B %Y, %H:%M} UTC" if detected else "no issues recorded"
    facts = [("Customers checked", customers), ("Documents in old system", old),
             ("Documents in new system", new)]
    fact_html = "".join(f'<div class="border-l-4 border-brand-500 pl-3"><p class="text-3xl font-bold">{value}</p>'
                        f'<p class="text-sm text-brand-100">{label}</p></div>' for label, value in facts)
    return ('<section class="bg-brand-900 text-white print:bg-white print:text-brand-950">'
            '<div class="mx-auto flex max-w-6xl flex-wrap items-end justify-between gap-8 px-6 py-10">'
            '<div><p class="text-sm font-semibold tracking-widest uppercase opacity-80">KYC migration readiness</p>'
            f'<h1 class="mt-2 text-4xl font-bold tracking-tight">{verdict}</h1>'
            f'<p class="mt-2 text-lg">{message}</p>'
            f'<p class="mt-3 text-sm opacity-70">Batch {escape(str(overall["batch_id"]))} · {checked}</p></div>'
            f'<div class="flex flex-wrap gap-8">{fact_html}</div></div></section>')


def _summary(overall):
    rate = overall["customer_pass_rate"]
    customers = overall["legacy_customers"]
    critical = overall["critical_exceptions"]
    tiles = [("Issues found", overall["exceptions"], "across records and documents"),
             ("Critical issues", critical, "block sign-off"),
             ("Customers affected", overall["customers_affected"], f"of {customers}"),
             ("Customers with no issues", f"{rate:.0%}", f"{customers - overall['customers_affected']} of {customers}")]
    tile_html = "".join(
        f'<div class="{CARD} border-t-4 border-t-brand-500 p-5"><p class="text-sm font-semibold text-brand-700">{label}</p>'
        f'<p class="mt-2 text-4xl font-bold tabular-nums {"text-red-700" if label == "Critical issues" and value else "text-brand-900"}">{escape(str(value))}</p>'
        f'<p class="text-sm text-brand-700">{note}</p></div>' for label, value, note in tiles)
    steps = [f"Fix the {critical} critical issues.",
             f"Work through the other {overall['exceptions'] - critical} issues.",
             "Run the validation again and review the result before sign-off."]
    if not critical:
        steps = steps[1:]
    step_html = "".join(
        f'<li class="flex gap-3"><span class="grid size-7 shrink-0 place-items-center rounded-full bg-brand-900 text-sm '
        f'font-bold text-white">{i}</span><span>{step}</span></li>' for i, step in enumerate(steps, 1))
    return (f'<section class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">{tile_html}</section>'
            '<section class="grid gap-4 lg:grid-cols-2">'
            f'<div class="{CARD} p-6"><h2 class="text-lg font-bold">Recommended next steps</h2>'
            f'<ol class="mt-4 space-y-3">{step_html}</ol></div>'
            f'<div class="{CARD} p-6"><h2 class="text-lg font-bold">About this sample</h2>'
            '<p class="mt-3">All customers and documents are made up. Errors were planted on purpose, so these '
            'results show that the checks work. They do not measure how accurate the checks would be on a real '
            'migration.</p></div></section>')


def _chart(dimensions):
    """Stacked horizontal bars: critical and other issues per area."""
    largest = max((s["exceptions"] for s in dimensions), default=0) or 1
    bars = []
    for s in sorted(dimensions, key=lambda s: (-s["exceptions"], -s["critical_exceptions"], s["dimension"])):
        critical, other = s["critical_exceptions"], s["exceptions"] - s["critical_exceptions"]
        parts = "".join(
            f'<span class="h-5 last:rounded-r {colour}" style="width:{100 * count / largest:.1f}%" '
            f'title="{count} {kind}"></span>'
            for count, kind, colour in ((critical, "critical", "bg-red-700"), (other, "other", "bg-brand-500")) if count)
        bars.append(
            f'<button type="button" data-pick="{escape(s["dimension"])}" '
            f'aria-label="{_label(s["dimension"])}: {s["exceptions"]} issues, {critical} critical. Show them." '
            'class="grid w-full cursor-pointer items-center gap-x-4 rounded-lg px-2 py-2 text-left transition '
            'hover:bg-brand-50 sm:grid-cols-[18rem_1fr_2rem]">'
            f'<span><span class="block font-semibold">{_label(s["dimension"])}</span>'
            f'<span class="block text-sm text-brand-700">{MEANING.get(s["dimension"], "")}</span></span>'
            f'<span class="flex gap-0.5">{parts}</span>'
            f'<span class="text-right font-bold tabular-nums">{s["exceptions"]}</span></button>')
    key = "".join(f'<span class="flex items-center gap-1.5"><i class="size-3 rounded-sm {colour}"></i>{name}</span>'
                  for name, colour in (("Critical", "bg-red-700"), ("Other", "bg-brand-500")))
    return (f'<section class="{CARD} p-6"><div class="flex flex-wrap justify-between gap-2">'
            f'<h2 class="text-lg font-bold">Where the problems are</h2><div class="flex gap-4 text-sm">{key}</div></div>'
            '<p class="mb-3 text-sm text-brand-700">Select a row to see those issues.</p>'
            f'{"".join(bars)}</section>')


def _scorecard(scores):
    rows = "".join(
        '<tr class="border-t border-brand-100">'
        f'<td class="px-4 py-2 font-semibold">{_label(s["dimension"])}</td>'
        + "".join(f'<td class="px-4 py-2 text-right tabular-nums">{value}</td>' for value in (
            s["exceptions"], s["critical_exceptions"], s["customers_affected"], f"{s['customer_pass_rate']:.0%}"))
        + f'<td class="px-4 py-2">{_status(s["sign_off_status"])}</td></tr>'
        for s in scores)
    head = "".join(f'<th class="px-4 py-2 {"text-right" if 0 < i < 5 else "text-left"}">{name}</th>'
                   for i, name in enumerate(["Area", "Issues", "Critical", "Customers", "Pass rate", "Status"]))
    return (f'<section class="{CARD} p-6"><h2 class="text-lg font-bold">Scorecard</h2>'
            '<div class="mt-3 overflow-x-auto"><table class="w-full text-sm">'
            f'<thead class="text-brand-700"><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div></section>')


# Plain-language headline and next step for every rule.
PLAIN = {
    "CUSTOMER_MISSING": ("Customer was not moved to the new system", "Migrate this customer."),
    "CUSTOMER_DUPLICATE": ("Customer appears twice in the new system", "Keep one record and remove the copy."),
    "MANDATORY_FIELD_MISSING": ("Required information is blank", "Fill in the blank field from the old system."),
    "ID_NUMBER_MISMATCH": ("ID number changed", "Check the ID document and correct the number."),
    "NAME_TRUNCATED": ("Name was cut short", "Restore the full name."),
    "NAME_MISMATCH": ("Name changed", "Check the ID document and correct the name."),
    "DOB_MISMATCH": ("Date of birth changed", "Check the ID document and correct the date."),
    "DEFAULT_VALUE_SUBSTITUTED": ("Date of birth was replaced by a placeholder", "Restore the real date of birth."),
    "CUSTOMER_TYPE_INCORRECT": ("Customer type is wrong", "Set the correct customer type."),
    "STATUS_MISTRANSLATED": ("Account status is wrong", "Correct the status and check the code translation."),
    "DOC_NOT_MIGRATED": ("{document} was not moved", "Migrate the document."),
    "REQUIRED_DOC_MISSING": ("{document} is missing from both systems", "Ask the customer for this document."),
    "DOC_WRONG_CUSTOMER": ("{document} is filed under the wrong customer", "Move it to the correct customer."),
    "DOC_ORPHANED": ("{document} is linked to a customer that does not exist", "Link it to the correct customer."),
    "DOC_MISCLASSIFIED": ("{document} was filed as the wrong type", "Correct the document type."),
    "DOC_DUPLICATE": ("{document} was copied twice", "Remove the extra copy."),
    "FILE_MISSING": ("{document}: the file is missing", "Copy the file across again."),
    "CHECKSUM_MISMATCH": ("{document}: the file was altered", "Copy the original file across again."),
    "INVALID_FORMAT": ("{document}: wrong file format", "Replace it with a valid file."),
    "FILE_CORRUPT": ("{document}: the file will not open", "Copy the original file across again."),
    "IMAGE_BLURRED": ("{document} is too blurred to read", "Get a clearer scan."),
    "DOC_EXPIRED": ("{document} has expired", "Ask the customer for a current document."),
    "EXPIRY_MISSING": ("{document} has no expiry date", "Enter the expiry date."),
    "DOC_INVALID_DATE": ("{document} has an impossible issue date", "Check the date on the document."),
}


def _words(value):
    """PROOF_OF_INCOME -> Proof of income."""
    return _label(value) if re.fullmatch(r"[A-Z]+(_[A-Z]+)*", value) and len(value) > 1 else escape(value)


def _lookups(data_dir):
    """Customer names by legacy CIF and document types by document ID."""
    names, kinds = {}, {}
    path = Path(data_dir) / "legacy" / "customers.csv"
    if path.exists():
        with path.open(encoding="utf-8", newline="") as handle:
            names = {row["cif"]: row["full_name"] for row in csv.DictReader(handle)}
    for side in ("target", "legacy"):  # legacy wins: it holds the original type
        path = Path(data_dir) / side / "documents.csv"
        if path.exists():
            with path.open(encoding="utf-8", newline="") as handle:
                kinds.update({row["document_id"]: row["doc_type"] for row in csv.DictReader(handle)})
    return names, kinds


def _evidence(rule, details, status_map):
    """The evidence as old/new boxes where there are two values, otherwise a short sentence."""
    pair = re.search(r"legacy=(.*), target=(.*)$", details)
    if pair:
        old, new = pair.groups()
        if rule == "STATUS_MISTRANSLATED" and old in status_map:
            old = f"{status_map[old].capitalize()} (code {old})"
        old_title = "Should be" if rule == "DOC_WRONG_CUSTOMER" else "Old system"
        box = ('<div class="min-w-40 rounded-lg px-3 py-2 {}"><p class="text-xs opacity-70">{}</p>'
               '<p class="font-semibold">{}</p></div>')
        return ('<div class="mt-2 flex flex-wrap items-center gap-2">'
                + box.format("bg-brand-50", old_title, _words(old))
                + '<span aria-hidden="true">&rarr;</span>'
                + box.format("border-2 border-brand-900", "New system", _words(new))
                + "</div>")
    if rule == "MANDATORY_FIELD_MISSING":
        fields = {"dob": "date of birth", "id_number": "ID number", "customer_name": "name"}
        blank = [fields.get(f.strip(), f.strip()) for f in details.removeprefix("blank:").split(",")]
        text = f"Blank in the new system: {', '.join(blank)}."
    elif rule in ("FILE_MISSING", "CHECKSUM_MISMATCH", "INVALID_FORMAT", "FILE_CORRUPT"):
        text = f"File: {details}"
    elif rule == "IMAGE_BLURRED":
        text = f"Image {details} is below the readable limit."
    elif rule == "DOC_EXPIRED":
        text = details.replace("expired", "Expired on")
    elif rule == "DOC_INVALID_DATE":
        text = details.replace("issued", "Issue date recorded as")
    elif rule == "DOC_ORPHANED":
        text = details.replace("linked to unknown customer", "Linked to unknown customer number")
    elif rule in ("CUSTOMER_MISSING", "CUSTOMER_DUPLICATE", "DOC_NOT_MIGRATED", "REQUIRED_DOC_MISSING",
                  "DOC_DUPLICATE", "EXPIRY_MISSING"):
        return ""  # the headline already says it all
    else:
        text = details
    return f'<p class="mt-1">{escape(text)}</p>'


def _exceptions(exceptions, dimensions, links, data_dir, status_map):
    names, kinds = _lookups(data_dir)
    cards = []
    for e in sorted(exceptions, key=lambda e: (SEVERITIES.index(e["severity"]), e["rule_code"])):
        rule, details = e["rule_code"], str(e["details"] or "")
        icon, colour = BADGES[e["severity"]]
        title, action = PLAIN.get(rule, (rule.replace("_", " ").capitalize(), "Review this record."))
        # A missing document has no ID: its type is the evidence, or the second half of the key.
        kind = kinds.get(e["entity_key"]) or (details if rule == "REQUIRED_DOC_MISSING" else "")
        document = _label(kind) if kind else "Document"
        title = title.format(document=document)
        cif = str(e["cif"] or "")
        link = links.get(e["entity_key"])
        anchor = (f'<a href="{link[1]}" target="_blank" rel="noopener" class="font-semibold text-brand-700 '
                  f'hover:underline">Open the document &#8599;</a>') if link else ""
        reference = escape(cif) + (f" · {escape(str(e['entity_key']))}" if e["entity_key"] != cif else "")
        cards.append(
            f'<li data-severity="{e["severity"]}" data-dimension="{escape(e["dimension"])}" class="py-5">'
            '<div class="flex flex-wrap items-center gap-x-3 gap-y-1">'
            f'<span class="inline-flex items-center gap-1 whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold {colour}">'
            f'{icon} {e["severity"].capitalize()}</span>'
            f'<span class="font-semibold">{escape(names.get(cif, cif))}</span>'
            f'<span class="font-mono text-xs text-brand-700">{reference}</span></div>'
            f'<h3 class="mt-2 text-lg font-semibold">{title}</h3>{_evidence(rule, details, status_map)}'
            '<div class="mt-2 flex flex-wrap items-center justify-between gap-2 text-sm">'
            f'<p class="text-brand-700"><b>To fix:</b> {escape(action)}</p>{anchor}</div></li>')
    field = "rounded-lg border border-brand-100 bg-white px-3 py-2 text-sm"
    severities = "".join(f'<option value="{s}">{s.capitalize()}</option>' for s in SEVERITIES)
    options = "".join(f'<option value="{escape(s["dimension"])}">{_label(s["dimension"])}</option>' for s in dimensions)
    return (f'<section id="list" class="{CARD} p-6"><div class="flex flex-wrap items-center gap-3">'
            '<h2 class="mr-auto text-lg font-semibold">Issues to fix</h2>'
            f'<input id="text" type="search" placeholder="Search a name or problem" aria-label="Search" class="w-64 {field}">'
            f'<select id="severity" aria-label="Severity" class="{field}"><option value="">All severities</option>{severities}</select>'
            f'<select id="dimension" aria-label="Area" class="{field}"><option value="">All areas</option>{options}</select>'
            '<span id="count" class="text-sm text-slate-500"></span></div>'
            '<p class="mt-1 text-sm text-brand-700">Most serious first.</p>'
            f'<ul id="rows" class="mt-2 divide-y divide-brand-100">{"".join(cards)}</ul>'
            '<p id="none" hidden class="py-8 text-center text-slate-500">Nothing matches these filters.</p></section>')


def render(tabs, hero, body):
    parts = {"__TAILWIND__": (ASSETS / "tailwind.js").read_text(encoding="utf-8"),
             "__TABS__": tabs, "__HERO__": hero, "__BODY__": body}
    # One pass, so text inside the data is never treated as a placeholder.
    return re.sub("|".join(parts), lambda match: parts[match.group()], PAGE)


def empty_page():
    return render("", "", f'<section class="{CARD} p-10 text-center"><h1 class="text-2xl font-bold">No results yet</h1>'
                  '<p class="mt-2 text-brand-700">Press <b>Run validation</b> to check the demo migration.</p></section>')


def write_report(scores, exceptions, data_dir, out_dir, status_map=None):
    """`scores` and `exceptions` are lists of dicts. Returns the path of the written page."""
    overall = next(s for s in scores if s["dimension"] == "OVERALL")
    dimensions = sorted((s for s in scores if s is not overall), key=lambda s: s["dimension"])
    detected = max((e["detected_at"] for e in exceptions), default=None)
    status_map = status_map or {}
    panels = {
        "summary": ("Summary", _summary(overall) + _reconciliation(data_dir, exceptions) + _chart(dimensions) + _scorecard([overall, *dimensions])),
        "issues": (f"Issues ({len(exceptions)})", _exceptions(
            exceptions, dimensions, _document_links(data_dir, out_dir), data_dir, status_map)),
        "customers": ("Customers", population(data_dir, out_dir, exceptions, status_map)),
    }
    tabs = "".join(
        f'<button type="button" data-go="{name}" class="cursor-pointer border-b-4 border-transparent px-4 text-sm '
        'font-semibold text-brand-700 hover:text-brand-900 aria-[current=true]:border-brand-500 '
        f'aria-[current=true]:text-brand-900">{title}</button>' for name, (title, _) in panels.items())
    body = "".join(f'<div data-panel="{name}" class="space-y-6 print:block">{content}</div>'
                   for name, (_, content) in panels.items())
    path = Path(out_dir) / "report.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(tabs, _hero(overall, data_dir, detected), body), encoding="utf-8")
    return path
