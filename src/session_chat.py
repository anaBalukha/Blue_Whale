"""Connect completed streaming exchanges to session memory."""

from .chat import chat_turn
from .sessions import MAX_ANSWER_LENGTH


def session_chat(store, snapshot, question, *, llm=None):
    pieces = []
    length = 0
    eligible = True

    for kind, payload in chat_turn(
        question,
        caller=None,
        llm=llm,
        snapshot=snapshot,
    ):
        if kind == "token" and eligible:
            piece = payload["text"]
            length += len(piece)

            if length > MAX_ANSWER_LENGTH:
                eligible = False
                pieces.clear()
            else:
                pieces.append(piece)

        if kind == "done":
            saved = False

            if payload["status"] == "answered" and eligible:
                saved = store.append_turn(
                    snapshot,
                    question,
                    "".join(pieces),
                )

            payload = {
                **payload,
                "memory_saved": saved,
                "memory_delete_path": "/me/memory",
            }

        yield kind, payload
