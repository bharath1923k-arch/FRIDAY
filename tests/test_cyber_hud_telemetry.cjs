const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const html = fs.readFileSync("frontend/cyber_hud.html", "utf8");
const start = html.indexOf("let telemetryPending = false;");
const end = html.indexOf("    setInterval(fetchTelemetry", start);
assert.ok(start >= 0 && end > start);
const elements = { cpuMetric: {innerText: "--"}, ramMetric: {innerText: "--"} };
const requests = [];
let payload = {success: true, cpu: 0, ram: 42.6};
const context = {
  AbortSignal,
  document: {getElementById: id => elements[id]},
  fetch: async path => {
    requests.push(path);
    return {ok: path === "/api/telemetry/realtime", json: async () => {
      if (payload instanceof Error) throw payload;
      return payload;
    }};
  },
};
vm.createContext(context);
vm.runInContext(html.slice(start, end), context);
(async () => {
  context.document.hidden = true;
  await context.fetchTelemetry();
  assert.equal(requests.length, 0);
  context.document.hidden = false;
  const firstPoll = context.fetchTelemetry();
  await context.fetchTelemetry();
  await firstPoll;
  assert.equal(requests.filter(path => path === "/api/telemetry/realtime").length, 1);
  assert.equal(requests[0], "/api/telemetry/realtime");
  assert.equal(elements.cpuMetric.innerText, "0%");
  assert.equal(elements.ramMetric.innerText, "43%");
  payload = {success: true, ram: "invalid"};
  await context.fetchTelemetry();
  assert.equal(elements.cpuMetric.innerText, "0%");
  assert.equal(elements.ramMetric.innerText, "43%");
  payload = new SyntaxError("Invalid JSON");
  await context.fetchTelemetry();
  assert.equal(elements.cpuMetric.innerText, "0%");
  assert.equal(elements.ramMetric.innerText, "43%");
  payload = {success: false, cpu: 99, ram: 99};
  await context.fetchTelemetry();
  assert.equal(elements.cpuMetric.innerText, "0%");
  assert.equal(elements.ramMetric.innerText, "43%");
})().catch(error => { console.error(error); process.exitCode = 1; });
