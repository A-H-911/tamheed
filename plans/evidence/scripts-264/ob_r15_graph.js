// Open the graph of the look vault with the filter of the entity files and with arrows, for a picture.
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
for (const leaf of app.workspace.getLeavesOfType("graph")) leaf.detach();
await sleep(400);
app.commands.executeCommandById("graph:open");
await sleep(3500);
const view = app.workspace.getLeavesOfType("graph")[0].view;
const engine = view.dataEngine;
engine.filterOptions.search.setValue("path:data/phases/ OR path:data/requirements/");
if (engine.requestUpdateSearch) engine.requestUpdateSearch();
const display = engine.displayOptions;
const keys = display ? Object.keys(display).slice(0, 12) : [];
try { engine.setOptions({ showArrow: true }); } catch (e) { /* the option has another name in this build */ }
await sleep(6000);
const r = view.renderer;
const links = (r.links || []).map((l) => [l.source.id, l.target.id]);
return { nodes: (r.nodes || []).length, links: links.length, selfLinks: links.filter(([a, b]) => a === b).length,
         displayKeys: keys, arrow: r.fShowArrow ?? null };
