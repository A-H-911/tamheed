// Plan 264, M1: classify the unresolved links of the field-size export. Shapes and counts only.
const mc = app.metadataCache;
const shape = (t) => {
  if (/^(\.\.\/)?[a-z_]+\/[^/]+\.md$/.test(t) || /^[a-z_]+\/[^/]+\.md$/.test(t)) return "like a link of the tool (table/name.md)";
  if (/^data\//.test(t)) return "starts with data/";
  if (/\.(py|md|json|sql|js|ts|html|css|txt|yml|yaml|toml|cs|sh|ps1)$/i.test(t)) return "a file path with an extension";
  if (/^[A-Z]{2,5}-[0-9]+$/.test(t)) return "a bare id";
  if (/\//.test(t)) return "another path";
  return "another text";
};
const byShape = {}, byFamily = {}, where = { "in a value block or prose": 0, "in a table cell row": 0, "in a built block": 0, "not found as written": 0 };
let wikilinks = 0, markdownLinks = 0;
for (const [src, targets] of Object.entries(mc.unresolvedLinks)) {
  const names = Object.keys(targets);
  if (!names.length) continue;
  const family = src.split("/").length === 3 ? src.split("/")[1] : src;
  byFamily[family] = (byFamily[family] || 0) + names.length;
  const cache = mc.getCache(src);
  const text = await app.vault.cachedRead(app.vault.getAbstractFileByPath(src));
  const lines = text.split("\n");
  for (const link of (cache.links || []).concat(cache.embeds || [])) {
    const dest = mc.getFirstLinkpathDest(link.link.split("#")[0], src);
    if (dest) continue;
    byShape[shape(link.link)] = (byShape[shape(link.link)] || 0) + 1;
    if (link.original.startsWith("[[") || link.original.startsWith("![[")) wikilinks++; else markdownLinks++;
    const at = link.position.start.line;
    let inBuilt = false, inValue = false;
    for (let i = at; i >= 0; i--) {
      if (/^<!-- tamheed:end-built /.test(lines[i]) || /^<!-- tamheed:end /.test(lines[i])) break;
      if (/^<!-- tamheed:built /.test(lines[i])) { inBuilt = true; break; }
      if (/^<!-- tamheed:value /.test(lines[i])) { inValue = true; break; }
    }
    if (inBuilt) where["in a built block"]++;
    else if (inValue) where["in a value block or prose"]++;
    else if (lines[at].startsWith("|")) where["in a table cell row"]++;
    else where["not found as written"]++;
  }
}
return { byShape, where, wikilinks, markdownLinks, bySourceFamily: byFamily };
