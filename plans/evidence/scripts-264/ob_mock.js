// Plan 264: open one file in reading view (ARG = path) and report the table's shape. No text.
const file = app.vault.getAbstractFileByPath(ARG);
const leaf = app.workspace.getLeaf(false);
await leaf.openFile(file, { state: { mode: "preview" } });
await new Promise((r) => setTimeout(r, 3500));
const root = document.querySelector(".workspace-leaf.mod-active .markdown-preview-view");
const table = root.querySelector("table");
const rows = table ? [...table.querySelectorAll("tbody tr")].slice(0, 12) : [];
return {
  file: ARG, tables: root.querySelectorAll("table").length,
  columns: table ? table.querySelectorAll("th").length : 0,
  tableWidthPx: table ? Math.round(table.getBoundingClientRect().width) : 0,
  paneWidthPx: Math.round(root.getBoundingClientRect().width),
  firstRowHeightsPx: rows.map((r) => Math.round(r.getBoundingClientRect().height)),
  titleCellWidthPx: rows.length ? Math.round(rows[0].children[1].getBoundingClientRect().width) : 0,
};
