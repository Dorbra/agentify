"""Action-group Lambda. Read-only on purpose.

The response object follows the shape documented for Bedrock Agents
action group functions. Confirm it against the current page before any
apply:

https://docs.aws.amazon.com/bedrock/latest/userguide/agents-lambda.html

This handler does not call GitHub. It shows the contract. A real
function would GET the public Actions API and still refuse writes.
"""

from __future__ import annotations

import json


def handler(event, _context):
    params = {
        item.get("name"): item.get("value")
        for item in event.get("parameters") or []
        if isinstance(item, dict)
    }
    repo = params.get("repo") or "unknown"
    body = {
        "repo": repo,
        "conclusion": "not-looked-up",
        "note": "Example handler. Wire the read-only GitHub call here.",
    }
    return {
        "messageVersion": "1.0",
        "response": {
            "actionGroup": event.get("actionGroup"),
            "apiPath": event.get("apiPath"),
            "httpMethod": event.get("httpMethod"),
            "httpStatusCode": 200,
            "responseBody": {
                "application/json": {"body": json.dumps(body)},
            },
        },
    }
