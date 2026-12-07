#!/usr/bin/env python3
"""Generate and verify a paired Chinese and English location-precision corpus."""

import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

from cases import candidates
from locale_data import INTENTS_EN, LABELS_EN, SLOTS_EN, VALUES_EN

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT / "precision"), str(ROOT / "normalized-coverage")]

from dataset import read, write
from location_schema import INTENT_CODES_BY_NAME, KEYS, LABELS, VALUES, normalize, rule_label, semantic_key
from matrix import ACTIONS

NAMES_ZH = {code: name for name, code in INTENT_CODES_BY_NAME.items()}
SLOTS_ZH = {key: KEYS[key][0] for key in SLOTS_EN}
VALUES_ZH = {field: {key: VALUES[field][key][0] for key in values} for field, values in VALUES_EN.items()}
LANGUAGES = {
    "zh": (NAMES_ZH, SLOTS_ZH, VALUES_ZH, {label: label for label in LABELS_EN}),
    "en": (INTENTS_EN, SLOTS_EN, VALUES_EN, LABELS_EN),
}
SPLITS = ("train", "dev", "test", "controls", "review", "outside_scope")
PRECISION_SPLITS = SPLITS[:3]
EXPECTED_LABELS = {
    **dict.fromkeys(PRECISION_SPLITS, LABELS),
    "controls": ("不涉及",), "review": ("待复核",), "outside_scope": ("超出范围",),
}


def key_for(code, slots):
    return semantic_key({"intent": NAMES_ZH[code], "slots": slots})


