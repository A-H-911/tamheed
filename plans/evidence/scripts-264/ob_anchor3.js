const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
await sleep(3500);
const file = app.vault.getAbstractFileByPath("guide/anchor-test.md");
const links = (app.metadataCache.getFileCache(file).links || []).map((l) => l.link);
const target = app.vault.getAbstractFileByPath("guide/format.md");
const lines = Object.fromEntries((app.metadataCache.getFileCache(target).headings || []).map((h) => [h.heading, h.position.start.line]));
const out = { linksAsObsidianReadsThem: links, wanted: [lines["The rebuild rule"], lines["The rebuild rule"], lines["A long title in the family table"]], landed: [] };
for (const link of links) {
  const leaf = app.workspace.getLeaf(false);
  await leaf.openFile(file, { state: { mode: "preview" } });
  await sleep(1200);
  await app.workspace.openLinkText(link, "guide/anchor-test.md", false);
  await sleep(2500);
  const view = app.workspace.activeLeaf.view;
  out.landed.push(Math.round(view.currentMode.getScroll()));
}
return out;
