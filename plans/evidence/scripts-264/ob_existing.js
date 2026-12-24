// Plan 264: the global graph with a filter (ARG), with "Existing files only" off and then on. Counts only.
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
for (const leaf of app.workspace.getLeavesOfType("localgraph").concat(app.workspace.getLeavesOfType("graph"))) leaf.detach();
await sleep(500);
app.commands.executeCommandById("graph:open");
await sleep(4000);
const view = app.workspace.getLeavesOfType("graph")[0].view;
const engine = view.dataEngine;
engine.filterOptions.search.setValue(ARG || "");
const settle = async () => {
  let last = -1, same = 0, waited = 0;
  while (same < 3 && waited < 120000) {
    await sleep(4000); waited += 4000;
    const now = (view.renderer.nodes || []).length * 1000003 + (view.renderer.links || []).length;
    same = now === last ? same + 1 : 0;
    last = now;
  }
  const nodes = (view.renderer.nodes || []).map((n) => n.id);
  return { nodes: nodes.length, links: (view.renderer.links || []).length,
           notAFile: nodes.filter((n) => !app.vault.getAbstractFileByPath(n)).length };
};
const out = { query: ARG, optionKeys: Object.keys(engine.options || {}).slice(0, 20) };
for (const hide of [false, true]) {
  const options = { ...engine.getOptions() };
  options.hideUnresolved = hide;
  engine.setOptions(options);
  if (engine.requestUpdateSearch) engine.requestUpdateSearch();
  out[hide ? "existingFilesOnly" : "allTargets"] = await settle();
}
return out;
