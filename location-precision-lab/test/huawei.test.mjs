import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { evaluateHuaweiCall, huaweiExamples } from "../dist/huawei.mjs";
import { applyPolicy } from "../dist/logic.mjs";

const records = readFileSync(new URL("../../harmonyos-intents/location_cases.jsonl", import.meta.url), "utf8")
  .trim().split("\n").map(JSON.parse);
const evaluate = ({ name, param, slots }) => evaluateHuaweiCall({ name, param, slots });
const returnFor = (prediction, access = "granted") => applyPolicy(prediction, 22.54, 114.05, access, "shenzhen", false);

test("Python dataset and browser policies agree on all structured fixtures", () => {
  for (const record of records) {
    const { prediction } = evaluate(record);
    assert.equal(prediction.reference, record.label, record.id);
    if (["不涉及", "待复核"].includes(record.label)) assert.equal(prediction.label, null, record.id);
  }
});

test("all displayed examples use the fitted model and enforce coordinate policy", () => {
  const payloadTypes = ["city", "grid_center", "device_location", "location_not_applicable",
    "needs_review", "city", "location_not_applicable", "needs_review", "device_location", "city", "location_not_applicable"];
  for (const [index, example] of huaweiExamples.entries()) {
    const { prediction } = evaluateHuaweiCall(example.call);
    const { payload } = returnFor(prediction);
    assert.equal(payload.type ?? payload.status, payloadTypes[index], example.title);
  }
  const navigation = evaluate(records.find(row => row.id === "nav-live")).prediction;
  assert.equal(returnFor(navigation, "approximate").payload.status, "precise_location_permission_required");
});

test("action param validates shape without becoming model evidence", () => {
  const { call } = huaweiExamples[0];
  const another = { ...call, param: { city: "南京市", location: { latitude: "32.00", longitude: "118.78" } } };
  assert.deepEqual(evaluateHuaweiCall(another), evaluateHuaweiCall(call));
  assert.deepEqual(evaluateHuaweiCall({ ...another, slots: {} }).prediction, { label: null, reference: "待复核" });
  assert.throws(() => evaluateHuaweiCall({ ...call, param: { ...call.param, slots: call.slots } }), /顶层参数/);
  assert.throws(() => evaluateHuaweiCall({ ...call, param: { travelGuidesType: "Unknown" } }), /顶层参数/);
  assert.throws(() => evaluateHuaweiCall({ ...call, name: "ViewTravelGuides" }), /尚未适配/);
});

test("policy clamps a too-precise model prediction and blocks scope conflicts", () => {
  const { prediction } = evaluateHuaweiCall(huaweiExamples[0].call);
  const elevated = { ...prediction, label: "精确" };
  assert.equal(returnFor(elevated).payload.type, "city");
  const conflict = evaluate(records.find(row => row.id === "travel-conflicting")).prediction;
  assert.equal(returnFor(conflict).payload.status, "needs_review");
});
