// Plan 264, ruling 15, step 1: what Obsidian does with the proposed look. ARG = the part to run.
// Counts, line numbers and the texts of generated headings only. No stored text is returned.
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const mc = app.metadataCache;
let last = -1, same = 0, waited = 0;
while (same < 2 && waited < 60000) {
  await sleep(1500); waited += 1500;
  const now = Object.keys(mc.resolvedLinks).length;
  same = now === last ? same + 1 : 0;
  last = now;
}
const STATE = { reading: { mode: "preview" }, live: { mode: "source", source: false } };
const headingsOf = (path) => (mc.getFileCache(app.vault.getAbstractFileByPath(path)).headings || [])
  .map((h) => ({ text: h.heading, line: h.position.start.line, level: h.level }));
const land = async (from, link, mode) => {
  const leaf = app.workspace.getLeaf(false);
  await leaf.openFile(app.vault.getAbstractFileByPath(from), { state: STATE[mode] });
  await sleep(700);
  // go to the top first, so that a link that does not land leaves the page at its top
  app.workspace.activeLeaf.view.currentMode.applyScroll(0);
  if (mode === "live" && app.workspace.activeLeaf.view.editor) app.workspace.activeLeaf.view.editor.setCursor(0, 0);
  document.querySelectorAll(".is-flashing").forEach((e) => e.classList.remove("is-flashing"));
  await sleep(500);
  await app.workspace.openLinkText(link, from, false);
  await sleep(2200);
  const view = app.workspace.activeLeaf.view;
  const file = app.workspace.getActiveFile()?.path;
  const scroll = Math.round(view.currentMode.getScroll());
  const flash = document.querySelector(".workspace-leaf.mod-active .is-flashing");
  const cursor = mode === "live" && view.editor ? view.editor.getCursor().line : null;
  const heads = file ? headingsOf(file) : [];
  const at = cursor !== null ? cursor : scroll;
  const on = heads.filter((h) => h.line <= at + 1).pop();
  return { file, scroll, cursor, flash: flash ? flash.innerText.trim().slice(0, 60) : null,
           on: on ? `${on.text} @${on.line}` : "(top)" };
};
const out = { waitedMs: waited };

if (ARG === "match") {
  const from = "probe/match.md";
  const links = (mc.getFileCache(app.vault.getAbstractFileByPath(from)).links || []);
  out.headings = headingsOf(from).map((h) => `${h.line}: ${"#".repeat(h.level)} ${h.text}`);
  out.rows = [];
  for (const link of links) {
    const row = { shown: link.displayText, asObsidianReadsIt: link.link };
    for (const mode of ["reading", "live"]) {
      const got = await land(from, link.link, mode);
      row[mode] = `${got.file === from ? "" : got.file + " "}${got.on}${got.flash ? " | flash: " + got.flash : ""}`;
    }
    out.rows.push(row);
  }
}

if (ARG === "hazard") {
  const marks = ["CELL-AFTER", "PARA-AFTER-1", "TABLE-AFTER", "LIST-AFTER", "PARA-AFTER-2"];
  out.pages = [];
  for (const name of ["raw-math", "raw-comment", "raw-pair-math", "raw-pair-comment", "clean", "link-math", "link-url", "link-bold-cut"]) {
    const row = { page: name };
    for (const mode of ["reading", "live"]) {
      const leaf = app.workspace.getLeaf(false);
      await leaf.openFile(app.vault.getAbstractFileByPath(`probe/${name}.md`), { state: STATE[mode] });
      await sleep(1800);
      const root = document.querySelector(".workspace-leaf.mod-active " + (mode === "live" ? ".cm-content" : ".markdown-preview-view"));
      const text = root.innerText;
      row[mode] = {
        seen: marks.filter((m) => text.includes(m)).length + " of 5",
        missing: marks.filter((m) => !text.includes(m)),
        tables: root.querySelectorAll("table").length,
        math: root.querySelectorAll(".math, mjx-container, .cm-math").length,
        links: root.querySelectorAll("a.internal-link, a.external-link, .cm-hmd-internal-link, .cm-link").length,
        cellText: (root.querySelector("table td:nth-child(2)")?.innerText || "").slice(0, 70),
      };
    }
    out.pages.push(row);
  }
}

