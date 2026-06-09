import json
import os
import uuid
from datetime import datetime

import config


def _ensure(path):
    os.makedirs(path, exist_ok=True)


# ── Stores ────────────────────────────────────────────────────────────────────

def _stores_path():
    _ensure(config.DATA_DIR)
    return os.path.join(config.DATA_DIR, "stores.json")


def load_stores() -> dict:
    p = _stores_path()
    if not os.path.exists(p):
        return {}
    with open(p) as f:
        return json.load(f)


def _save_stores(stores: dict):
    with open(_stores_path(), "w") as f:
        json.dump(stores, f, indent=2)


def create_store(name: str) -> dict:
    stores = load_stores()
    store_id = str(uuid.uuid4())
    stores[store_id] = {
        "id": store_id,
        "name": name,
        "created_at": datetime.utcnow().isoformat(),
    }
    _save_stores(stores)
    return stores[store_id]


def get_store(store_id: str) -> dict | None:
    return load_stores().get(store_id)


# ── Inventory ─────────────────────────────────────────────────────────────────

def _inv_path(store_id: str) -> str:
    p = os.path.join(config.DATA_DIR, store_id)
    _ensure(p)
    return os.path.join(p, "inventory.json")


def save_inventory(store_id: str, items: list):
    with open(_inv_path(store_id), "w") as f:
        json.dump(items, f, indent=2)


def get_inventory(store_id: str) -> list:
    p = _inv_path(store_id)
    if not os.path.exists(p):
        return []
    with open(p) as f:
        return json.load(f)


# ── Sessions ──────────────────────────────────────────────────────────────────

def _session_path(store_id: str, session_id: str) -> str:
    p = os.path.join(config.DATA_DIR, store_id, "sessions")
    _ensure(p)
    return os.path.join(p, f"{session_id}.json")


def get_session(store_id: str, session_id: str) -> dict:
    p = _session_path(store_id, session_id)
    if not os.path.exists(p):
        return {"session_id": session_id, "store_id": store_id, "history": []}
    with open(p) as f:
        return json.load(f)


def save_session(store_id: str, session_id: str, data: dict):
    with open(_session_path(store_id, session_id), "w") as f:
        json.dump(data, f, indent=2)
