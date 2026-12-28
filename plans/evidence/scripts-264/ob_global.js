// Open the global graph with a filter (ARG = the search query, "" for none) and report what it draws.
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
for (const leaf of app.workspace.getLeavesOfType("localgraph").concat(app.workspace.getLeavesOfType("graph"))) leaf.detach();
await sleep(500);
app.commands.executeCommandById("graph:open");
await sleep(2500);
const leaf = app.workspace.getLeavesOfType("graph")[0];
const view = leaf.view;
const [query, arrows] = ARG.split("||");
const engine = view.dataEngine;
if (engine) {
  engine.filterOptions.search.setValue(query || "");
  engine.filterOptions.optionListeners && 0;
  if (engine.displayOptions && arrows) { engine.displayOptions.showArrow = true; }
  engine.requestUpdateSearch ? engine.requestUpdateSearch() : engine.render && engine.render();
  if (engine.displayOptions && arrows && view.renderer.setRenderOptions) view.renderer.setRenderOptions({ showArrow: true });
}
await sleep(7000);
const r = view.renderer;
const nodes = (r.nodes || []).map((n) => n.id);
const links = (r.links || []).map((l) => [l.source.id, l.target.id]);
const kind = (p) => (p.split("/").length === 3 && p.startsWith("data/") ? "entity" : "other");
const count = { "entity->entity": 0, "other->entity": 0, "entity->other": 0, "other->other": 0 };
for (const [a, b] of links) count[`${kind(a)}->${kind(b)}`]++;
const degree = {};
for (const [a, b] of links) { degree[a] = (degree[a] || 0) + 1; degree[b] = (degree[b] || 0) + 1; }
const top = Object.entries(degree).sort((x, y) => y[1] - x[1]).slice(0, 8);
return {
  query, engineKeys: engine ? Object.keys(engine).slice(0, 14) : null,
  nodes: nodes.length, entityNodes: nodes.filter((n) => kind(n) === "entity").length,
  otherNodes: nodes.filter((n) => kind(n) !== "entity"),
  links: links.length, byKind: count, busiest: top,
  entityLinks: links.filter(([a, b]) => kind(a) === "entity" && kind(b) === "entity").map(([a, b]) => `${a.split("/").pop()} -> ${b.split("/").pop()}`).sort(),
};
