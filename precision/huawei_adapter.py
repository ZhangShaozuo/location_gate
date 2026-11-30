"""Boundary between a Huawei action and the location evidence for a single call."""

from functools import lru_cache
from math import isfinite
from pathlib import Path

from dataset import read
from location_schema import HUAWEI_INTENTS, normalize, rule_label

CATALOG = Path(__file__).resolve().parent.parent / "harmonyos-intents" / "catalog.jsonl"
SOURCE_SLOTS = {
    "StartNavigate": "from_src",
    "RideHailing": "pickup_src",
    "ViewTravelCardCode": "src",
    "SendLogistics": "src",
    "ReserveDinningTable": "src",
    "SearchTravelLocal": "src",
    "ViewLivingIndex": "src",
}
NAMES_BY_INTENT = {intent: name for name, intent in HUAWEI_INTENTS.items()}


@lru_cache(maxsize=1)
def supported_actions():
    catalog = {item["name"]: item for item in read(CATALOG)}
    return {name: catalog[name]["param"] for name in HUAWEI_INTENTS}


def huawei_name(normalized):
    """Map only when the project's action and the Huawei action have the same meaning."""
    if normalized["intent"] == "开始导航" and normalized["slots"].get("track") == "no_route":
        return None
    return NAMES_BY_INTENT.get(normalized["intent"])


def validate_value(value, field):
    kind = field["type"]
    if kind == "number":
        return type(value) is int or (type(value) is float and isfinite(value))
    return isinstance(value, {"string": str, "object": dict, "array": list}[kind])


def normalize_call(call):
    if not isinstance(call, dict) or set(call) != {"name", "param", "slots"}:
        raise ValueError("请输入只含 name、param 和 slots 的 JSON 对象")
    name = call["name"]
    actions = supported_actions()
    if not isinstance(name, str) or name not in actions:
        raise ValueError(f"尚未适配的华为标准意图：{name}")
    param = call["param"]
    if not isinstance(param, dict):
        raise ValueError("param 必须为 JSON 对象")
    for key, value in param.items():
        definition = actions[name].get(key)
        if definition is None or not validate_value(value, definition):
            raise ValueError(f"不支持的 {name} 顶层参数或类型：{key}")
        if definition.get("values") and value not in definition["values"]:
            raise ValueError(f"不支持的 {name} 参数取值：{key}")
    return normalize({"intent": name, "slots": call["slots"]})


def reference_for_call(normalized):
    name = normalized["intent"]
    slots = normalized["slots"]
    role = SOURCE_SLOTS.get(name)
    if slots.get("anchor") in {"unresolved", "intent_mismatch"}:
        return "待复核"
    if name == "StartNavigate":
        # Fixed departure and live device tracking are independent.
        if slots.get("track") == "no_route" or (
            slots.get("track") != "route" and slots.get(role) != "device_current"
        ):
            return "待复核"
    elif role and slots.get(role, "unknown") == "unknown":
        return "待复核"
    return rule_label(normalized)
