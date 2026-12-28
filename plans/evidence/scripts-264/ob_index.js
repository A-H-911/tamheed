// Checks 1, 2 and 5 from Obsidian's own link index.
const mc = app.metadataCache;
await new Promise((r) => setTimeout(r, 1500));
const files = app.vault.getMarkdownFiles().map((f) => f.path).sort();
const resolved = mc.resolvedLinks;
const unresolved = {};
for (const [src, targets] of Object.entries(mc.unresolvedLinks)) {
  if (Object.keys(targets).length) unresolved[src] = targets;
}
const totalResolved = Object.values(resolved).reduce((n, t) => n + Object.values(t).reduce((a, b) => a + b, 0), 0);
const backlinks = (path) => {
  const file = app.vault.getAbstractFileByPath(path);
  const data = mc.getBacklinksForFile(file).data;
  const keys = data instanceof Map ? [...data.keys()] : Object.keys(data);
  return keys.sort();
};
return {
  version: (window.require ? window.require("electron").ipcRenderer.sendSync("version") : null),
  markdownFiles: files.length,
  encodedFiles: files.filter((f) => f.includes("%")),
  totalResolvedLinks: totalResolved,
  unresolved,
  check1_AC001_links: resolved["data/acceptance_criteria/AC-001.md"],
  check1_trace_edges: resolved["data/trace-edges.md"],
  check1_requirements_table: resolved["data/requirements.md"],
  check2_backlinks_FR001: backlinks("data/requirements/FR-001.md"),
  check2_FR001_out: resolved["data/requirements/FR-001.md"],
  check5_checks_md: resolved["checks.md"],
  check5_AC002: resolved["data/acceptance_criteria/AC-002.md"],
  check5_backlinks_encoded: backlinks("data/requirements/FR-9%2Fx.md"),
};
