# tools.py
import json
import jsonschema
from fake_data import EVENTS

SCHEMAS = {
    "search_events": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "host_ip": {"type": "string"},
            "event_type": {"type": "string", "enum": ["dns", "conn", "http", "file"]},
            "limit": {"type": "integer", "minimum": 1, "maximum": 50},
        },
        "required": ["host_ip"],
    },
    "get_event": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "event_id": {"type": "string", "pattern": "^evt_[0-9]{6}$"},
        },
        "required": ["event_id"],
    },
}

TOOLS = [  # what the model sees
    {
        "type": "function",
        "function": {
            "name": "search_events",
            "parameters": SCHEMAS["search_events"],
            "description": "Search the case's events where host_ip is source or destination.",
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_event",
            "parameters": SCHEMAS["get_event"],
            "description": "Get one event by its event_id.",
        },
    },
]


def search_events(host_ip, event_type=None, limit=20):
    hits = [
        e
        for e in EVENTS
        if host_ip in (e.get("src_ip"), e.get("dst_ip"))
        and (event_type is None or e["type"] == event_type)
    ]
    return {
        "data": hits[:limit],
        "returned": min(len(hits), limit),
        "total": len(hits),
        "truncated": len(hits) > limit,
    }


def get_event(event_id):
    return {"data": [e for e in EVENTS if e["event_id"] == event_id]}


ALLOWED = {"search_events": search_events, "get_event": get_event}


def run_tool(name, raw_args, returned_ids):
    if name not in ALLOWED:  # fixed list: anything else is refused
        return {"error": f"unknown tool: {name}"}
    try:
        args = json.loads(raw_args or "{}")
        jsonschema.validate(args, SCHEMAS[name])  # never trust the model's arguments
    except (json.JSONDecodeError, jsonschema.ValidationError) as e:
        return {"error": f"invalid arguments: {str(e)[:200]}"}
    result = ALLOWED[name](**args)
    returned_ids.update(e["event_id"] for e in result["data"])
    return result
