"""Write the run results as one self-contained HTML page. No server or internet needed."""

import csv
import os
from html import escape
from pathlib import Path
from urllib.parse import quote

SEVERITIES = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CoreGuard report</title>
<style>
:root {{ color-scheme: light dark; --line: #8884; --bad: #c62828; --ok: #2e7d32; }}
body {{ font: 15px/1.5 system-ui, sans-serif; margin: 0 auto; max-width: 1100px; padding: 24px; }}
.tiles {{ display: flex; flex-wrap: wrap; gap: 12px; }}
.tile {{ border: 1px solid var(--line); border-radius: 8px; padding: 12px 18px; }}
.tile b {{ display: block; font-size: 26px; }}
.BLOCKED, .CRITICAL {{ color: var(--bad); font-weight: 600; }}
.READY_FOR_REVIEW {{ color: var(--ok); font-weight: 600; }}
.scroll {{ overflow-x: auto; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border-bottom: 1px solid var(--line); padding: 6px 10px; text-align: left; vertical-align: top; }}
input, select {{ font: inherit; padding: 6px; margin: 0 8px 8px 0; }}
</style>
</head>
<body>
<h1>CoreGuard migration report</h1>
<p>Batch {batch} &middot; synthetic data &middot; detected {detected} UTC</p>
<div class="tiles">{tiles}</div>
<h2>Scorecard</h2>
<div class="scroll"><table>
<tr><th>Dimension</th><th>Exceptions</th><th>Critical</th><th>Customers affected</th>
<th>Customer pass rate</th><th>Status</th></tr>
{scores}
</table></div>
<h2>Exceptions</h2>
<input id="text" type="search" placeholder="Search" aria-label="Search">
<select id="severity" aria-label="Severity"><option value="">All severities</option>{options}</select>
<span id="count"></span>
<div class="scroll"><table>
<thead><tr><th>Severity</th><th>Rule</th><th>Record</th><th>Customer</th><th>What is wrong</th>
<th>Evidence</th><th>File</th></tr></thead>
<tbody id="rows">
{rows}
</tbody></table></div>
<script>
const text = document.getElementById("text"), severity = document.getElementById("severity");
function filter() {{
  let shown = 0;
  for (const row of document.getElementById("rows").rows) {{
    const match = (!severity.value || row.dataset.severity === severity.value)
      && row.textContent.toLowerCase().includes(text.value.toLowerCase());
    row.hidden = !match;
    shown += match;
  }}
  document.getElementById("count").textContent = shown + " shown";
}}
text.oninput = severity.onchange = filter;
filter();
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


def _cells(*values):
    return "".join(f"<td>{escape(str(value))}</td>" for value in values)


def write_report(scores, exceptions, data_dir, out_dir):
    """`scores` and `exceptions` are lists of dicts. Returns the path of the written page."""
    scores = sorted(scores, key=lambda s: (s["dimension"] != "OVERALL", s["dimension"]))
    overall = scores[0]
    links = _document_links(data_dir, out_dir)

    tiles = [("Sign-off status", overall["sign_off_status"]),
             ("Exceptions", overall["exceptions"]),
             ("Critical", overall["critical_exceptions"]),
             ("Customers affected", f"{overall['customers_affected']} of {overall['legacy_customers']}"),
             ("Customer pass rate", f"{overall['customer_pass_rate']:.0%}")]
    tile_html = "".join(f'<div class="tile">{escape(label)}<b class="{escape(str(value))}">'
                        f"{escape(str(value))}</b></div>" for label, value in tiles)

    score_html = "\n".join(
        "<tr>" + _cells(s["dimension"], s["exceptions"], s["critical_exceptions"],
                        s["customers_affected"], f"{s['customer_pass_rate']:.0%}")
        + f'<td class="{escape(s["sign_off_status"])}">{escape(s["sign_off_status"])}</td></tr>'
        for s in scores)

    rows = []
    for e in sorted(exceptions, key=lambda e: (SEVERITIES.index(e["severity"]), e["rule_code"])):
        link = links.get(e["entity_key"])
        anchor = f'<a href="{link[1]}" target="_blank">{link[0]} copy</a>' if link else ""
        severity = escape(e["severity"])
        rows.append(f'<tr data-severity="{severity}"><td class="{severity}">{severity}</td>'
                    + _cells(e["rule_code"], e["entity_key"], e["cif"] or "", e["description"],
                             e["details"] or "")
                    + f"<td>{anchor}</td></tr>")

    detected = max((e["detected_at"] for e in exceptions), default=None)
    page = PAGE.format(
        batch=escape(str(overall["batch_id"])),
        detected=f"{detected:%Y-%m-%d %H:%M}" if detected else "nothing",
        tiles=tile_html, scores=score_html, rows="\n".join(rows),
        options="".join(f"<option>{s}</option>" for s in SEVERITIES))
    path = Path(out_dir) / "report.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")
    return path
