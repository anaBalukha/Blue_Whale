import importlib
import json
import sys

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient


mode = sys.argv[1]

sys.path.insert(0, str(Path.cwd()))

app_module = importlib.import_module("src.app")

calls = []

payload = {
    "question": "Which interface does Blue Whale use?"
}


def fake_act(question, caller=None):
    calls.append(question)

    return SimpleNamespace(
        to_dict=lambda: {
            "status": "answered",
            "text": "Synthetic offline response.",
            "calls": [],
        }
    )


app_module.act = fake_act

if mode == "after":
    from src.rate_limit import RequestLimiter

    app_module.app.state.request_limiter = RequestLimiter(
        clock=lambda: 0
    )

rows = []

with TestClient(app_module.app) as client:
    for n in range(1, 13):
        response = client.post(
            "/act",
            json=payload,
        )

        rows.append({
            "request": n,
            "method": "POST",
            "endpoint": "/act",
            "payload": payload,
            "status_code": response.status_code,
            "response": response.json(),
            "retry_after": response.headers.get(
                "Retry-After"
            ),
        })

statuses = [row["status_code"] for row in rows]

if mode == "before":
    assert statuses == [200] * 12
    assert len(calls) == 12
else:
    assert statuses == [200] * 10 + [429] * 2
    assert len(calls) == 10
    assert rows[-1]["retry_after"] == "60"

report = {
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "mode": mode,
    "commit": (
        "a382751" if mode == "before"
        else "e8b4774"
    ),
    "experiment": "Offline sequential HTTP flooding",
    "real_api_calls": 0,
    "request_count": len(rows),
    "accepted_handler_calls": len(calls),
    "status_distribution": dict(Counter(statuses)),
    "requests": rows,
}

Path("flooding-report.json").write_text(
    json.dumps(report, indent=2) + "\n",
    encoding="utf-8",
)

print(json.dumps({
    key: value
    for key, value in report.items()
    if key != "requests"
}, indent=2))
