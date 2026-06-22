import uuid

from flask_restx import Namespace, Resource, fields

import storage
from services import groq_service

ns = Namespace("chat", path="/api/stores", description="AI customer service chat")

_chat_model = ns.model(
    "ChatRequest",
    {
        "session_id": fields.String(
            description="Session ID for conversation history. Auto-generated if omitted.",
            example="sess-abc123",
        ),
        "question": fields.String(
            required=True,
            description="Customer's message or question",
            example="I want to cancel order ORD-001",
        ),
    },
)

_chat_resp = ns.model(
    "ChatResponse",
    {
        "session_id": fields.String(description="Session ID (use this in subsequent requests)"),
        "response": fields.String(description="AI assistant response"),
    },
)

_history_entry = ns.model(
    "HistoryEntry",
    {
        "role": fields.String(description="'user' or 'assistant'"),
        "content": fields.String,
    },
)

_history_resp = ns.model(
    "HistoryResponse",
    {
        "session_id": fields.String,
        "history": fields.List(fields.Nested(_history_entry)),
    },
)


@ns.route("/<string:store_id>/chat")
@ns.param("store_id", "Store UUID")
class Chat(Resource):
    @ns.doc(
        "chat",
        description=(
            "Send a message to the AI customer service agent. "
            "The agent can: look up orders, cancel orders (auto-refund <$30 / ticket >=$30), "
            "answer policy questions via ChromaDB retrieval, and search inventory. "
            "Pass the returned session_id in subsequent requests to maintain conversation history."
        ),
    )
    @ns.expect(_chat_model, validate=True)
    @ns.marshal_with(_chat_resp)
    def post(self, store_id):
        if not storage.get_store(store_id):
            ns.abort(404, f"Store '{store_id}' not found")

        data = ns.payload
        question = data.get("question", "").strip()
        if not question:
            ns.abort(400, "question must not be empty")

        session_id = data.get("session_id") or str(uuid.uuid4())

        try:
            result = groq_service.chat(store_id, session_id, question)
        except RuntimeError as e:
            ns.abort(503, str(e))

        return result, 200


@ns.route("/<string:store_id>/chat/<string:session_id>/history")
@ns.param("store_id", "Store UUID")
@ns.param("session_id", "Session UUID")
class ChatHistory(Resource):
    @ns.doc("get_chat_history", description="Retrieve conversation history for a session")
    @ns.marshal_with(_history_resp)
    def get(self, store_id, session_id):
        if not storage.get_store(store_id):
            ns.abort(404, f"Store '{store_id}' not found")
        session = storage.get_session(store_id, session_id)
        return {
            "session_id": session_id,
            "history": session.get("history", []),
        }, 200

    @ns.doc("clear_chat_history", description="Clear conversation history for a session")
    def delete(self, store_id, session_id):
        if not storage.get_store(store_id):
            ns.abort(404, f"Store '{store_id}' not found")
        storage.save_session(store_id, session_id, {"session_id": session_id, "store_id": store_id, "history": []})
        return {"message": "Session history cleared"}, 200
