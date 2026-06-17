from flask_restx import Namespace, Resource, fields

import storage
from services import chroma_service

ns = Namespace("policies", path="/api/stores", description="Policy management (stored in ChromaDB as embeddings)")

_POLICY_TYPES = ["return", "privacy", "company", "shipping", "other"]

_upload_model = ns.model(
    "PolicyUpload",
    {
        "policy_type": fields.String(required=True, enum=_POLICY_TYPES, example="return"),
        "content": fields.String(required=True, example="All items can be returned within 30 days..."),
    },
)

_policy_model = ns.model(
    "Policy",
    {
        "policy_id": fields.String(description="Unique policy document ID"),
        "policy_type": fields.String(description="Type of policy"),
    },
)

_upload_resp = ns.model(
    "PolicyUploadResponse",
    {
        "policy_id": fields.String,
        "policy_type": fields.String,
        "message": fields.String,
    },
)

_delete_resp = ns.model(
    "PolicyDeleteResponse",
    {
        "policy_id": fields.String,
        "chunks_deleted": fields.Integer,
        "message": fields.String,
    },
)


@ns.route("/<string:store_id>/policies")
@ns.param("store_id", "Store UUID")
class PolicyList(Resource):
    @ns.doc("list_policies", description="List all policies uploaded for this store")
    @ns.marshal_list_with(_policy_model)
    def get(self, store_id):
        if not storage.get_store(store_id):
            ns.abort(404, f"Store '{store_id}' not found")
        return chroma_service.list_policies(store_id), 200

    @ns.doc("upload_policy", description="Upload a policy document, chunked and embedded into ChromaDB.")
    @ns.expect(_upload_model, validate=True)
    @ns.marshal_with(_upload_resp, code=201)
    def post(self, store_id):
        if not storage.get_store(store_id):
            ns.abort(404, f"Store '{store_id}' not found")
        data = ns.payload
        policy_type = data.get("policy_type", "").strip()
        content = data.get("content", "").strip()
        if not policy_type:
            ns.abort(400, "policy_type is required")
        if not content:
            ns.abort(400, "content must not be empty")
        policy_id = chroma_service.add_policy(store_id, policy_type, content)
        return {
            "policy_id": policy_id,
            "policy_type": policy_type,
            "message": f"Policy '{policy_type}' embedded and stored successfully.",
        }, 201


@ns.route("/<string:store_id>/policies/<string:policy_id>")
@ns.param("store_id", "Store UUID")
@ns.param("policy_id", "Policy document UUID")
class PolicyDetail(Resource):
    @ns.doc("delete_policy", description="Delete a policy document and all its embedding chunks")
    @ns.marshal_with(_delete_resp)
    def delete(self, store_id, policy_id):
        if not storage.get_store(store_id):
            ns.abort(404, f"Store '{store_id}' not found")
        n = chroma_service.delete_policy(store_id, policy_id)
        if n == 0:
            ns.abort(404, f"Policy '{policy_id}' not found")
        return {
            "policy_id": policy_id,
            "chunks_deleted": n,
            "message": f"Policy deleted ({n} embedding chunks removed).",
        }, 200
