// Open one file in one mode and report what the page shows. ARG = "<path>|<reading|live>"
const [path, mode] = ARG.split("|");
const file = app.vault.getAbstractFileByPath(path);
const leaf = app.workspace.getLeaf(false);
await leaf.openFile(file, { state: mode === "live" ? { mode: "source", source: false } : { mode: "preview" } });
await new Promise((r) => setTimeout(r, 2500));
const active = document.querySelector(".workspace-leaf.mod-active");
const root = active.querySelector(mode === "live" ? ".cm-content" : ".markdown-preview-view");
const text = root.innerText;
const lines = text.split("\n").filter((l) => l.includes("tamheed:"));
return {
  file: app.workspace.getActiveFile().path, mode,
  viewState: leaf.getViewState().state.mode + "/" + leaf.getViewState().state.source,
  headings: [...root.querySelectorAll("h1,h2,h3,.cm-header")].map((h) => h.innerText.trim()).filter(Boolean),
  bold: [...root.querySelectorAll("strong,.cm-strong")].map((e) => e.innerText),
  tables: root.querySelectorAll("table").length,
  tableHeaders: [...root.querySelectorAll("table")].map((t) => [...t.querySelectorAll("th")].map((c) => c.innerText.trim()).join(" | ")),
  listItems: [...root.querySelectorAll("li")].map((e) => e.innerText.trim().slice(0, 70)),
  externalLinks: [...root.querySelectorAll("a.external-link")].map((a) => a.getAttribute("href")),
  internalLinks: [...root.querySelectorAll("a.internal-link,.cm-hmd-internal-link,.cm-link")].length,
  codeBlocks: [...root.querySelectorAll("pre")].map((p) => p.innerText.slice(0, 160)),
  markerLinesVisible: lines.slice(0, 12),
  markerLineCount: lines.length,
  textLength: text.length,
  tail: text.slice(-420),
};
