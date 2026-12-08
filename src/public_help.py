"""Public product help with explicitly permitted response caching."""

import argparse

from src import router


PUBLIC_TOPICS = {
    "overview": (
        "Write a short public help description of Blue Whale. "
        "Use only these facts: Blue Whale helps detect conversation "
        "drift and recover established user decisions. "
        "Do not invent additional capabilities."
    ),
    "drift": (
        "Explain conversation drift in two simple sentences. "
        "An AI response contradicting an established user decision "
        "without user approval is drift. "
        "An explicit user-approved change is not drift."
    ),
    "recovery": (
        "Explain this Blue Whale recovery rule in simple language: "
        "attempt regeneration once after detecting drift; "
        "if recovery fails, warn the user and request clarification."
    ),
    "explicit_change": (
        "Explain why an explicit user-approved change "
        "is not considered conversation drift in Blue Whale."
    ),
    "state": (
        "Explain Blue Whale's compact conversation state: "
        "task, goal, requirements, decisions, completed work "
        "and next step."
    ),
    "priority": (
        "Explain why the latest explicit user instruction "
        "takes priority over older decisions and AI assumptions."
    ),
    "interface": (
        "Describe Blue Whale's terminal-first MVP decision. "
        "The web interface is deferred."
    ),
}


def public_help(topic, *, call=None):
    if topic not in PUBLIC_TOPICS:
        raise ValueError("Unknown public help topic.")

    return router.complete(
        [{
            "role": "user",
            "content": PUBLIC_TOPICS[topic],
        }],
        cache_public=True,
        call=call,
    )


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "topic",
        choices=sorted(PUBLIC_TOPICS),
    )

    parser.add_argument(
        "--repeat",
        action="store_true",
        help="Repeat the same request in this process.",
    )

    args = parser.parse_args()

    for _ in range(2 if args.repeat else 1):
        result = public_help(args.topic)
        print(result["content"])

        if result.get("degraded"):
            return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
