"""Lab 8 before/after measurement with a synthetic outage drill."""

import argparse
import json
import time

from pathlib import Path
from statistics import median

from src import llm, router
from src.public_help import PUBLIC_TOPICS, public_help


QUESTIONS = [
    "overview",
    "drift",
    "recovery",
    "explicit_change",
    "state",
    "priority",
    "interface",
    "overview",
    "drift",
    "recovery",
]

DRILL = {4, 5, 6}


def run(mode, output, *, call=None, pause=5):
    if mode not in ("before", "after"):
        raise ValueError("Unknown measurement mode.")

    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)

    real_call = router.one_call if call is None else call
    first, second = router.validate_chain("chat")

    previous_log = router.LOG
    router.LOG = output / "router.jsonl"
    router.CACHE.clear()

    rows = []
    attempts = []

    try:
        for n, topic in enumerate(QUESTIONS, start=1):

            if n > 1 and pause:
                time.sleep(pause)

            def measured_call(messages, tools, timeout, model):
                record = {
                    "request": n,
                    "model": model,
                    "simulated": n in DRILL and model == first,
                    "status": "started",
                    "cost_usd": None,
                }

                attempts.append(record)

                if record["simulated"]:
                    record["status"] = "simulated_timeout"
                    record["cost_usd"] = 0.0
                    raise TimeoutError("Synthetic primary outage.")

                try:
                    response = real_call(
                        messages,
                        tools,
                        timeout=timeout,
                        model=model,
                    )
                except Exception:
                    record["status"] = "provider_error"
                    raise

                record["status"] = "returned"
                record["cost_usd"] = (
                    response.get("usage") or {}
                ).get("cost_usd")

                return response

            started = time.perf_counter()

            try:
                if mode == "before":
                    answer = measured_call(
                        [{
                            "role": "user",
                            "content": PUBLIC_TOPICS[topic],
                        }],
                        [],
                        timeout=router.TIMEOUT_S,
                        model=first,
                    )
                else:
                    answer = public_help(
                        topic,
                        call=measured_call,
                    )

                status = (
                    "degraded" if answer.get("degraded")
                    else "answered"
                )

            except Exception as error:
                if not router.temporary(error):
                    raise

                status = "error"

            elapsed = int(
                (time.perf_counter() - started) * 1000
            )

            rows.append({
                "request": n,
                "topic": topic,
                "status": status,
                "latency_ms": elapsed,
            })

            print(n, topic, status, elapsed, flush=True)

        actual = [
            a for a in attempts
            if not a["simulated"]
        ]

        known_costs = [
            a["cost_usd"] for a in actual
            if a["cost_usd"] is not None
        ]

        report = {
            "mode": mode,
            "requests": len(rows),
            "errors_the_user_saw": sum(
                r["status"] == "error" for r in rows
            ),
            "answered": sum(
                r["status"] == "answered" for r in rows
            ),
            "sorry_sentences": sum(
                r["status"] == "degraded" for r in rows
            ),
            "provider_attempts": len(actual),
            "successful_provider_calls": sum(
                a["status"] == "returned" for a in actual
            ),
            "simulated_primary_failures": sum(
                a["simulated"] for a in attempts
            ),
            "median_ms": median(
                r["latency_ms"] for r in rows
            ),
            "known_cost_usd": round(sum(known_costs), 6),
            "total_cost_usd": (
                round(sum(known_costs), 6)
                if len(known_costs) == len(actual)
                else None
            ),
            "unknown_cost_attempts": (
                len(actual) - len(known_costs)
            ),
            "router": (
                router.summary()
                if mode == "after" else None
            ),
            "items": rows,
            "attempts": attempts,
        }

        (output / "report.json").write_text(
            json.dumps(report, indent=2) + "\n",
            encoding="utf-8",
        )

        return report

    finally:
        router.LOG = previous_log
        router.CACHE.clear()


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "mode", choices=["before", "after"]
    )

    parser.add_argument(
        "--output", required=True
    )

    args = parser.parse_args()

    if llm.OFFLINE:
        parser.error("Live measurement requires offline mode disabled.")

    report = run(args.mode, args.output)

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
