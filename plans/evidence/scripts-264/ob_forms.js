// Which link form does Obsidian resolve for a file name that holds "%"? (in the copy vault only)
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const body = [
  "A-slash [a](data/requirements/FR-9%252Fx.md)",
  "B-slash [b](data/requirements/FR-9%2Fx.md)",
  "A-pipe [a](data/requirements/FR-10%257Cx.md)",
  "B-pipe [b](data/requirements/FR-10%7Cx.md)",
].join("\n\n");
const old = app.vault.getAbstractFileByPath("probe.md");
if (old) await app.vault.delete(old);
await app.vault.create("probe.md", body);
await sleep(2500);
return { resolved: app.metadataCache.resolvedLinks["probe.md"], unresolved: app.metadataCache.unresolvedLinks["probe.md"] };
