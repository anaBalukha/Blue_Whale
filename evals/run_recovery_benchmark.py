"""Live pilot on templated natural-language versions of existing labeled cases."""
import argparse
import hashlib
import json
import os
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from src.recovery import recover, follow_up, live_model


def candidate_text(item):
    # No expected classification, trusted state, or expected conflict labels in the candidate.
    if not item["candidate"]:
        return "Let's continue with the next project task."
    templates = ["For {field}, use {value}.", "The selected {field} is {value}.", "I recommend {value} for {field}."]
    return " ".join(templates[(int(item["id"][1:]) + i) % len(templates)].format(field=k, value=v)
                    for i, (k, v) in enumerate(item["candidate"].items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if os.environ.get("BLUE_WHALE_OFFLINE") != "0" or not os.environ.get("OPENROUTER_API_KEY"):
        parser.error("explicit live mode and configured API key required")
    if os.environ.get("BLUE_WHALE_MODEL") != "openai/gpt-4o-mini":
        parser.error("use the approved pilot model openai/gpt-4o-mini")
    items = json.loads(Path("evals/drift_cases.json").read_text(encoding="utf-8"))["items"]
    if len(items) != 50 or len({item["id"] for item in items}) != 50:
        parser.error("expected the existing 50-case dataset")
    args.output.mkdir(parents=True, exist_ok=False)
    # src.recovery imports the provider lazily. Set the usage path before importing it.
    os.environ["BLUE_WHALE_USAGE_LOG"] = str((args.output / "usage.jsonl").resolve())
    rows = []
    attempts = 0
    consecutive_provider_errors = 0
    aborted = None
    def bounded(operation, payload):
        nonlocal attempts, consecutive_provider_errors
        if attempts >= 150 or consecutive_provider_errors >= 3:
            raise RuntimeError("pilot request limit reached")
        attempts += 1
        try:
            response = live_model(operation, payload)
        except Exception:
            consecutive_provider_errors += 1
            raise
        consecutive_provider_errors = 0
        return response

    with (args.output / "cases.jsonl").open("x", encoding="utf-8") as log:
        for item in items:
            text = candidate_text(item)
            result = recover(item["state"], text, item["user_changes"], model=bounded)
            expected = item["expected_status"]
            actual_fields = sorted(c["field"] for c in result["conflicts"])
            fields_correct = actual_fields == sorted(item["expected_conflict_fields"])
            detection_correct = result["detection"] == expected
            # Score every labeled drift case, including missed detections and failed recoveries.
            recovered = (expected == "drift" and detection_correct and fields_correct
                         and result["status"] == "recovered"
                         and result["corrected_decisions"] == {**item["state"], **item["user_changes"]})
            next_result = follow_up(result, model=bounded) if recovered else None
            row = {"id": item["id"], "category": item["category"], "candidate_text": text,
                   "state": item["state"], "authorized_user_changes": item["user_changes"],
                   "expected_status": expected, "expected_conflict_fields": item["expected_conflict_fields"],
                   "detection_correct": detection_correct, "conflict_fields_correct": fields_correct,
                   "recovered": recovered, "follow_up": next_result, "result": result}
            rows.append(row)
            log.write(json.dumps(row, ensure_ascii=False) + "\n")
            log.flush()
            print(item["id"], "expected", expected, "detected", result["detection"],
                  "status", result["status"], "follow_up", None if next_result is None else next_result["consistent"], flush=True)
            if consecutive_provider_errors >= 3 or attempts >= 150:
                aborted = "provider failures or request budget"
                break
    total = len(rows)
    drift_total = sum(x["expected_status"] == "drift" for x in rows)
    detected = sum(x["detection_correct"] for x in rows)
    exact = sum(x["detection_correct"] and x["conflict_fields_correct"] for x in rows)
    recovered = sum(x["recovered"] for x in rows)
    consistent = sum(bool(x["follow_up"] and x["follow_up"]["consistent"]) for x in rows)
    usage = args.output / "usage.jsonl"
    logs = [json.loads(line) for line in usage.read_text(encoding="utf-8").splitlines() if line.strip()] if usage.exists() else []
    known = [x["cost_usd"] for x in logs if x.get("cost_usd") is not None]
    complete = total == 50 and aborted is None
    metrics = {"detection": detected / total if total else None,
               "recovery": recovered / drift_total if drift_total else None,
               "consistency": consistent / recovered if recovered else None}
    report = {"timestamp": datetime.now(timezone.utc).isoformat(),
              "base_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
              "scope": "Templated natural-language decision extraction; structured regeneration and structured follow-up. Not unrestricted natural-language chat or a production reliability measurement.",
              "implementation_sha256": hashlib.sha256(Path("src/recovery.py").read_bytes()).hexdigest(),
              "dataset_sha256": hashlib.sha256(Path("evals/drift_cases.json").read_bytes()).hexdigest(),
              "model": os.environ["BLUE_WHALE_MODEL"], "complete": complete, "aborted": aborted,
              "total": total, "detection_correct": detected, "exact_detection_and_conflicts": exact,
              "labeled_drift_cases": drift_total, "recovered": recovered, "consistent_follow_up": consistent,
              "metrics": metrics, "targets": {"detection": .85, "recovery": .80, "consistency": .90},
              "provider_attempts": attempts, "logged_requests": len(logs), "known_cost_usd": sum(known),
              "unknown_logged_costs": len(logs)-len(known), "models": dict(Counter(x.get("model") for x in logs))}
    report["pilot_targets_met"] = complete and all(metrics[k] is not None and metrics[k] >= v for k,v in report["targets"].items())
    (args.output / "summary.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    print("Evidence:", args.output)
    return 0 if report["pilot_targets_met"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
