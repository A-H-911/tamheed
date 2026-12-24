const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const probe = app.vault.getAbstractFileByPath("probe.md");
if (probe) await app.vault.delete(probe);
const leaf = app.workspace.getLeaf(false);
await leaf.openFile(app.vault.getAbstractFileByPath("data/requirements/FR-001.md"), { state: { mode: "preview" } });
await sleep(800);
const ok = app.commands.executeCommandById("graph:open-local");
await sleep(6000);
const rl = app.metadataCache.resolvedLinks;
const pairs = Object.entries(rl).flatMap(([s, t]) => Object.keys(t).map((d) => [s, d]));
const entity = (p) => p.split("/").length === 3;
return { localGraphOpened: ok, graphLeaves: app.workspace.getLeavesOfType("localgraph").length,
  linksBetweenEntityFiles: pairs.filter(([s, d]) => entity(s) && entity(d) && s !== d).length,
  FR001_to_DEC001: !!(rl["data/requirements/FR-001.md"] || {})["data/decisions/DEC-001.md"],
  DEC001_to_FR001: !!(rl["data/decisions/DEC-001.md"] || {})["data/requirements/FR-001.md"] };