if (ARG === "pages") {
  // Each cell link of each look page: does it land on its intended heading, in both modes?
  out.pages = [];
  const files = app.vault.getMarkdownFiles().filter((f) => /^data\/[a-z_]+\/[^/]+\.md$/.test(f.path) || f.path === "data/omissions.md");
  for (const file of files) {
    const heads = headingsOf(file.path);
    const links = (mc.getFileCache(file).links || []).filter((l) => l.link.includes("#") && mc.getFirstLinkpathDest(l.link.split("#")[0], file.path)?.path === file.path);
    const row = { page: file.path, links: links.length, reading: 0, live: 0, wrong: [] };
    for (const link of links.slice(0, 12)) {
      const anchor = link.link.split("#")[1];
      const wanted = heads.filter((h) => h.text === anchor);
      for (const mode of ["reading", "live"]) {
        const got = await land(file.path, link.link, mode);
        const hit = wanted.length && (got.flash === wanted[wanted.length - 1].text || got.cursor === wanted[wanted.length - 1].line
          || got.on.startsWith(anchor + " @" + wanted[wanted.length - 1].line));
        if (hit) row[mode]++;
        else row.wrong.push(`${mode}: wanted "${anchor}" (${wanted.map((h) => h.line).join(",") || "no such heading"}), got ${got.on}${got.flash ? " | flash " + got.flash : ""}`);
      }
    }
    row.wrong = row.wrong.slice(0, 4);
    out.pages.push(row);
  }
}

if (ARG === "graph") {
  const self = Object.entries(mc.resolvedLinks).filter(([from, to]) => to[from]).map(([from, to]) => [from, to[from]]);
  out.selfLinksInTheCache = self.length;
  out.selfExample = self.slice(0, 2);
  out.unresolvedTargets = Object.values(mc.unresolvedLinks).reduce((n, t) => n + Object.keys(t).length, 0);
  app.commands.executeCommandById("graph:open");
  await sleep(5000);
  const r = app.workspace.getLeavesOfType("graph")[0].view.renderer;
  const links = (r.links || []).map((l) => [l.source.id, l.target.id]);
  out.graph = { nodes: (r.nodes || []).length, links: links.length, selfLinks: links.filter(([a, b]) => a === b).length };
  const backlinks = mc.getBacklinksForFile ? mc.getBacklinksForFile(app.vault.getAbstractFileByPath("data/phases/PH-7.md")) : null;
  out.backlinksOfPH7HoldItself = backlinks ? Object.keys(backlinks.data || {}).includes("data/phases/PH-7.md") : "no such call";
}

