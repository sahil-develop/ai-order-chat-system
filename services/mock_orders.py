import uuid
from datetime import datetime

import config

# ── Seed data ─────────────────────────────────────────────────────────────────

_SEED_ORDERS: dict[str, dict] = {
    "ORD-001": {
        "order_id": "ORD-001",
        "customer_name": "John Doe",
        "customer_email": "john@example.com",
        "items": [{"name": "Wooden Chair", "quantity": 2, "price": 45.00}],
        "total": 90.00,
        "status": "processing",
        "created_at": "2024-01-15T10:30:00",
    },
    "ORD-002": {
        "order_id": "ORD-002",
        "customer_name": "Jane Smith",
        "customer_email": "jane@example.com",
        "items": [{"name": "Wooden Side Table", "quantity": 1, "price": 25.00}],
        "total": 25.00,
        "status": "shipped",
        "created_at": "2024-01-14T09:00:00",
    },
    "ORD-003": {
        "order_id": "ORD-003",
        "customer_name": "Bob Johnson",
        "customer_email": "bob@example.com",
        "items": [{"name": "Wooden Wall Shelf", "quantity": 1, "price": 15.99}],
        "total": 15.99,
        "status": "delivered",
        "created_at": "2024-01-10T14:00:00",
    },
}

_store_orders: dict[str, dict[str, dict]] = {}
_tickets: list[dict] = []


def get_order(store_id: str, order_id: str) -> dict | None:
    return _store_orders.get(store_id, {}).get(order_id) or _SEED_ORDERS.get(order_id)


def list_orders(store_id: str) -> list[dict]:
    return list(_SEED_ORDERS.values()) + list(_store_orders.get(store_id, {}).values())


def create_order(store_id: str, data: dict) -> dict:
    _store_orders.setdefault(store_id, {})
    order_id = data.get("order_id") or f"ORD-{str(uuid.uuid4())[:8].upper()}"
    order = {
        "order_id": order_id,
        "store_id": store_id,
        "status": "processing",
        "created_at": datetime.utcnow().isoformat(),
        **data,
    }
    order["order_id"] = order_id
    _store_orders[store_id][order_id] = order
    return order


def cancel_order(store_id: str, order_id: str) -> tuple[dict | None, str | None]:
    order = get_order(store_id, order_id)
    if not order:
        return None, f"Order '{order_id}' not found."
    if order.get("status") in ("cancelled", "delivered"):
        return None, f"Order '{order_id}' cannot be cancelled (status: {order['status']})."
    total: float = float(order.get("total", 0))
    if order_id in _SEED_ORDERS:
        _SEED_ORDERS[order_id]["status"] = "cancelled"
    else:
        _store_orders[store_id][order_id]["status"] = "cancelled"
    if total < config.REFUND_THRESHOLD:
        return {
            "action": "refunded",
            "order_id": order_id,
            "amount": total,
            "refund_id": f"REF-{str(uuid.uuid4())[:8].upper()}",
            "message": f"Order cancelled. ${total:.2f} refund initiated automatically.",
        }, None
    else:
        ticket_id = f"TKT-{str(uuid.uuid4())[:8].upper()}"
        ticket = {
            "ticket_id": ticket_id,
            "order_id": order_id,
            "store_id": store_id,
            "amount": total,
            "reason": "cancellation_over_threshold",
            "created_at": datetime.utcnow().isoformat(),
        }
        _tickets.append(ticket)
        return {
            "action": "ticket_created",
            "order_id": order_id,
            "amount": total,
            "ticket_id": ticket_id,
            "message": (
                f"Order cancelled. Amount ${total:.2f} exceeds ${config.REFUND_THRESHOLD:.2f} threshold. "
                f"Manager ticket {ticket_id} created for manual review."
            ),
        }, None


def list_tickets() -> list[dict]:
    return _tickets
