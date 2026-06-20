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


# ── Tool definitions ──────────────────────────────────────────────────────────

_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_order_details",
            "description": "Retrieve order details by order ID. Use this when the customer asks about an order, its status, items, or delivery.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The order ID, e.g. ORD-001",
                    }
                },
                "required": ["order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cancel_order",
            "description": (
                "Cancel a customer order. Automatically refunds if order total < $"
                + str(config.REFUND_THRESHOLD)
                + ", otherwise creates a manager review ticket."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The order ID to cancel",
                    },
                    "reason": {
                        "type": "string",
                        "description": "Customer's reason for cancellation",
                    },
                },
                "required": ["order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_policies",
            "description": "Search store policies (return policy, privacy policy, shipping policy, company info) for relevant information. Use when customer asks about policies, returns, refunds, or privacy.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Natural language search query",
                    },
                    "policy_type": {
                        "type": "string",
                        "enum": ["return", "privacy", "company", "shipping", "all"],
                        "description": "Type of policy. Use 'all' when unsure.",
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
            "description": "Search the store's product inventory. Use when customer asks about products, availability, or pricing.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Product search query",
                    }
                },
                "required": ["query"],
            },
        },
    },
]


# ── Tool executor ─────────────────────────────────────────────────────────────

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
            store_id,
            args["query"],
            policy_type=args.get("policy_type", "all"),
        )
        if not docs:
            return json.dumps({"message": "No policy information found. The store may not have uploaded policies yet."})
        return json.dumps({"results": docs})

    if name == "search_inventory":
        inventory = storage.get_inventory(store_id)
        q = args["query"].lower()
        hits = [item for item in inventory if q in json.dumps(item).lower()]
        if not hits:
            return json.dumps({"message": "No matching products found."})
        return json.dumps({"results": hits[:10]})

    return json.dumps({"error": f"Unknown tool: {name}"})


# ── Main chat function ────────────────────────────────────────────────────────

def chat(store_id: str, session_id: str, user_message: str) -> dict:
    store = storage.get_store(store_id)
    store_name = store["name"] if store else "the store"

    session = storage.get_session(store_id, session_id)
    history: list[dict] = session.get("history", [])

    system_prompt = f"""You are a helpful and professional customer service assistant for {store_name}.

You assist customers with:
- Order status, details, and tracking
- Order cancellations (auto-refund if total < ${config.REFUND_THRESHOLD}, manager ticket if >=${config.REFUND_THRESHOLD})
- Return and refund policies
- Privacy policy and data questions
- Product availability and inventory
- General store information

Guidelines:
- Always use tools to fetch real data — never guess order details or policy content.
- For cancellations, first confirm the order exists, then proceed.
- Be concise, empathetic, and professional.
- If you cannot help, say so clearly and suggest the customer contact support."""

    messages: list[dict] = [{"role": "system", "content": system_prompt}]
    messages.extend(history[-12:])
    messages.append({"role": "user", "content": user_message})

    for _ in range(6):
        resp = _groq().chat.completions.create(
            model=config.GROQ_MODEL,
            messages=messages,
            tools=_TOOLS,
            tool_choice="auto",
            max_tokens=1024,
            temperature=0.3,
        )

        msg = resp.choices[0].message

        if not msg.tool_calls:
            answer = msg.content or "I'm sorry, I couldn't process that request."
            history.append({"role": "user", "content": user_message})
            history.append({"role": "assistant", "content": answer})
            session["history"] = history
            storage.save_session(store_id, session_id, session)
            return {"response": answer, "session_id": session_id}

        tool_call_dicts = [
            {
                "id": tc.id,
                "type": "function",
                "function": {"name": tc.function.name, "arguments": tc.function.arguments},
            }
            for tc in msg.tool_calls
        ]
        messages.append({"role": "assistant", "content": msg.content or "", "tool_calls": tool_call_dicts})

        for tc in msg.tool_calls:
            try:
                args = json.loads(tc.function.arguments)
            except json.JSONDecodeError:
                args = {}
            result = _run_tool(tc.function.name, args, store_id)
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})

    fallback = "I'm having trouble processing your request. Please try again or contact our support team."
    history.append({"role": "user", "content": user_message})
    history.append({"role": "assistant", "content": fallback})
    session["history"] = history
    storage.save_session(store_id, session_id, session)
    return {"response": fallback, "session_id": session_id}
