import { replyForScene } from "./demo-policy.mjs";
import { paintMap } from "./map.mjs";

const el = id => document.getElementById(id);
const text = (id, value) => { el(id).textContent = value; };
const json = value => JSON.stringify(value, null, 2);
const canvas = el("map");
let active = "weather";
let outcome;

function render() {
  const protection = el("protection").checked;
  const permission = el("permission").value;
  outcome = replyForScene(active, protection, permission);
  text("switch-label", protection ? "定位保护已开启" : "定位保护已关闭");
  for (const button of document.querySelectorAll("[data-scene]")) {
    button.setAttribute("aria-pressed", String(button.dataset.scene === active));
  }
  text("user-message", outcome.scene.user);
  text("agent-message", outcome.agentReply);
  text("agent-purpose", outcome.scene.purpose);
  text("request-json", json(outcome.request));
  text("receipt-title", outcome.title);
  text("receipt-detail", outcome.detail);
  text("agent-json", json(outcome.payload));
  text("map-caption", outcome.mapCaption);
  const name = outcome.prediction.reference === "不涉及" ? "与本机定位无关" : outcome.prediction.label;
  text("decision-type", protection ? `精度判定 · ${name}` : "定位保护处于关闭状态");
  text("decision-title", outcome.title);
  text("decision-reason", outcome.reason);
  text("flow-judgment", protection ? `结合意图与位置槽位，判为「${name}」。` : "跳过精度判定，仍受系统授权约束。");
  text("flow-delivery", outcome.detail);
  text("raw-json", json(outcome.system));
  for (const id of ["receipt", "decision", "map-panel"]) el(id).dataset.tier = outcome.tier;
  paintMap(canvas, outcome);
}

function selectView(name) {
  for (const tab of document.querySelectorAll("[data-view]")) {
    tab.setAttribute("aria-pressed", String(tab.dataset.view === name));
  }
  el("agent-phone").classList.toggle("active-phone", name === "agent");
  el("gate-phone").classList.toggle("active-phone", name === "gate");
  if (outcome) paintMap(canvas, outcome);
}

for (const button of document.querySelectorAll("[data-scene]")) {
  button.addEventListener("click", () => { active = button.dataset.scene; render(); });
}
for (const tab of document.querySelectorAll("[data-view]")) {
  tab.addEventListener("click", () => selectView(tab.dataset.view));
}
el("protection").addEventListener("change", render);
el("permission").addEventListener("change", render);
el("reset").addEventListener("click", () => {
  active = "weather";
  el("protection").checked = true;
  el("permission").value = "granted";
  selectView("agent");
  for (const details of document.querySelectorAll("details[open]")) details.open = false;
  render();
});

new ResizeObserver(() => { if (outcome) paintMap(canvas, outcome); }).observe(el("map-panel"));
render();
