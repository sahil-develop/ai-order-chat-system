import json
import os
import uuid
from datetime import datetime

import config


def _ensure(path):
    os.makedirs(path, exist_ok=True)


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
