// Plan 264, ruling 15: the graph of one export with a filter (ARG). Counts, and one digest of the
// size of each dot, to compare the two formats. No name of a file is returned.
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const mc = app.metadataCache;
let before = -1, same = 0;
while (same < 3) { await sleep(5000); const now = Object.values(mc.resolvedLinks).reduce((n, t) => n + Object.keys(t).length, 0); same = now === before ? same + 1 : 0; before = now; }
for (const leaf of app.workspace.getLeavesOfType("graph")) leaf.detach();
await sleep(500);
app.commands.executeCommandById("graph:open");
await sleep(4000);
const view = app.workspace.getLeavesOfType("graph")[0].view;
const engine = view.dataEngine;
engine.filterOptions.search.setValue(ARG || "");
if (engine.requestUpdateSearch) engine.requestUpdateSearch();
let last = -1, steady = 0, waited = 0;
while (steady < 3 && waited < 180000) {
  await sleep(4000); waited += 4000;
  const now = (view.renderer.nodes || []).length * 1000003 + (view.renderer.links || []).length;
  steady = now === last ? steady + 1 : 0; last = now;
}
const r = view.renderer;
const nodes = (r.nodes || []).map((n) => [n.id, n.weight]).sort((a, b) => (a[0] < b[0] ? -1 : 1));
const links = (r.links || []).map((l) => [l.source.id, l.target.id]);
let hash = 0;
for (const [id, weight] of nodes) { const s = id + ":" + weight; for (let i = 0; i < s.length; i++) hash = (hash * 31 + s.charCodeAt(i)) >>> 0; }
return { query: ARG, nodes: nodes.length, links: links.length, linksOfAFileToItself: links.filter(([a, b]) => a === b).length,
         linksBetweenTwoFiles: links.filter(([a, b]) => a !== b).length,
         sumOfWeights: nodes.reduce((n, x) => n + (x[1] || 0), 0), digestOfTheSizeOfEachDot: hash,
         sampleWeights: nodes.slice(0, 3).map((x) => x[1]) };