if (ARG === "outline") {
  out.pages = {};
  for (const file of app.vault.getMarkdownFiles().filter((f) => /^data\/(document_sections|adrs|requirements)\//.test(f.path))) {
    const record = file.basename;
    out.pages[file.path] = headingsOf(file.path).map((h) => `${"#".repeat(h.level)} ` +
      (h.text.endsWith(" of " + record) || ["Links", "Long texts", record].includes(h.text) ? h.text : "(a heading of a stored text)"));
  }
}

if (ARG === "liveclick") {
  const from = "probe/match.md";
  const leaf = app.workspace.getLeaf(false);
  await leaf.openFile(app.vault.getAbstractFileByPath(from), { state: STATE.live });
  await sleep(2000);
  const root = document.querySelector(".workspace-leaf.mod-active .cm-content");
  const inTable = [...root.querySelectorAll("table a, .cm-table-widget a")];
  out.linksRenderedInTheTable = inTable.length;
  out.firstKinds = inTable.slice(0, 3).map((a) => `${a.className} | ${a.getAttribute("data-href") || a.getAttribute("href")}`);
  const target = inTable.find((a) => (a.getAttribute("data-href") || "").includes("exit_criteria"));
  if (target) {
    target.dispatchEvent(new MouseEvent("mousedown", { bubbles: true }));
    target.dispatchEvent(new MouseEvent("mouseup", { bubbles: true }));
    target.click();
    await sleep(1800);
    const view = app.workspace.activeLeaf.view;
    const heads = headingsOf(from);
    const cursor = view.editor.getCursor().line, scroll = Math.round(view.currentMode.getScroll());
    out.afterClick = { cursor, scroll, wanted: heads.find((h) => h.text === "exit_criteria of WBS-40.93")?.line,
                       stillInLive: leaf.getViewState().state.mode + "/" + leaf.getViewState().state.source };
  }
}
if (ARG === "cache") {
  // Each link of a record to a heading of its own file: by the measured rule (the first heading
  // with that text, letter case aside), is that heading the one directly before its marker?
  out.files = 0; out.links = 0; out.right = 0; out.wrong = [];
  for (const file of app.vault.getMarkdownFiles().filter((f) => f.path.startsWith("data/"))) {
    const cache = mc.getFileCache(file);
    const text = (await app.vault.cachedRead(file)).split("\n");
    const intended = new Set();
    text.forEach((line, at) => { if (line.startsWith("<!-- tamheed:value ") && (text[at - 2] || "").startsWith("### ")) intended.add(at - 2); });
    const own = (cache.links || []).filter((l) => l.link.includes("#") && mc.getFirstLinkpathDest(l.link.split("#")[0], file.path)?.path === file.path);
    if (own.length) out.files++;
    for (const link of own) {
      out.links++;
      const anchor = link.link.split("#")[1].toLowerCase();
      const first = (cache.headings || []).find((h) => h.heading.toLowerCase() === anchor);
      const wantedLine = [...intended].find((at) => text[at].slice(4).toLowerCase() === anchor && text[at].slice(4) === link.link.split("#")[1]);
      if (first && first.position.start.line === wantedLine) out.right++;
      else out.wrong.push(`${file.path}: "${link.link.split("#")[1]}" -> ${first ? "line " + first.position.start.line : "no heading in the index"}, intended line ${wantedLine}`);
    }
  }
  // family tables: each link to a heading of a record file
  out.familyLinks = 0; out.familyRight = 0; out.familyWrong = [];
  for (const file of app.vault.getMarkdownFiles().filter((f) => /^data\/[a-z_-]+\.md$/.test(f.path) && f.path !== "data/omissions.md")) {
    for (const link of (mc.getFileCache(file).links || []).filter((l) => l.link.includes("#"))) {
      out.familyLinks++;
      const dest = mc.getFirstLinkpathDest(link.link.split("#")[0], file.path);
      const anchor = link.link.split("#")[1].toLowerCase();
      const hit = dest && (mc.getFileCache(dest).headings || []).find((h) => h.heading.toLowerCase() === anchor);
      if (hit) out.familyRight++; else out.familyWrong.push(`${file.path} -> ${link.link.split("#")[0]}`);
    }
  }
  out.familyWrong = out.familyWrong.slice(0, 5);
}

if (ARG === "sample") {
  const picks = [["data/phases/PH-7.md", 0], ["data/phases/PH-7.md", 1], ["data/adrs/ADR-0001.md", 0], ["data/defects/DEF-001.md", 0],
                 ["data/document_sections/SEC-004.md", 0], ["data/requirements/FR%20904%2Fa.md", 0], ["data/requirements/FR-903.md", 2],
                 ["data/requirements/FR-903.md", 6], ["data/omissions.md", 0]];
  out.rows = [];
  for (const [path, n] of picks) {
    const file = app.vault.getAbstractFileByPath(path);
    const own = (mc.getFileCache(file).links || []).filter((l) => l.link.includes("#") && mc.getFirstLinkpathDest(l.link.split("#")[0], path)?.path === path);
    const link = own[n];
    if (!link) { out.rows.push({ path, n, note: "no such link" }); continue; }
    const row = { path, anchor: link.link.split("#")[1] };
    for (const mode of ["reading", "live"]) { const got = await land(path, link.link, mode); row[mode] = `${got.on}${got.flash ? " | flash: " + got.flash : ""}`; }
    out.rows.push(row);
  }
  // from a family table into a record
  const fam = "data/phases-look-a.md";
  const flink = (mc.getFileCache(app.vault.getAbstractFileByPath(fam)).links || []).find((l) => l.link.includes("#"));
  const row = { path: fam, link: flink.link };
  for (const mode of ["reading", "live"]) { const got = await land(fam, flink.link, mode); row[mode] = `${got.file} ${got.on}${got.flash ? " | flash: " + got.flash : ""}`; }
  out.rows.push(row);
}
if (ARG === "edges") {
  // The links between two different files, as one number and one digest, to compare two exports.
  let waitMore = 0, before = -1;
  while (waitMore < 3) { await sleep(5000); const now = Object.values(mc.resolvedLinks).reduce((n, t) => n + Object.keys(t).length, 0); waitMore = now === before ? waitMore + 1 : 0; before = now; }
  const pairs = [];
  let self = 0;
  for (const [from, targets] of Object.entries(mc.resolvedLinks)) for (const to of Object.keys(targets)) { if (from === to) self++; else pairs.push(from + " -> " + to); }
  pairs.sort();
  let hash = 0;
  for (const pair of pairs) for (let i = 0; i < pair.length; i++) hash = (hash * 31 + pair.charCodeAt(i)) >>> 0;
  out.files = app.vault.getMarkdownFiles().length;
  out.pairsBetweenTwoFiles = pairs.length; out.digest = hash; out.filesThatLinkToThemselves = self;
  out.unresolvedTargets = Object.values(mc.unresolvedLinks).reduce((n, t) => n + Object.keys(t).length, 0);
  out.unresolvedSources = Object.entries(mc.unresolvedLinks).filter(([, t]) => Object.keys(t).length).length;
}
return out;
