"""
availability.py — live availability feed and supersession chain resolution.
"""

from __future__ import annotations
import csv
from collections import defaultdict


class AvailabilityIndex:
    def __init__(
        self,
        stock: dict[str, int],
        orderable: set[str],
        supersessions: dict[str, str],
    ):
        self._stock = stock
        self._orderable = orderable
        self._supersessions = supersessions

    @classmethod
    def from_csv(cls, avail_path: str, supersession_path: str | None = None) -> "AvailabilityIndex":
        stock: dict[str, int] = {}
        orderable: set[str] = set()
        supersessions: dict[str, str] = {}

        with open(avail_path, newline="") as f:
            for row in csv.DictReader(f):
                pn = row["part_number"]
                qty = int(row.get("stock_qty", 0))
                stock[pn] = qty
                if row.get("orderable", "true").strip().lower() == "true":
                    orderable.add(pn)

        if supersession_path:
            with open(supersession_path, newline="") as f:
                for row in csv.DictReader(f):
                    supersessions[row["old_part"]] = row["new_part"]

        return cls(stock, orderable, supersessions)

    @classmethod
    def from_single_csv(cls, path: str) -> "AvailabilityIndex":
        """Load from a combined CSV that has part_number, stock_qty, orderable, superseded_by."""
        stock: dict[str, int] = {}
        orderable: set[str] = set()
        supersessions: dict[str, str] = {}

        with open(path, newline="") as f:
            for row in csv.DictReader(f):
                pn = row["part_number"]
                stock[pn] = int(row.get("stock_qty", 0))
                if row.get("orderable", "true").strip().lower() == "true":
                    orderable.add(pn)
                sup = row.get("superseded_by", "").strip()
                if sup:
                    supersessions[pn] = sup

        return cls(stock, orderable, supersessions)

    def resolve_supersession(self, part_number: str, _depth: int = 0) -> tuple[str, bool]:
        """Follow supersession chain. Returns (resolved_part, was_superseded)."""
        if _depth > 10:
            return part_number, False
        nxt = self._supersessions.get(part_number)
        if nxt is None:
            return part_number, False
        resolved, _ = self.resolve_supersession(nxt, _depth + 1)
        return resolved, True

    def is_orderable(self, part_number: str) -> bool:
        return part_number in self._orderable

    def stock(self, part_number: str) -> int:
        return self._stock.get(part_number, 0)
