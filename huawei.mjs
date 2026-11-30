import bundle from "./huawei-model.mjs";
import { normalize, predict } from "./logic.mjs";

const schema = {
  intents: Object.fromEntries(Object.keys(bundle.names).map(name => [name.toLowerCase(), name])),
  slotKeys: bundle.slotKeys,
  slotValues: bundle.slotValues,
};
const object = value => value !== null && typeof value === "object" && !Array.isArray(value);
const validators = {
  string: value => typeof value === "string",
  number: Number.isFinite,
  object,
  array: Array.isArray,
};

export const huaweiExamples = bundle.examples;

export function evaluateHuaweiCall(call) {
  if (!object(call) || Object.keys(call).length !== 3 || !["name", "param", "slots"].every(key => Object.hasOwn(call, key))) {
    throw new Error("请输入只含 name、param 和 slots 的 JSON 对象。");
  }
  if (typeof call.name !== "string" || !Object.hasOwn(bundle.actions, call.name)) {
    throw new Error("此华为标准意图尚未适配。可从上方样例开始。");
  }
  if (!object(call.param)) throw new Error("param 须使用 JSON 对象。");
  const action = bundle.actions[call.name];
  for (const [key, value] of Object.entries(call.param)) {
    const field = Object.hasOwn(action, key) ? action[key] : undefined;
    if (!field || !validators[field.type](value) || (field.values && !field.values.includes(value))) {
      throw new Error(`不支持的 ${call.name} 顶层参数、取值或类型 · ${key}`);
    }
  }
  const normalized = normalize(call.name, call.slots, schema);
  const { slots, intent } = normalized;
  const key = Object.hasOwn(bundle.sourceSlots, intent) ? bundle.sourceSlots[intent] : undefined;
  const sourceUnclear = intent === "StartNavigate"
    ? slots.track === "no_route" || (slots.track !== "route" && slots[key] !== "device_current")
    : key && (!slots[key] || slots[key] === "unknown");
  if (sourceUnclear || ["unresolved", "intent_mismatch"].includes(slots.anchor)) {
    return { normalized, prediction: { label: null, reference: "待复核" } };
  }
  const prediction = predict(normalized, bundle);
  if (["不涉及", "待复核"].includes(prediction.reference)) prediction.label = null;
  return { normalized, prediction };
}
