#!/usr/bin/env python3
"""Build and evaluate the Huawei intent adaptation, then export browser inference."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "precision"))

from dataset import SPLITS, dump, read, write
from huawei_adapter import SOURCE_SLOTS, huawei_name, normalize_call, reference_for_call, supported_actions
from location_schema import (
    HUAWEI_INTENTS, KEY_INDEX, LABELS, SEMANTIC_OPS, VALUE_INDEX, normalize, rule_label, semantic_key,
)
from run import evaluate, predictions, train, training_digest

DATA = HERE / "data"
WEB = ROOT / "location-precision-lab" / "dist" / "huawei-model.mjs"
DEMO_IDS = (
    "travel-city", "travel-area", "travel-nearest", "travel-fixed-city",
    "travel-unknown", "metro-device", "metro-specified", "metro-unknown", "nav-live",
    "living-index-device", "living-index-specified",
)
DEMO_TITLES = (
    "旅游攻略 · 使用本机所在城市", "旅游攻略 · 查找本机周边",
    "旅游攻略 · 下游按最近距离排序", "旅游攻略 · 使用用户指定城市",
    "旅游攻略 · 位置来源未知", "乘车码 · 使用本机所在城市",
    "乘车码 · 使用用户指定城市", "乘车码 · 编码来源未知", "导航 · 本机实时引导",
    "生活指数 · 使用本机所在城市", "生活指数 · 使用用户指定城市",
)


def fixtures():
    for row in read(HERE / "location_cases.jsonl"):
        call = {key: row[key] for key in ("name", "param", "slots")}
        normalized = normalize_call(call)
        actual = reference_for_call(normalized)
        if actual != row["label"]:
            raise ValueError(f"{row['id']} 预期 {row['label']}，按规则得到 {actual}")
        yield row, call, normalized


def build(base, output):
    rows = {split: [] for split in (*SPLITS, "controls", "review")}
    covered = Counter()
    for split in (*SPLITS, "controls"):
        for source in read(base / f"{split}.jsonl"):
            normalized = normalize(source)
            name = huawei_name(normalized)
            if name:
                source["intent"] = name
                normalized["intent"] = name
                covered[name] += 1
            source["scenario"] = semantic_key(normalized)
            if rule_label(normalized) != source["label"]:
                raise ValueError(f"原场景标签发生变化：{source['scenario']}")
            rows[split].append(source)
    added = Counter()
    for record, call, normalized in fixtures():
        split = record["split"]
        if split == "demo":
            continue
        rows[split].append({
            "intent": call["name"], "param": call["param"], "slots": call["slots"],
            "label": record["label"], "scenario": semantic_key(normalized),
            "variant": "canonical",
        })
        added[record["name"]] += 1
    seen = {}
    for split, entries in rows.items():
        for row in entries:
            key = row["scenario"]
            if key in seen:
                raise ValueError(f"同一个语义组重复出现在 {seen[key]}、{split}：{key}")
            seen[key] = split
    output.mkdir(parents=True, exist_ok=True)
    for split, entries in rows.items():
        write(output / f"{split}.jsonl", entries)
    summary = {
        "model_input": ["intent", "slots"], "labels": LABELS,
        "semantic_groups_by_split": {split: len(entries) for split, entries in rows.items()},
        "labels_by_split": {split: dict(Counter(row["label"] for row in entries)) for split, entries in rows.items()},
        "renamed_groups": dict(sorted(covered.items())),
        "added_groups": dict(sorted(added.items())),
    }
    dump(output / "dataset_summary.json", summary)
    return summary


def export_web(data, run, output):
    import joblib

    summary = json.loads((run / "training.json").read_text(encoding="utf-8"))
    if summary["training_sha256"] != training_digest(data):
        raise ValueError("指定模型的训练集与数据目录不一致")
    estimator = joblib.load(run / "model.joblib")
    vectorizer, classifier = estimator.steps[0][1], estimator.steps[1][1]
    rules = {}
    for split in (*SPLITS, "controls", "review"):
        for row in read(data / f"{split}.jsonl"):
            if row["intent"] not in HUAWEI_INTENTS:
                continue
            normalized = normalize(row)
            if reference_for_call(normalized) != row["label"]:
                continue
            key = json.dumps([normalized["intent"], normalized["slots"]], ensure_ascii=False,
                             separators=(",", ":"), sort_keys=True)
            rules[key] = row["label"]
    examples = {record["id"]: call for record, call, _ in fixtures()}
    digest = sha256()
    for split in summary["source_splits"]:
        digest.update((data / f"{split}.jsonl").read_bytes())
    bundle = {
        "revision": digest.hexdigest()[:12],
        "names": HUAWEI_INTENTS, "actions": supported_actions(), "sourceSlots": SOURCE_SLOTS,
        "slotKeys": KEY_INDEX, "slotValues": VALUE_INDEX, "semanticOps": sorted(SEMANTIC_OPS),
        "rules": rules,
        "examples": [{"title": title, "call": examples[key]} for key, title in zip(DEMO_IDS, DEMO_TITLES, strict=True)],
        "classes": classifier.classes_.tolist(), "features": vectorizer.vocabulary_,
        "weights": classifier.coef_.tolist(), "bias": classifier.intercept_.tolist(),
    }
    output.write_text("export default " + json.dumps(bundle, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + ";\n",
                      encoding="utf-8")


def predict_call(run, payload):
    import joblib

    normalized = normalize_call(payload)
    reference = reference_for_call(normalized)
    prediction = predictions(joblib.load(run / "model.joblib"), [normalized])[0] if reference in LABELS else None
    return {"normalized": normalized, "rule_reference": reference, "predicted_precision": prediction}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("prepare")
    prepare.add_argument("--base", type=Path, default=ROOT / "normalized-coverage" / "data")
    prepare.add_argument("--out", type=Path, default=DATA)
    fit = commands.add_parser("train")
    fit.add_argument("--data", type=Path, default=DATA)
    fit.add_argument("--run", type=Path, required=True)
    fit.add_argument("--all", action="store_true")
    test = commands.add_parser("test")
    test.add_argument("--data", type=Path, default=DATA)
    test.add_argument("--run", type=Path, required=True)
    export = commands.add_parser("export-web")
    export.add_argument("--data", type=Path, default=DATA)
    export.add_argument("--run", type=Path, required=True)
    export.add_argument("--out", type=Path, default=WEB)
    predict = commands.add_parser("predict")
    predict.add_argument("--run", type=Path, required=True)
    predict.add_argument("--input", required=True)
    args = parser.parse_args()
    if args.command == "prepare":
        result = build(args.base, args.out)
    elif args.command == "train":
        result = train(args.data, args.run, args.all)
    elif args.command == "test":
        result = evaluate(args.data, args.run)
    elif args.command == "export-web":
        export_web(args.data, args.run, args.out)
        result = {"web": str(args.out), "sha256": sha256(args.out.read_bytes()).hexdigest()}
    else:
        result = predict_call(args.run, json.loads(args.input))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
