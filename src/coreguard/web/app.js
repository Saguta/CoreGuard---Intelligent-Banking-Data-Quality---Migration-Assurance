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
