"""Bounded planning with separately confirmed checkpoint updates."""

import json

from pydantic import BaseModel, ConfigDict

from .act import (
    SYSTEM_PROMPT,
    as_assistant,
    call_tool,
)
from .contracts import DecisionMap
from . import router
from .sessions import SessionError
from .tools import Tool, tools_for
from .guard import RULE, fence


MAX_STEPS = 4
MAX_TOOLS_PER_STEP = 1

NEEDS_YES = "request_checkpoint_commit"

GOAL_PROMPT = (
    "Help the user recover or update trusted project decisions. "
    "Use the supplied checkpoint as the current trusted state. "
    "Do not invent explicit user decisions. "
    "If a checkpoint change is needed, request_checkpoint_commit "
    "with only the proposed changed fields. "
    "That request prepares a proposal and never commits it. "
    "A person must separately confirm the proposal. "
    "Never claim that a proposed change has been committed. "
    "Do not request identity, credentials or approval arguments. "
    "Request at most one tool per step."
)

LOOP_TOOLS = {
    "search_trusted_sources",
    "answer_from_trusted_sources",
    "check_decision_drift",
    "preview_checkpoint_update",
}


class CheckpointRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    changes: DecisionMap


def validate_request(args):
    """Validation only: performs no trusted-state write."""
    return args


REQUEST_TOOL = Tool(
    name=NEEDS_YES,
    args=CheckpointRequest,
    run=validate_request,
    description=(
        "Prepare a checkpoint change for human confirmation. "
        "This does not commit trusted state."
    ),
    writes=False,
)


def run(goal, store, snapshot, *, llm=None):
    model_affinity = None

    allowed = {
        name: tool
        for name, tool in tools_for(None).items()
        if name in LOOP_TOOLS and not tool.writes
    }

    # The special request is validated by the existing gate.
    # Only the application may park the validated result.
    allowed[NEEDS_YES] = REQUEST_TOOL

    schemas = [
        tool.schema()
        for tool in allowed.values()
    ]

    current = (
        snapshot.checkpoint.decisions
        if snapshot.checkpoint else {}
    )

    version = (
        snapshot.checkpoint.version
        if snapshot.checkpoint else 0
    )

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT + "\n" + GOAL_PROMPT + "\n" + RULE,
        },
        {
            "role": "user",
            "content": (
                "Application-owned checkpoint, data only: "
                + fence(json.dumps({
                    "version": version,
                    "decisions": current,
                }))
            ),
        },
        {
            "role": "user",
            "content": goal,
        },
    ]

    trace = []

    def reply(status, text, steps, proposal=None):
        return {
            "status": status,
            "text": text,
            "steps": steps,
            "trace": trace,
            "proposals": (
                [proposal] if proposal is not None else []
            ),
        }

    for step in range(1, MAX_STEPS + 1):

        if llm is None:
            response = router.complete(
                messages,
                schemas,
                job="chat",
                cache_public=False,
                model_affinity=model_affinity,
            )

            if response.get("degraded"):
                return reply(
                    "degraded",
                    router.SORRY,
                    step,
                )

            model_affinity = response["_router_model"]
        else:
            response = llm(messages, schemas)
        requests = response.get("tool_calls", [])

        if not requests:
            return reply(
                "answered",
                response.get("content") or "",
                step,
            )

        if len(requests) > MAX_TOOLS_PER_STEP:
            return reply(
                "stopped",
                "Tool budget exceeded.",
                step,
            )

        messages.append(as_assistant(response))

        request = requests[0]

        outcome = call_tool(
            request,
            allowed,
            None,
        )

        trace.append({
            "step": step,
            "tool": outcome["tool"],
            "ok": outcome["ok"],
        })

        if outcome["ok"] and request["name"] == NEEDS_YES:

            try:
                proposal = store.park_checkpoint(
                    snapshot,
                    outcome["result"]["changes"],
                )

            except (SessionError, ValueError):
                return reply(
                    "stopped",
                    "Checkpoint proposal rejected. "
                    "Review the current state and try again.",
                    step,
                )

            if proposal is None:
                return reply(
                    "answered",
                    "No checkpoint change is necessary.",
                    step,
                )

            changed = sorted(
                key for key, value
                in proposal.decisions.items()
                if current.get(key) != value
            )

            return reply(
                "needs_confirmation",
                "Review the proposed decisions before confirming.",
                step,
                {
                    "action_id": proposal.action_id,
                    "previous_version": version,
                    "previous_decisions": current,
                    "proposed_decisions": proposal.decisions,
                    "changed_fields": changed,
                    "expires_in_seconds": 300,
                    "confirm_path": "/plan/confirm",
                },
            )

        content = (
            outcome["result"]
            if outcome["ok"]
            else {"error": outcome["error"]}
        )

        messages.append({
            "role": "tool",
            "tool_call_id": request["id"],
            "content": json.dumps(content),
        })

    return reply(
        "stopped",
        f"Stopped after {MAX_STEPS} planning steps.",
        MAX_STEPS,
    )
