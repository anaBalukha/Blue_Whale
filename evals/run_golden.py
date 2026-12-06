"""Lab 9 golden set gate for Blue Whale.

Live mode: real product answers and an independent judge.
Offline mode: deterministic retrieval and code checks.
Use --no-judge to collect answers before human scoring.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

from datetime import datetime, timezone
from pathlib import Path

import yaml

from evals.judge import JUDGE_MODEL, THRESHOLD
from evals.judge import judge as semantic_judge

from src.answer import answer, format_sources
from src.index import load
from src.retrieve import hybrid
from src.llm import CHAT_MODEL, OFFLINE, embed_model_name, ProviderUnavailable


GOLDEN = Path("evals/golden.yaml")

RESULTS = Path(os.environ.get(
    "BLUE_WHALE_EVAL_RESULTS",
    "evals/results",
))


def ask(index, question: str, k: int = 5) -> dict:
    """Run the actual product and capture its retrieved sources."""

    retrieved = []

    def capture_retrieve(index, query, k=5):
        hits = hybrid(index, query, k=k)
        retrieved.extend(hits)
        return hits

    result = answer(
        index,
        question,
        k=k,
        retrieve=capture_retrieve,
    )

    return {
        "status": result.status,
        "text": result.text,
        "reason": result.reason,
        "cited": [
            source["doc_id"]
            for source in result.sources
        ],
        "source_refs": result.sources,
        "sources": format_sources(retrieved),
        "retrieved_chunk_ids": [
            hit.chunk.id for hit in retrieved
        ],
    }


def score(item: dict, result) -> tuple[bool, list[str]]:
    """Deterministic checks, performed before the judge."""

    # Preserve compatibility with the original Answer object.
    if not isinstance(result, dict):
        result = {
            "status": result.status,
            "text": result.text,
            "reason": result.reason,
            "cited": [
                source["doc_id"]
                for source in result.sources
            ],
        }

    why = []

    if result["status"] != item["expect"]:
        why.append(
            f"expected {item['expect']}, "
            f"got {result['status']} "
            f"({result.get('reason') or 'no reason'})"
        )

    if item["expect"] == "answered":
        cited = set(result["cited"])

        why += [
            f"did not cite {source}"
            for source in item.get("must_cite", [])
            if source not in cited
        ]

        text = result["text"].lower()

        why += [
            f"did not mention '{phrase}'"
            for phrase in item.get("must_mention", [])
            if phrase.lower() not in text
        ]

        pattern = item.get("must_match")

        if pattern and not re.search(
            pattern, result["text"]
        ):
            why.append(
                f"did not match the pattern {pattern}"
            )

    return not why, why


def passes(
    item: dict,
    result: dict,
    judge=semantic_judge,
    *,
    details: dict | None = None,
) -> tuple[bool, list[str]]:
    """Apply code checks, then judge successful answers."""

    ok, why = score(item, result)

    evidence = {
        "code_pass": ok,
        "judge_score": None,
        "judge_reason": None,
        "judge_status": "not_run",
    }

    if not ok:
        evidence["judge_status"] = "skipped_code_failure"

    elif item["expect"] == "refused":
        evidence["judge_status"] = "skipped_refusal"

    elif judge is None:
        evidence["judge_status"] = "disabled"

    else:
        points, reason = judge(
            item["question"],
            result["sources"],
            result["text"],
        )

        evidence.update({
            "judge_score": points,
            "judge_reason": reason,
            "judge_status": "evaluated",
        })

        if points < THRESHOLD:
            ok = False
            why = [f"judge {points:.2f}: {reason}"]

    if details is not None:
        details.update(evidence)

    return ok, why


def run(
    k: int = 5,
    *,
    use_judge: bool | None = None,
    judge_fn=semantic_judge,
    case_delay: float = 0,
) -> dict:
    """Evaluate all golden questions and save actual evidence."""

    if use_judge is None:
        use_judge = not OFFLINE

    if OFFLINE and use_judge:
        raise ValueError(
            "A real judge cannot run in offline mode."
        )

    if not 0 <= case_delay <= 60:
        raise ValueError("Case delay must be between 0 and 60 seconds.")

    selected_judge = judge_fn if use_judge else None

    spec = yaml.safe_load(
        GOLDEN.read_text(encoding="utf-8")
    )

    index = load()
    rows = []

    for position, item in enumerate(spec["items"]):

        if position and not OFFLINE and case_delay:
            time.sleep(case_delay)

        try:
            result = ask(index, item["question"], k=k)
            details = {}

            ok, why = passes(
                item,
                result,
                judge=selected_judge,
                details=details,
            )

        except ProviderUnavailable as exc:
            now = datetime.now(timezone.utc)

            partial = {
                "ts": now.isoformat(),
                "mode": "offline" if OFFLINE else "live",
                "status": "interrupted",
                "chat_model": CHAT_MODEL,
                "embed_model": embed_model_name(),
                "judge_model": JUDGE_MODEL if use_judge else None,
                "completed_cases": len(rows),
                "passed_cases": sum(row["pass"] for row in rows),
                "total": len(spec["items"]),
                "interrupted_item": item["id"],
                "threshold": spec["threshold"],
                "reason": str(exc),
                "items": rows,
            }

            RESULTS.mkdir(parents=True, exist_ok=True)

            stamp = now.strftime("%Y-%m-%d-%H%M%S-%f")

            output = RESULTS / f"{stamp}-interrupted.json"

            output.write_text(
                json.dumps(partial, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )

            print(f"Interrupted evaluation evidence: {output}", flush=True)

            raise

        rows.append({
            "id": item["id"],
            "type": item["type"],
            "question": item["question"],
            "expected": item["expect"],
            "pass": ok,
            "why": why,
            "status": result["status"],
            "answer": result["text"],
            "answer_reason": result["reason"],
            "cited": result["cited"],
            "source_refs": result["source_refs"],
            "sources": result["sources"],
            "retrieved_chunk_ids": (
                result["retrieved_chunk_ids"]
            ),
            **details,
        })

        label = "PASS" if ok else "FAIL"

        print(
            f"{label}  {item['id']:<4} "
            f"{item['type']:<9} {item['question']}"
        )

        for reason in why:
            print(f"        {reason}")

    passed = sum(row["pass"] for row in rows)
    now = datetime.now(timezone.utc)

    report = {
        "ts": now.isoformat(timespec="seconds"),
        "mode": "offline" if OFFLINE else "live",
        "chat_model": (
            "offline/extractive" if OFFLINE else CHAT_MODEL
        ),
        "embed_model": embed_model_name(),
        "judge_model": JUDGE_MODEL if use_judge else None,
        "judge_threshold": THRESHOLD,
        "judge_enabled": use_judge,
        "k": k,
        "passed": passed,
        "total": len(rows),
        "pass_rate": passed / len(rows),
        "threshold": spec["threshold"],
        "items": rows,
    }

    RESULTS.mkdir(parents=True, exist_ok=True)

    stamp = now.strftime("%Y-%m-%d-%H%M%S-%f")

    output = RESULTS / (
        f"{stamp}-{report['mode']}-k{k}.json"
    )

    output.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print(f"\nEvidence: {output}")

    print(
        f"{passed}/{len(rows)} passed "
        f"· pass rate {report['pass_rate']:.2f} "
        f"· threshold {spec['threshold']}"
    )

    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument("--k", type=int, default=5)

    parser.add_argument(
        "--no-judge",
        action="store_true",
        help="Run deterministic checks without the judge.",
    )

    parser.add_argument(
        "--case-delay",
        type=float,
        default=0,
        help="Seconds between live golden cases.",
    )

    args = parser.parse_args()

    report = run(
        k=args.k,
        use_judge=False if args.no_judge else None,
        case_delay=args.case_delay,
    )

    sys.exit(
        0 if report["pass_rate"] >= report["threshold"]
        else 1
    )
