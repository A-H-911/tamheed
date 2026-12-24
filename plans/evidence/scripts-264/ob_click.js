// Click rendered links in Reading view and report the file that opens.
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const open = async (path) => {
  const leaf = app.workspace.getLeaf(false);
  await leaf.openFile(app.vault.getAbstractFileByPath(path), { state: { mode: "preview" } });
  await sleep(1800);
  return document.querySelector(".workspace-leaf.mod-active .markdown-preview-view");
};
const clickAll = async (source, pick) => {
  const out = [];
  let root = await open(source);
  const count = [...root.querySelectorAll("a.internal-link")].filter(pick).length;
  for (let i = 0; i < count; i++) {
    root = await open(source);
    const link = [...root.querySelectorAll("a.internal-link")].filter(pick)[i];
    const href = link.getAttribute("data-href");
    const text = link.innerText;
    const unresolved = link.classList.contains("is-unresolved");
    link.click();
    await sleep(1500);
    out.push({ text, href, unresolved, opened: app.workspace.getActiveFile()?.path });
  }
  return out;
};
return {
  check5_checks_md: await clickAll("checks.md", (a) => (a.getAttribute("data-href") || "").includes("FR-9")),
  check5_AC002: await clickAll("data/acceptance_criteria/AC-002.md", () => true),
  check1_AC001: await clickAll("data/acceptance_criteria/AC-001.md", () => true),
  check1_trace_edges: await clickAll("data/trace-edges.md", () => true),
  check1_requirements_table: await clickAll("data/requirements.md", () => true),
  check1_encoded_pipe_file: await clickAll("data/requirements/FR-10%7Cx.md", () => true),
};
