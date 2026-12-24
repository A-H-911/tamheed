// Plan 264, M1: the field-size export in Obsidian. Counts only, never a name or a text.
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const mc = app.metadataCache;
const total = (o) => Object.values(o).reduce((n, t) => n + Object.values(t).reduce((a, b) => a + b, 0), 0);
// Wait until the index stops growing.
let last = -1, same = 0, waited = 0;
while (same < 4 && waited < 240000) {
  await sleep(3000); waited += 3000;
  const now = Object.keys(mc.resolvedLinks).length * 1000003 + total(mc.resolvedLinks);
  same = now === last ? same + 1 : 0;
  last = now;
}
const files = app.vault.getMarkdownFiles();
const unresolved = Object.entries(mc.unresolvedLinks).filter(([, t]) => Object.keys(t).length);
const kind = (p) => (p.split("/").length === 3 && p.startsWith("data/") ? "entity" : "other");
const pairs = { "entity->entity": 0, "other->entity": 0, "entity->other": 0, "other->other": 0 };
for (const [src, targets] of Object.entries(mc.resolvedLinks))
  for (const dst of Object.keys(targets)) pairs[`${kind(src)}->${kind(dst)}`]++;
return {
  waitedMs: waited, markdownFiles: files.length,
  entityFiles: files.filter((f) => kind(f.path) === "entity").length,
  encodedNames: files.filter((f) => f.path.includes("%")).length,
  resolvedLinks: total(mc.resolvedLinks), filesWithUnresolved: unresolved.length,
  unresolvedLinks: unresolved.reduce((n, [, t]) => n + Object.keys(t).length, 0),
  distinctPairs: pairs,
};