def case_id(code, slots):
    value = json.dumps([code, slots], sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "lg-" + sha256(value.encode("utf-8")).hexdigest()[:20]


def canonical(code, slots, label, split):
    if label not in EXPECTED_LABELS[split]:
        raise ValueError(f"Unexpected label for {split}: {label}")
    key = key_for(code, slots)
    item = {"intent": NAMES_ZH[code], "slots": slots}
    if normalize(item) != item or json.loads(key)[1] != slots or rule_label(item) != label:
        raise ValueError(f"Invalid or inconsistent standard scenario: {code}, {slots}, {label}")
    return {
        "scenario_id": case_id(code, slots), "code": code, "slots": slots,
        "label": label, "split": split,
    }


def load_catalog():
    baseline = ROOT / "normalized-coverage" / "data"
    records = {}
    for split in SPLITS[:4]:
        for row in read(baseline / f"{split}.jsonl"):
            code = INTENT_CODES_BY_NAME[row["intent"]]
            key = key_for(code, row["slots"])
            if key != row["scenario"] or key in records or row.get("variant") != "canonical":
                raise ValueError(f"Invalid or duplicate baseline case: {key}")
            records[key] = canonical(code, row["slots"], row["label"], split)

    external = {}
    for row in read(ROOT / "external-test" / "external_test.jsonl"):
        if row["suite"] in ("new", "control"):
            key = semantic_key(normalize(row))
            if key in external or key in records and records[key]["split"] != "controls":
                raise ValueError(f"External holdout collision: {key}")
            external[key] = row

    audit = []
    seen = set()
    for family, code, slots, label, split in candidates():
        candidate = canonical(code, slots, label, split)
        key = key_for(code, slots)
        if key in seen:
            raise ValueError(f"Duplicate proposed case: {key}")
        seen.add(key)
        if key in external:
            status = "external_holdout"
            existing = external[key]
            reported_split = "external"
            scenario_id = existing["id"]
        elif key in records:
            status = "baseline"
            existing = records[key]
            reported_split = existing["split"]
            scenario_id = existing["scenario_id"]
        else:
            status = "added"
            existing = records[key] = candidate
            reported_split = split
            scenario_id = candidate["scenario_id"]
        if existing["label"] != label:
            raise ValueError(f"Candidate contradicts the original label: {key}")
        audit.append({
            "family": family, "intent_id": code, "intent_zh": NAMES_ZH[code], "slots": slots,
            "label": label, "status": status, "split": reported_split, "scenario_id": scenario_id,
        })
    if len({row["scenario_id"] for row in records.values()}) != len(records):
        raise ValueError("Scenario ID collision")
    return records, audit, external


def render(record, lang):
    intents, keys, values, labels = LANGUAGES[lang]
    return {
        "scenario_id": record["scenario_id"],
        "lang": lang,
        "split": record["split"],
        "intent": intents[record["code"]],
        "slots": {keys[field]: values[field][value] for field, value in record["slots"].items()},
        "label": labels[record["label"]],
    }


def invert(vocabulary):
    reversed_map = {name: key for key, name in vocabulary.items()}
    if len(reversed_map) != len(vocabulary):
        raise ValueError(f"Ambiguous localized names: {vocabulary}")
    return reversed_map


DECODERS = {
    lang: (invert(intents), invert(keys), {key: invert(options) for key, options in values.items()}, invert(labels))
    for lang, (intents, keys, values, labels) in LANGUAGES.items()
}


def decode(row):
    intents, keys, values, labels = DECODERS[row["lang"]]
    slots = {keys[field]: value for field, value in row["slots"].items()}
    code = intents[row["intent"]]
    record = canonical(code, {field: values[field][value] for field, value in slots.items()},
                       labels[row["label"]], row["split"])
    if row["scenario_id"] != record["scenario_id"] or row != render(record, row["lang"]):
        raise ValueError(f"Invalid bilingual row: {row}")
    return record


def json_line(row):
    return json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"


def action_rows(records):
    actions = []
    by_code = defaultdict(Counter)
    for row in records.values():
        by_code[row["code"]][row["split"]] += 1
    for domain, action, codes, _note in ACTIONS:
        counts = sum((by_code[code] for code in codes), Counter())
        actions.append({
            "domain": domain, "action": action, "intent_ids": ", ".join(codes),
            **{split: counts[split] for split in SPLITS},
        })
    return actions


def generate(out):
    records, audit, external = load_catalog()
    ordered = sorted(records.values(), key=lambda row: (SPLITS.index(row["split"]), row["code"], row["scenario_id"]))
    files = {"zh.jsonl": [], "en.jsonl": [], "merged.jsonl": []}
    for record in ordered:
        for lang in LANGUAGES:
            row = render(record, lang)
            if decode(row) != record:
                raise ValueError(f"Translation changes the scenario: {row}")
            line = json_line(row)
            files[f"{lang}.jsonl"].append(line)
            files["merged.jsonl"].append(line)

    out.mkdir(parents=True, exist_ok=True)
    for name, lines in files.items():
        (out / name).write_text("".join(lines), encoding="utf-8", newline="\n")
    with (out / "coverage.tsv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(audit[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows({**row, "slots": json_line(row["slots"]).rstrip("\n")} for row in audit)
    actions = action_rows(records)
    with (out / "live_actions.tsv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(actions[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(actions)
    standard = [row for row in ordered if row["split"] in PRECISION_SPLITS]
    added = [entry for entry in audit if entry["status"] == "added"]
    summary = {
        "baseline_precision_scenarios": len(standard) - sum(row["split"] in PRECISION_SPLITS for row in added),
        "precision_scenarios": len(standard),
        "precision_intents": len({row["code"] for row in standard}),
        "all_scenarios": len(ordered),
        "by_split": {
            split: dict(Counter(row["label"] for row in ordered if row["split"] == split))
            for split in SPLITS
        },
        "additions_by_split": {split: sum(row["split"] == split for row in added) for split in SPLITS},
        "additions_by_family": dict(sorted(Counter(row["family"] for row in added).items())),
        "audited_candidates": dict(Counter(entry["status"] for entry in audit)),
        "live_action_domains": len({action["domain"] for action in actions}),
        "live_actions_with_any_standard_precision_case": sum(
            any(action[split] for split in PRECISION_SPLITS) for action in actions
        ),
        "live_actions_total": len(actions),
        "rows": {name: len(lines) for name, lines in files.items()},
        "reserved_external_new": sum(row["suite"] == "new" for row in external.values()),
        "reserved_external_controls": sum(row["suite"] == "control" for row in external.values()),
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    verify(out)
    return summary


def verify(data):
    rows = {lang: read(data / f"{lang}.jsonl") for lang in LANGUAGES}
    merged = read(data / "merged.jsonl")
    expected_order = [row for pair in zip(rows["zh"], rows["en"], strict=True) for row in pair]
    if merged != expected_order:
        raise ValueError("Merged file must contain both localized rows for each scenario")
    expected = {row["scenario_id"]: row for row in load_catalog()[0].values()}
    ids = set()
    for pair in zip(rows["zh"], rows["en"], strict=True):
        zh, en = pair
        canonical_pair = expected.get(zh["scenario_id"])
        if zh["lang"] != "zh" or en["lang"] != "en" or decode(zh) != canonical_pair or decode(en) != canonical_pair:
            raise ValueError(f"Bilingual pair mismatch: {pair}")
        if zh["scenario_id"] in ids:
            raise ValueError(f"Duplicate scenario: {zh['scenario_id']}")
        ids.add(zh["scenario_id"])
    if ids != expected.keys():
        raise ValueError("Dataset is missing or adds scenarios compared to the catalog")
    return {"pairs": len(ids), "merged_rows": len(merged)}


def prepare_training(data, kind, out):
    verify(data)
    exported = defaultdict(list)
    for row in read(data / f"{kind}.jsonl"):
        item = decode(row)
        split = item["split"]
        if split in (*PRECISION_SPLITS, "controls"):
            exported[split].append({
                "intent": NAMES_ZH[item["code"]], "slots": item["slots"], "label": item["label"],
                "scenario": key_for(item["code"], item["slots"]), "variant": "canonical",
            })
    out.mkdir(parents=True, exist_ok=False)
    for split, rows in exported.items():
        write(out / f"{split}.jsonl", rows)
    return {split: len(rows) for split, rows in exported.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=HERE / "data")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build")
    commands.add_parser("verify")
    training = commands.add_parser("training-view")
    training.add_argument("--language", choices=(*LANGUAGES, "merged"), default="merged")
    training.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "build":
            result = generate(args.data)
        elif args.command == "verify":
            result = verify(args.data)
        else:
            result = prepare_training(args.data, args.language, args.out)
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
