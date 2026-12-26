"""Minimal stateless A2A v1.0 HTTP+JSON helper (POST /message:send, GET /tasks/{id})."""

from __future__ import annotations

import json
import uuid
from typing import Any, Optional

from fastapi.responses import JSONResponse


def extract_a2a_input(body: dict[str, Any]) -> tuple[Optional[str], dict[str, Any], str, Optional[str]]:
    """Return (skill, data_dict, text, context_id) from an A2A v1.0/v0.3 SendMessage request."""
    if not isinstance(body, dict):
        raise ValueError("Request body must be a JSON object.")

    msg = body.get("message")
    if not isinstance(msg, dict):
        raise ValueError("Missing required 'message' object in SendMessageRequest.")

    context_id = msg.get("contextId") or body.get("contextId")
    if context_id is not None:
        context_id = str(context_id)

    metadata = body.get("metadata") if isinstance(body.get("metadata"), dict) else {}
    msg_meta = msg.get("metadata") if isinstance(msg.get("metadata"), dict) else {}

    parts = msg.get("parts")
    if not isinstance(parts, list) or not parts:
        raise ValueError("message.parts must be a non-empty array.")

    data: dict[str, Any] = {}
    texts: list[str] = []
    for part in parts:
        if not isinstance(part, dict):
            continue
        if isinstance(part.get("data"), dict):
            data.update(part["data"])
        elif isinstance(part.get("text"), str) and part["text"].strip():
            texts.append(part["text"].strip())

    raw_text = "\n".join(texts).strip()
    if not data and raw_text.startswith("{"):
        try:
            parsed = json.loads(raw_text)
            if isinstance(parsed, dict):
                data = parsed
        except ValueError:
            pass

    skill = (
        data.get("skill")
        or data.get("action")
        or msg_meta.get("skill")
        or metadata.get("skill")
        or body.get("skill")
    )
    return (str(skill).strip().lower() if skill else None), data, raw_text, context_id


def build_a2a_message_response(
    result: dict[str, Any],
    summary: str,
    context_id: Optional[str] = None,
) -> dict[str, Any]:
    """Build an A2A v1.0 SendMessage response containing a completed agent Message."""
    msg: dict[str, Any] = {
        "messageId": str(uuid.uuid4()),
        "role": "ROLE_AGENT",
        "parts": [
            {"text": summary},
            {"data": result},
        ],
    }
    if context_id:
        msg["contextId"] = context_id
    return {"message": msg}


def task_not_found_response(task_id: str) -> JSONResponse:
    """Return A2A TaskNotFound (-32001) mapped to HTTP 404 for stateless agents."""
    return JSONResponse(
        status_code=404,
        content={
            "error": {
                "code": -32001,
                "message": f"TaskNotFoundError: stateless agent does not persist tasks; task '{task_id}' was not found.",
                "data": {"taskId": task_id, "statefulTasksSupported": False},
            }
        },
    )


def a2a_error_response(status_code: int, code: int, message: str) -> JSONResponse:
    """Return a structured A2A/JSON-RPC error envelope."""
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message}},
    )
