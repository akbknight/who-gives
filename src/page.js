(function () {
  "use strict";
  const $ = (id) => document.getElementById(id), D = window.CHARTS, money = (v) => "$" + v.toFixed(1) + " billion";

  /* What foundations gave, 2012 to 2025 */
  GB.lineChart($("years"), {
    label: "What private foundations gave each year, in billions of dollars", height: 320, x: D.years.x,
    series: [{ name: "Gave", values: D.years.gave, color: "var(--c1)", dots: true }],
    y: { min: 0, max: 120, step: 20, fmt: (v) => "$" + v }, ticks: D.years.x.map((y, i) => ({ i, label: String(y) })).filter((t) => [0, 3, 7, 10, 13].includes(t.i)),
    tip: (i) => `<b>${D.years.x[i]}</b><br>${D.years.gave[i] === null ? "No table from the IRS" : money(D.years.gave[i])}`,
  });

  /* Donor-advised funds: in and out */
  GB.lineChart($("funds"), {
    label: "Money that went into and came out of donor-advised funds, in billions of dollars", height: 320, x: D.funds.x,
    series: [{ name: "Went in", values: D.funds.got, color: "var(--c1)", dots: true }, { name: "Came out", values: D.funds.gave, color: "var(--c3)", dots: true }],
    y: { min: 0, max: 120, step: 20, fmt: (v) => "$" + v }, ticks: D.funds.x.map((y, i) => ({ i, label: String(y) })),
    tip: (i) => `<b>${D.funds.x[i]}</b><br>Went in ${money(D.funds.got[i])}<br>Came out ${money(D.funds.gave[i])}<br>Held ${money(D.funds.held[i])}`,
  });

  /* The lookup. The first ten givers are already in the page, the lists come when somebody asks. */
  const STATES = { AL: "alabama", AK: "alaska", AZ: "arizona", AR: "arkansas", CA: "california", CO: "colorado", CT: "connecticut", DE: "delaware", DC: "district of columbia", FL: "florida", GA: "georgia", HI: "hawaii", ID: "idaho", IL: "illinois", IN: "indiana", IA: "iowa", KS: "kansas", KY: "kentucky", LA: "louisiana", ME: "maine", MD: "maryland", MA: "massachusetts", MI: "michigan", MN: "minnesota", MS: "mississippi", MO: "missouri", MT: "montana", NE: "nebraska", NV: "nevada", NH: "new hampshire", NJ: "new jersey", NM: "new mexico", NY: "new york", NC: "north carolina", ND: "north dakota", OH: "ohio", OK: "oklahoma", OR: "oregon", PA: "pennsylvania", RI: "rhode island", SC: "south carolina", SD: "south dakota", TN: "tennessee", TX: "texas", UT: "utah", VT: "vermont", VA: "virginia", WA: "washington", WV: "west virginia", WI: "wisconsin", WY: "wyoming" };
  const plain = (s) => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f.']/g, "").replace(/[^a-z0-9]+/g, " ").trim();
  const box = $("q"), more = $("more"), count = $("count"), host = $("list"), lists = {}, SAY = { givers: "givers", receivers: "charities" };
  let kind = "givers", shown = 10, ask = 0;
  const load = (k) => (lists[k] = lists[k] || fetch(`data/${k}.json`).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).then((rows) => rows.map((r) => [r, " " + plain(r[1]) + " "])));
  async function draw() {
    const mine = ++ask, k = kind, typed = plain(box.value);
    let rows;
    try { rows = await load(k); } catch { delete lists[k]; count.textContent = "The list didn't load. Reload the page to try again."; return; }
    if (mine !== ask) return;
    const code = Object.keys(STATES).find((s) => STATES[s] === typed || s.toLowerCase() === typed), words = typed.split(" ").filter(Boolean);
    const near = ([, n]) => (n === ` ${typed} ` ? 0 : n.startsWith(" " + typed) ? 1 : n.includes(" " + typed) ? 2 : 3);   // the name itself first, then by size
    const found = rows.filter(([r, n]) => !typed || (code && r[2] === code) || words.every((w) => n.includes(" " + w)));
    const hit = (typed && !code ? found.sort((a, b) => near(a) - near(b)) : found).map(([r]) => r), part = hit.slice(0, shown);
    if (!hit.length) {                                     // maybe it's in the other list
      const o = k === "givers" ? "receivers" : "givers", others = await load(o).catch(() => []), n = others.filter(([, x]) => words.every((w) => x.includes(" " + w))).length;
      if (mine !== ask) return;
      host.innerHTML = `<p class="none">No name like that among the ${rows.length.toLocaleString("en-US")} biggest ${SAY[k]}. ` + (n ? `<button class="link" type="button" id="other">Look at ${n.toLocaleString("en-US")} ${n === 1 ? SAY[o].replace("charities", "charity").replace("givers", "giver") : SAY[o]}</button> with it.</p>` : `Try one word of it, or search all nonprofits at <a href="https://projects.propublica.org/nonprofits/">ProPublica</a>.</p>`);
      if (n) $("other").addEventListener("click", () => document.querySelector(`[data-list=${o}]`).click());
    } else host.innerHTML = ROWS.table(k, part, hit.length <= 3 ? 5 : 3);
    more.hidden = hit.length <= shown;
    count.textContent = !hit.length ? "" : typed ? `${part.length === hit.length ? "" : part.length + " of "}${hit.length.toLocaleString("en-US")} found` : `The ${part.length} biggest of ${rows.length.toLocaleString("en-US")}`;
  }
  box.addEventListener("input", () => { shown = 10; draw(); });
  more.addEventListener("click", () => { shown += 20; draw(); });
  document.querySelectorAll("[data-list]").forEach((b) => b.addEventListener("click", () => {
    kind = b.dataset.list; shown = 10;
    document.querySelectorAll("[data-list]").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    draw();
  }));
  if (box.value) draw();
})();
