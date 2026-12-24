// Measure the reviewer's claims in the copy vault: backlinks after 2A, page-swallowing constructs, label forms.
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
app.vault.setConfig("userIgnoreFilters", []);
await sleep(3500);
const mc = app.metadataCache;
const back = (path) => {
  const data = mc.getBacklinksForFile(app.vault.getAbstractFileByPath(path)).data;
  return (data instanceof Map ? [...data.keys()] : Object.keys(data)).filter((p) => !p.startsWith("probe/")).map((p) => p.split("/").pop()).sort();
};
const out = { backlinks_FR001: back("data/requirements/FR-001.md"), backlinks_DEC001: back("data/decisions/DEC-001.md"),
              outgoing_FR001: Object.keys(mc.resolvedLinks["data/requirements/FR-001.md"]).map((p) => p.split("/").pop()).sort(),
              outgoing_DEC001: Object.keys(mc.resolvedLinks["data/decisions/DEC-001.md"]).map((p) => p.split("/").pop()).sort(), pages: {} };
const leaf = app.workspace.getLeaf(false);
for (const file of app.vault.getMarkdownFiles().filter((f) => f.path.startsWith("probe/")).sort((a, b) => a.path.localeCompare(b.path))) {
  await leaf.openFile(file, { state: { mode: "preview" } });
  await sleep(900);
  const root = document.querySelector(".workspace-leaf.mod-active .markdown-preview-view");
  const text = root.innerText;
  out.pages[file.basename] = {
    linkIndexed: Object.keys(mc.resolvedLinks[file.path] || {}).length,
    linkRendered: root.querySelectorAll("a.internal-link").length,
    linksHeading: [...root.querySelectorAll("h2")].some((h) => h.innerText.trim() === "Links"),
    markerShown: text.split("\n").filter((l) => l.includes("tamheed:")).length,
    text: text.replace(/\n+/g, " / ").slice(0, 150),
  };
}
return out;
