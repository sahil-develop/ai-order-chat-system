import json

from groq import Groq

import config
import storage
from services import chroma_service, mock_orders

_client: Groq | None = None


def _groq() -> Groq:
    global _client
    if _client is None:
        if not config.GROQ_API_KEY:
            raise RuntimeError("GROQ_API_KEY is not set. Check your .env file.")
        _client = Groq(api_key=config.GROQ_API_KEY)
    return _client


_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_order_details",
            "description": "Retrieve order details by order ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string", "description": "The order ID, e.g. ORD-001"}
                },
                "required": ["order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cancel_order",
            "description": "Cancel a customer order. Auto-refund if total < threshold, else manager ticket.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": ["order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_policies",
            "description": "Search store policies for relevant information.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "policy_type": {
                        "type": "string",
                        "enum": ["return", "privacy", "company", "shipping", "all"],
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_inventory",
            "description": "Search the store product inventory.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        },
    },
]


def _run_tool(name: str, args: dict, store_id: str) -> str:
    if name == "get_order_details":
        order = mock_orders.get_order(store_id, args["order_id"])
        if order:
            return json.dumps(order)
        return json.dumps({"error": f"No order found with ID '{args['order_id']}'"})
    if name == "cancel_order":
        result, error = mock_orders.cancel_order(store_id, args["order_id"])
        if error:
            return json.dumps({"error": error})
        return json.dumps(result)
    if name == "search_policies":
        docs = chroma_service.search_policies(
            store_id, args["query"], policy_type=args.get("policy_type", "all")
        )
        if not docs:
            return json.dumps({"message": "No policy information found."})
        return json.dumps({"results": docs})
    if name == "search_inventory":
        inventory = storage.get_inventory(store_id)
        q = args["query"].lower()
        hits = [item for item in inventory if q in json.dumps(item).lower()]
        if not hits:
            return json.dumps({"message": "No matching products found."})
        return json.dumps({"results": hits[:10]})
    return json.dumps({"error": f"Unknown tool: {name}"})
