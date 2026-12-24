// Drive the isolated Obsidian of the T0 check over the DevTools protocol.
// usage: node cdp.mjs <port> <js-file> [screenshot.png]
// The js file is the body of an async function. Its return value is printed as JSON.
import { readFileSync, writeFileSync } from "node:fs";

const [port, jsFile, shot] = process.argv.slice(2);
const pages = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
const page = pages.find((p) => p.type === "page" && p.url.startsWith("app://obsidian.md/index.html"));
if (!page) throw new Error("no Obsidian page on the debug port");
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((ok, bad) => { ws.onopen = ok; ws.onerror = bad; });
let next = 0;
const waiting = new Map();
ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  if (waiting.has(message.id)) { waiting.get(message.id)(message); waiting.delete(message.id); }
};
const send = (method, params = {}) => new Promise((ok) => {
  const id = ++next;
  waiting.set(id, ok);
  ws.send(JSON.stringify({ id, method, params }));
});
if (process.env.VIEWPORT) {
  const [width, height] = process.env.VIEWPORT.split("x").map(Number);
  await send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false });
}
const body = `const ARG = ${JSON.stringify(process.env.ARG || "")};\n` + readFileSync(jsFile, "utf8");
const out = await send("Runtime.evaluate", {
  expression: `(async () => { ${body} })()`, awaitPromise: true, returnByValue: true,
});
if (out.result.exceptionDetails) {
  console.log("EXCEPTION", JSON.stringify(out.result.exceptionDetails.exception?.description || out.result.exceptionDetails));
} else {
  console.log(JSON.stringify(out.result.result.value, null, 1));
}
if (shot) {
  const png = await send("Page.captureScreenshot", { format: "png" });
  writeFileSync(shot, Buffer.from(png.result.data, "base64"));
  console.log("screenshot:", shot);
}
ws.close();
