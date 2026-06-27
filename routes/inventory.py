from flask import request
from flask_restx import Namespace, Resource, fields

import storage

ns = Namespace("inventory", path="/api/stores", description="Product inventory management")

_product_model = ns.model(
    "Product",
    {
        "name": fields.String(description="Product name", example="Oak Chair"),
        "sku": fields.String(description="Stock-keeping unit", example="OC-01"),
        "price": fields.Float(description="Price in USD", example=85.00),
        "stock": fields.Integer(description="Units in stock", example=20),
        "description": fields.String(description="Optional product description"),
    },
)

_upload_resp = ns.model(
    "InventoryUploadResponse",
    {
        "message": fields.String,
        "count": fields.Integer(description="Number of items stored"),
    },
)


@ns.route("/<string:store_id>/inventory")
@ns.param("store_id", "Store UUID")
class Inventory(Resource):
    @ns.doc("get_inventory", description="Retrieve the store's full product inventory")
    def get(self, store_id):
        if not storage.get_store(store_id):
            ns.abort(404, f"Store '{store_id}' not found")
        return storage.get_inventory(store_id), 200

    @ns.doc(
        "upload_inventory",
        description=(
            "Upload / replace store inventory. Body must be a JSON array of product objects. "
            "Each object can have any fields (name, sku, price, stock, description, etc.)."
        ),
    )
    @ns.expect([_product_model], validate=False)
    @ns.marshal_with(_upload_resp)
    def post(self, store_id):
        if not storage.get_store(store_id):
            ns.abort(404, f"Store '{store_id}' not found")

        data = request.get_json(force=True, silent=True)
        if not isinstance(data, list):
            ns.abort(400, "Request body must be a JSON array of product objects")

        storage.save_inventory(store_id, data)
        return {"message": "Inventory updated successfully", "count": len(data)}, 200
