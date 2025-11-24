"""
api_client.py

Mock "Online Store" API client for the OrderSync project.

Instead of calling a real HTTP API, this module reads orders from a local
JSON file (data/raw_orders_sample.json). If the file doesn't exist yet,
it will create it with some sample data the first time you call
`fetch_new_orders()`.

The external order format is intentionally different from the ERP schema
so that your ETL layer has something real to transform.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List, Dict, Any


# Locate the /data directory relative to this file
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
ORDERS_FILE = DATA_DIR / "raw_orders_sample.json"


def fetch_new_orders() -> List[Dict[str, Any]]:
    """
    Return a list of "external" orders from our mock Online Store.

    If the JSON file doesn't exist yet, this will create it with a set of
    sample orders and then load them.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if not ORDERS_FILE.exists():
        _write_default_orders(ORDERS_FILE)

    with ORDERS_FILE.open("r", encoding="utf-8") as f:
        orders = json.load(f)

    # Optional: you could filter only "new" orders here by status, date, etc.
    return orders


def _write_default_orders(path: Path) -> None:
    """
    Create a default set of mock orders and write them to `path` as JSON.

    This only runs once, the first time `fetch_new_orders()` is called
    and the file is missing.
    """
    sample_orders: List[Dict[str, Any]] = [
        {
            "orderId": "WEB-1001",
            "orderDate": "2025-11-20T14:32:00Z",
            "status": "paid",
            "customer": {
                "email": "jane@example.com",
                "name": "Jane Doe",
                "shippingAddress": "123 Main St, St Louis, MO 63101",
            },
            "items": [
                {
                    "sku": "DOG-FOOD-XL",
                    "name": "Extra Large Dog Food",
                    "qty": 2,
                    "unitPrice": 39.99,
                },
                {
                    "sku": "CAT-TOY-01",
                    "name": "Hanging Mouse Cat Toy",
                    "qty": 1,
                    "unitPrice": 5.99,
                },
            ],
        },
        {
            "orderId": "WEB-1002",
            "orderDate": "2025-11-21T09:05:00Z",
            "status": "paid",
            "customer": {
                "email": "mark@example.com",
                "name": "Mark Spencer",
                "shippingAddress": "456 Oak Ave, St Charles, MO 63301",
            },
            "items": [
                {
                    "sku": "DOG-FOOD-XL",
                    "name": "Extra Large Dog Food",
                    "qty": 1,
                    "unitPrice": 39.99,
                },
                {
                    "sku": "DOG-TREAT-01",
                    "name": "Chewy Dog Treats",
                    "qty": 3,
                    "unitPrice": 7.49,
                },
            ],
        },
        {
            "orderId": "WEB-1003",
            "orderDate": "2025-11-21T16:48:00Z",
            "status": "paid",
            "customer": {
                "email": "sarah@example.com",
                "name": "Sarah Lane",
                "shippingAddress": "789 Pine St, Collinsville, IL 62234",
            },
            "items": [
                {
                    "sku": "CAT-FOOD-REG",
                    "name": "Regular Cat Food",
                    "qty": 4,
                    "unitPrice": 19.99,
                }
            ],
        },
    ]

    path.write_text(json.dumps(sample_orders, indent=2), encoding="utf-8")


# Optional: small CLI for quick manual testing
def main() -> None:
    orders = fetch_new_orders()
    print(f"Loaded {len(orders)} orders from {ORDERS_FILE}:\n")
    for o in orders:
        print(f"- {o['orderId']} | {o['customer']['email']} | {len(o['items'])} items")


if __name__ == "__main__":
    main()
