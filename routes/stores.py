from flask_restx import Namespace, Resource, fields

import storage

ns = Namespace("stores", path="/api/stores", description="Store management (multi-tenant)")

_create_model = ns.model(
    "CreateStore",
    {"name": fields.String(required=True, description="Store display name", example="My Furniture Shop")},
)

_store_model = ns.model(
    "Store",
    {
        "id": fields.String(description="Store UUID"),
        "name": fields.String(description="Store name"),
        "created_at": fields.String(description="ISO timestamp"),
    },
)


@ns.route("/")
class StoreList(Resource):
    @ns.doc("list_stores", description="List all registered stores")
    @ns.marshal_list_with(_store_model)
    def get(self):
        return list(storage.load_stores().values()), 200

    @ns.doc("create_store", description="Register a new store. Returns the store_id used in all subsequent calls.")
    @ns.expect(_create_model, validate=True)
    @ns.marshal_with(_store_model, code=201)
    def post(self):
        data = ns.payload
        if not data.get("name", "").strip():
            ns.abort(400, "Store name must not be empty")
        return storage.create_store(data["name"].strip()), 201


@ns.route("/<string:store_id>")
@ns.param("store_id", "Store UUID")
class StoreDetail(Resource):
    @ns.doc("get_store", description="Get store details by ID")
    @ns.marshal_with(_store_model)
    def get(self, store_id):
        store = storage.get_store(store_id)
        if not store:
            ns.abort(404, f"Store '{store_id}' not found")
        return store, 200
