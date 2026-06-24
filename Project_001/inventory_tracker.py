#!/usr/bin/env python3
"""Simple inventory tracking CLI with JSON persistence."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

DEFAULT_DB_FILE = "inventory_data.json"


@dataclass
class Item:
    sku: str
    name: str
    quantity: int
    reorder_level: int
    price: float
    category: str = "General"
    updated_at: str = ""


class InventoryStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.data: Dict[str, Dict] = {"items": {}}
        self.load()

    def load(self) -> None:
        if not self.db_path.exists():
            self.data = {"items": {}}
            return

        with self.db_path.open("r", encoding="utf-8") as f:
            loaded = json.load(f)

        if not isinstance(loaded, dict) or "items" not in loaded:
            raise ValueError("Invalid inventory file format.")

        self.data = loaded

    def save(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self.db_path.open("w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)

    def _timestamp(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def add_item(self, item: Item) -> None:
        items = self.data["items"]
        if item.sku in items:
            raise ValueError(f"SKU '{item.sku}' already exists.")
        item.updated_at = self._timestamp()
        items[item.sku] = asdict(item)
        self.save()

    def update_item(self, sku: str, **updates) -> None:
        items = self.data["items"]
        if sku not in items:
            raise ValueError(f"SKU '{sku}' not found.")

        current = items[sku]
        for key, value in updates.items():
            if value is not None:
                current[key] = value

        current["updated_at"] = self._timestamp()
        self.save()

    def remove_item(self, sku: str) -> None:
        items = self.data["items"]
        if sku not in items:
            raise ValueError(f"SKU '{sku}' not found.")
        del items[sku]
        self.save()

    def adjust_stock(self, sku: str, delta: int) -> None:
        items = self.data["items"]
        if sku not in items:
            raise ValueError(f"SKU '{sku}' not found.")

        new_qty = int(items[sku]["quantity"]) + delta
        if new_qty < 0:
            raise ValueError("Stock adjustment would result in negative quantity.")

        items[sku]["quantity"] = new_qty
        items[sku]["updated_at"] = self._timestamp()
        self.save()

    def list_items(self, low_stock_only: bool = False, category: str | None = None) -> List[Dict]:
        entries = list(self.data["items"].values())

        if category:
            entries = [e for e in entries if str(e.get("category", "")).lower() == category.lower()]

        if low_stock_only:
            entries = [e for e in entries if int(e["quantity"]) <= int(e["reorder_level"])]

        return sorted(entries, key=lambda e: e["sku"])

    def find_item(self, sku: str) -> Dict:
        item = self.data["items"].get(sku)
        if not item:
            raise ValueError(f"SKU '{sku}' not found.")
        return item


def positive_int(value: str) -> int:
    parsed = int(value)
    if parsed < 0:
        raise argparse.ArgumentTypeError("Value must be 0 or greater.")
    return parsed


def non_negative_float(value: str) -> float:
    parsed = float(value)
    if parsed < 0:
        raise argparse.ArgumentTypeError("Value must be 0 or greater.")
    return parsed


def format_items(items: List[Dict]) -> str:
    if not items:
        return "No items found."

    headers = ["SKU", "Name", "Qty", "Reorder", "Price", "Category", "Updated"]
    rows = [
        [
            str(i.get("sku", "")),
            str(i.get("name", "")),
            str(i.get("quantity", "")),
            str(i.get("reorder_level", "")),
            f"{float(i.get('price', 0.0)):.2f}",
            str(i.get("category", "")),
            str(i.get("updated_at", "")),
        ]
        for i in items
    ]

    col_widths = [len(h) for h in headers]
    for row in rows:
        for idx, col in enumerate(row):
            col_widths[idx] = max(col_widths[idx], len(col))

    def fmt_row(columns: List[str]) -> str:
        return " | ".join(col.ljust(col_widths[idx]) for idx, col in enumerate(columns))

    lines = [fmt_row(headers), "-+-".join("-" * w for w in col_widths)]
    lines.extend(fmt_row(row) for row in rows)
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Inventory tracking CLI")
    parser.add_argument("--db", default=DEFAULT_DB_FILE, help="Path to JSON inventory database file")

    sub = parser.add_subparsers(dest="command", required=True)

    add_p = sub.add_parser("add", help="Add a new item")
    add_p.add_argument("--sku", required=True, help="Unique SKU")
    add_p.add_argument("--name", required=True, help="Item name")
    add_p.add_argument("--quantity", required=True, type=positive_int, help="Current quantity")
    add_p.add_argument("--reorder-level", required=True, type=positive_int, help="Reorder threshold")
    add_p.add_argument("--price", required=True, type=non_negative_float, help="Unit price")
    add_p.add_argument("--category", default="General", help="Item category")

    upd_p = sub.add_parser("update", help="Update item metadata")
    upd_p.add_argument("--sku", required=True, help="SKU to update")
    upd_p.add_argument("--name", help="New item name")
    upd_p.add_argument("--reorder-level", type=positive_int, help="New reorder threshold")
    upd_p.add_argument("--price", type=non_negative_float, help="New unit price")
    upd_p.add_argument("--category", help="New category")

    adj_p = sub.add_parser("adjust", help="Adjust stock quantity")
    adj_p.add_argument("--sku", required=True, help="SKU to adjust")
    adj_p.add_argument("--delta", required=True, type=int, help="Stock change (+/-)")

    rem_p = sub.add_parser("remove", help="Remove an item")
    rem_p.add_argument("--sku", required=True, help="SKU to remove")

    get_p = sub.add_parser("get", help="Show one item")
    get_p.add_argument("--sku", required=True, help="SKU to display")

    list_p = sub.add_parser("list", help="List inventory items")
    list_p.add_argument("--low-stock", action="store_true", help="Only show low-stock items")
    list_p.add_argument("--category", help="Filter by category")

    return parser


def run(args: argparse.Namespace) -> int:
    store = InventoryStore(Path(args.db))

    try:
        if args.command == "add":
            store.add_item(
                Item(
                    sku=args.sku,
                    name=args.name,
                    quantity=args.quantity,
                    reorder_level=args.reorder_level,
                    price=args.price,
                    category=args.category,
                )
            )
            print(f"Added item '{args.sku}'.")
            return 0

        if args.command == "update":
            store.update_item(
                args.sku,
                name=args.name,
                reorder_level=args.reorder_level,
                price=args.price,
                category=args.category,
            )
            print(f"Updated item '{args.sku}'.")
            return 0

        if args.command == "adjust":
            store.adjust_stock(args.sku, args.delta)
            item = store.find_item(args.sku)
            print(f"Adjusted item '{args.sku}' to quantity {item['quantity']}.")
            return 0

        if args.command == "remove":
            store.remove_item(args.sku)
            print(f"Removed item '{args.sku}'.")
            return 0

        if args.command == "get":
            item = store.find_item(args.sku)
            print(format_items([item]))
            return 0

        if args.command == "list":
            print(format_items(store.list_items(low_stock_only=args.low_stock, category=args.category)))
            return 0

        return 1

    except ValueError as ex:
        print(f"Error: {ex}")
        return 2


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
