import uuid
from datetime import datetime

import config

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
