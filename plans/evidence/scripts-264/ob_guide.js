// Plan 264, M2: the whole export in Obsidian. Each link of a guide page and of index.md has
// its file, and each anchor is the exact text of a heading of its target. Counts and names of
// pages only.
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const mc = app.metadataCache;
let last = -1, same = 0, waited = 0;
while (same < 3 && waited < 120000) {
  await sleep(3000); waited += 3000;
  const now = Object.keys(mc.resolvedLinks).length;
  same = now === last ? same + 1 : 0;
  last = now;
}
const pages = app.vault.getMarkdownFiles().filter((f) => f.path === "index.md" || f.path.startsWith("guide/"));
const out = { waitedMs: waited, pages: pages.length, links: 0, noFile: [], withAnchor: 0, noHeading: [] };
for (const page of pages) {
  const cache = mc.getFileCache(page);
  for (const link of cache.links || []) {
    out.links++;
    const [path, anchor] = link.link.split("#");
    const dest = path ? mc.getFirstLinkpathDest(path, page.path) : page;
    if (!dest) { out.noFile.push(`${page.path} -> ${path}`); continue; }
    if (anchor === undefined) continue;
    out.withAnchor++;
    const headings = (mc.getFileCache(dest).headings || []).map((h) => h.heading);
    if (!headings.includes(anchor)) out.noHeading.push(`${page.path} -> ${dest.path}#${anchor}`);
  }
}
out.noFileCount = out.noFile.length; out.noFile = out.noFile.slice(0, 8);
out.noHeadingCount = out.noHeading.length; out.noHeading = out.noHeading.slice(0, 8);
// Land on three kinds of heading: plain words, an id, and one with a comma.
const land = async (from, link) => {
  const leaf = app.workspace.getLeaf(false);
  await leaf.openFile(app.vault.getAbstractFileByPath(from), { state: { mode: "preview" } });
  await sleep(1200);
  await app.workspace.openLinkText(link, from, false);
  await sleep(2800);
  const [path, anchor] = link.split("#");
  const dest = mc.getFirstLinkpathDest(path, from);
  const heading = (mc.getFileCache(dest).headings || []).find((h) => h.heading === anchor);
  return { wanted: heading ? heading.position.start.line : null,
           landed: Math.round(app.workspace.activeLeaf.view.currentMode.getScroll()) };
};
const sample = [];
for (const page of pages) {
  for (const link of mc.getFileCache(page).links || []) {
    if (!link.link.includes("#") || link.link.startsWith("#")) continue;
    const anchor = link.link.split("#")[1];
    const kind = anchor.includes(",") ? "comma" : /^[a-z0-9._-]+$/.test(anchor) ? "id" : "words";
    if (!sample.some((s) => s.kind === kind)) sample.push({ kind, from: page.path, link: link.link });
  }
}
out.landing = [];
for (const s of sample) out.landing.push({ kind: s.kind, ...(await land(s.from, s.link)) });
// The whole vault: unresolved links, and where they are.
const unresolved = Object.entries(mc.unresolvedLinks).filter(([, t]) => Object.keys(t).length);
out.unresolvedFiles = unresolved.length;
out.unresolvedInGuideOrIndex = unresolved.filter(([p]) => p === "index.md" || p.startsWith("guide/")).map(([p, t]) => `${p}: ${Object.keys(t).length}`).slice(0, 8);
return out;
