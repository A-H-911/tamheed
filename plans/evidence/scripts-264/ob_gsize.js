// Plan 264, M1: the global graph of the field-size export with a filter (ARG). Counts only.
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
for (const leaf of app.workspace.getLeavesOfType("localgraph").concat(app.workspace.getLeavesOfType("graph"))) leaf.detach();
await sleep(500);
app.commands.executeCommandById("graph:open");
await sleep(4000);
const view = app.workspace.getLeavesOfType("graph")[0].view;
const engine = view.dataEngine;
engine.filterOptions.search.setValue(ARG || "");
if (engine.requestUpdateSearch) engine.requestUpdateSearch();
let last = -1, same = 0, waited = 0;
while (same < 3 && waited < 120000) {
  await sleep(4000); waited += 4000;
  const now = (view.renderer.nodes || []).length * 1000003 + (view.renderer.links || []).length;
  same = now === last ? same + 1 : 0;
  last = now;
}
const r = view.renderer;
const nodes = (r.nodes || []).map((n) => n.id);
const links = (r.links || []).map((l) => [l.source.id, l.target.id]);
const kind = (p) => (p.split("/").length === 3 && p.startsWith("data/") ? "entity" : "other");
const family = (p) => (kind(p) === "entity" ? p.split("/")[1] : "(other)");
const byFamily = {};
for (const n of nodes) byFamily[family(n)] = (byFamily[family(n)] || 0) + 1;
const degree = {};
for (const [a, b] of links) { degree[a] = (degree[a] || 0) + 1; degree[b] = (degree[b] || 0) + 1; }
const top = Object.entries(degree).sort((x, y) => y[1] - x[1]).slice(0, 5).map(([p, d]) => [family(p), d]);
const journal = links.filter(([a, b]) => family(a) === "progress_entries" || family(b) === "progress_entries").length;
return {
  query: ARG, waitedMs: waited, nodes: nodes.length,
  otherNodes: nodes.filter((n) => kind(n) !== "entity").length,
  links: links.length, linksWithAJournalEnd: journal, busiestByFamily: top,
  nodesByFamilyTop: Object.entries(byFamily).sort((x, y) => y[1] - x[1]).slice(0, 6),
};
