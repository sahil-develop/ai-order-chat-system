from flask_restx import Namespace, Resource, fields

import storage
from services import mock_orders

ns = Namespace("orders", path="/api/stores", description="Mock order management (for testing)")

_item_model = ns.model(
    "OrderItem",
    {
        "name": fields.String(example="Wooden Chair"),
        "quantity": fields.Integer(example=1),
        "price": fields.Float(example=45.00),
    },
)

_create_order_model = ns.model(
    "CreateOrder",
    {
        "order_id": fields.String(description="Optional; auto-generated if omitted", example="ORD-100"),
        "customer_name": fields.String(required=True, example="Alice Brown"),
        "customer_email": fields.String(required=True, example="alice@example.com"),
        "items": fields.List(fields.Nested(_item_model), required=True),
        "total": fields.Float(required=True, description="Order total in USD", example=25.99),
    },
)

_order_model = ns.model(
    "Order",
    {
        "order_id": fields.String,
        "customer_name": fields.String,
        "customer_email": fields.String,
        "items": fields.List(fields.Raw),
        "total": fields.Float,
        "status": fields.String,
        "created_at": fields.String,
    },
)

_cancel_model = ns.model(
    "CancelRequest",
    {"reason": fields.String(description="Cancellation reason", example="Changed my mind")},
)

_ticket_model = ns.model(
    "Ticket",
    {
        "ticket_id": fields.String,
        "order_id": fields.String,
        "store_id": fields.String,
        "amount": fields.Float,
        "reason": fields.String,
        "created_at": fields.String,
    },
)


@ns.route("/<string:store_id>/orders")
@ns.param("store_id", "Store UUID")
class OrderList(Resource):
    @ns.doc("list_orders", description="List all orders for this store (seed + created)")
    @ns.marshal_list_with(_order_model)
    def get(self, store_id):
        if not storage.get_store(store_id):
            ns.abort(404, f"Store '{store_id}' not found")
        return mock_orders.list_orders(store_id), 200

    @ns.doc("create_order", description="Create a mock order for testing the chat cancellation flow")
    @ns.expect(_create_order_model, validate=True)
    @ns.marshal_with(_order_model, code=201)
    def post(self, store_id):
        if not storage.get_store(store_id):
            ns.abort(404, f"Store '{store_id}' not found")
        order = mock_orders.create_order(store_id, ns.payload)
        return order, 201


@ns.route("/<string:store_id>/orders/<string:order_id>")
@ns.param("store_id", "Store UUID")
@ns.param("order_id", "Order ID, e.g. ORD-001")
class OrderDetail(Resource):
    @ns.doc("get_order", description="Get order details")
    @ns.marshal_with(_order_model)
    def get(self, store_id, order_id):
        if not storage.get_store(store_id):
            ns.abort(404, f"Store '{store_id}' not found")
        order = mock_orders.get_order(store_id, order_id)
        if not order:
            ns.abort(404, f"Order '{order_id}' not found")
        return order, 200


@ns.route("/<string:store_id>/orders/<string:order_id>/cancel")
@ns.param("store_id", "Store UUID")
@ns.param("order_id", "Order ID to cancel")
class CancelOrder(Resource):
    @ns.doc(
        "cancel_order",
        description=(
            f"Cancel an order directly (bypasses AI). "
            f"Auto-refund if total < ${mock_orders.config.REFUND_THRESHOLD:.2f}, "
            f"otherwise creates a manager review ticket."
        ),
    )
    @ns.expect(_cancel_model)
    def post(self, store_id, order_id):
        if not storage.get_store(store_id):
            ns.abort(404, f"Store '{store_id}' not found")
        result, error = mock_orders.cancel_order(store_id, order_id)
        if error:
            ns.abort(400, error)
        return result, 200


@ns.route("/<string:store_id>/tickets")
@ns.param("store_id", "Store UUID")
class TicketList(Resource):
    @ns.doc("list_tickets", description="List all manager review tickets (across all stores, global mock store)")
    @ns.marshal_list_with(_ticket_model)
    def get(self, store_id):
        if not storage.get_store(store_id):
            ns.abort(404, f"Store '{store_id}' not found")
        return mock_orders.list_tickets(), 200
