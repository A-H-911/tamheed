// Measure two fixes for the graph, in the copy vault only.
// ARG = "ignore" (set Excluded files) | "clear" (remove it) | "read" (just read the graphs)
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const kind = (p) => (p.split("/").length === 3 && p.startsWith("data/") ? "entity" : "other");
if (ARG === "ignore") {
  app.vault.setConfig("userIgnoreFilters", ["index.md", "checks.md", "guide/", "data/trace-edges.md", "/^data\\/[^\\/]+\\.md$/"]);
} else if (ARG === "clear") {
  app.vault.setConfig("userIgnoreFilters", []);
}
await sleep(1500);
const read = async (command, type) => {
  for (const leaf of app.workspace.getLeavesOfType("localgraph").concat(app.workspace.getLeavesOfType("graph"))) leaf.detach();
  await sleep(400);
  const main = app.workspace.getLeaf(false);
  await main.openFile(app.vault.getAbstractFileByPath("data/requirements/FR-001.md"), { state: { mode: "preview" } });
  await sleep(600);
  app.commands.executeCommandById(command);
  await sleep(6000);
  const view = app.workspace.getLeavesOfType(type)[0].view;
  const nodes = (view.renderer.nodes || []).map((n) => n.id);
  const links = (view.renderer.links || []).map((l) => [l.source.id, l.target.id]);
  return { nodes: nodes.length, others: nodes.filter((n) => kind(n) === "other"),
           links: links.length, entityLinks: links.filter(([a, b]) => kind(a) === "entity" && kind(b) === "entity").length };
};
const out = { setting: app.vault.getConfig("userIgnoreFilters") };
out.global = await read("graph:open", "graph");
out.local = await read("graph:open-local", "localgraph");
const fr = app.vault.getAbstractFileByPath("data/requirements/FR-001.md");
const back = app.metadataCache.getBacklinksForFile(fr).data;
out.backlinksOfFR001 = (back instanceof Map ? [...back.keys()] : Object.keys(back)).length;
out.searchIgnoresThem = app.metadataCache.isUserIgnored ? app.metadataCache.isUserIgnored("data/requirements.md") : null;
return out;
