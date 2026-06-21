import uuid

from flask_restx import Namespace, Resource, fields

import storage
from services import groq_service

ns = Namespace("chat", path="/api/stores", description="AI customer service chat")

_chat_model = ns.model(
    "ChatRequest",
    {
        "session_id": fields.String(description="Session ID. Auto-generated if omitted.", example="sess-abc123"),
        "question": fields.String(required=True, description="Customer message", example="I want to cancel order ORD-001"),
    },
)

_chat_resp = ns.model(
    "ChatResponse",
    {
        "session_id": fields.String(description="Session ID (use in subsequent requests)"),
        "response": fields.String(description="AI assistant response"),
    },
)


@ns.route("/<string:store_id>/chat")
@ns.param("store_id", "Store UUID")
class Chat(Resource):
    @ns.doc("chat", description="Send a message to the AI customer service agent.")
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
