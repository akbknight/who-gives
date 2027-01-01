/* One row of the lookup, the same in the page and in code/build.py, which writes the first ten into the file. */
(function (root) {
  "use strict";
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const CAUSES = { education: "schools and colleges", health: "health", human: "food, housing and other help", arts: "arts and museums", nature: "nature and animals", world: "work abroad", funds: "a fund that gives to others", public: "rights, communities, science", religion: "religion", unknown: "" };
  const usd = (v) => {
    if (v === null || v === undefined) return "no return";
    const [n, w] = v >= 1e9 ? [v / 1e9, " billion"] : v >= 1e6 ? [v / 1e6, " million"] : [v, ""];
    return "$" + (w ? n.toLocaleString("en-US", { maximumFractionDigits: n >= 100 ? 0 : n >= 10 ? 1 : 2, minimumFractionDigits: n >= 100 ? 0 : n >= 10 ? 1 : 2 }) : Math.round(n).toLocaleString("en-US")) + w;
  };
  const MONTH = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  const link = (ein, name) => `<a href="https://projects.propublica.org/nonprofits/organizations/${ein.replace(/^0+/, "")}">${esc(name)}</a>`;
  const few = (list, k) => `<ul>${list.slice(0, k).map(([n, v]) => `<li><span>${esc(n)}</span> <b>${usd(v)}</b></li>`).join("")}</ul>`;
  const HEAD = { givers: ["Giver", "Gave in 2025", "In 2024", "Owns", "Where most of it went"], receivers: ["Charity", "Got in 2025", "In 2024", "Givers", "Who gave the most"] };
  function row(kind, r, k) {
    const [ein, name, state] = r, H = HEAD[kind];
    const giver = kind === "givers", now = r[4], before = r[5], third = giver ? usd(r[6]) : r[6].toLocaleString("en-US"), list = giver ? r[8] : r[7];
    const more = giver ? [state, `${r[7].toLocaleString("en-US")} grant${r[7] === 1 ? "" : "s"}`, r[3].slice(5) === "12" ? "" : `year ended in ${MONTH[Number(r[3].slice(5)) - 1]}`] : [state, CAUSES[r[3]]];
    return `<tr><th scope="row">${link(ein, name)}<span class="sub2">${esc(more.filter(Boolean).join(", "))}</span></th><td class="r" data-l="${H[1]}">${usd(now)}</td><td class="r" data-l="${H[2]}">${!giver && !before ? "nothing found" : usd(before)}</td><td class="r" data-l="${H[3]}">${third}</td><td class="to" data-l="${H[4]}">${list.length ? few(list, k) : "No list in the return"}</td></tr>`;
  }
  function table(kind, rows, k) {
    const H = HEAD[kind];
    return `<div class="scroll"><table class="sheet blocks look"><thead><tr>${H.map((h, i) => `<th scope="col"${i && i < 4 ? ' class="r"' : ""}>${h}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => row(kind, r, k)).join("")}</tbody></table></div>`;
  }
  const api = { table, usd, CAUSES };
  if (typeof module !== "undefined") module.exports = api; else root.ROWS = api;
})(typeof window === "undefined" ? globalThis : window);
