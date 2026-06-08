"""
interchange.py — PIES interchange candidates, re-validated through ACES.

Key principle: a PIES interchange relationship asserts product equivalence
(form/fit/function), NOT vehicle fitment. Every interchange candidate proposed
as a backup must independently pass an ACES fitment check against the SAME
target vehicle configuration before it is accepted.
"""

from __future__ import annotations
import csv
from collections import defaultdict
from src.fitment import Application, VehicleConfig
from src.availability import AvailabilityIndex


class InterchangeIndex:
    def __init__(self, mapping: dict[str, list[str]]):
        self._mapping = mapping

    @classmethod
    def from_csv(cls, path: str) -> "InterchangeIndex":
        mapping: dict[str, list[str]] = defaultdict(list)
        with open(path, newline="") as f:
            for row in csv.DictReader(f):
                mapping[row["part_number"]].append(row["interchange_part"])
        return cls(dict(mapping))

    def candidates_for(self, part_number: str) -> list[str]:
        return self._mapping.get(part_number, [])


def ranked_backups(
    primary_part: str,
    target_config: VehicleConfig,
    part_terminology_id: int,
    apps_by_part_type: dict[int, list[Application]],
    interchange: InterchangeIndex,
    availability: AvailabilityIndex,
) -> list[dict]:
    """
    Build the ranked backup list for one kit position.

    Pipeline per candidate:
      1. pull interchange candidates (product equivalence)
      2. resolve supersession to a live part number
      3. RE-VALIDATE against ACES: the resolved part must have its own
         application that fits target_config for this part type
      4. require orderable availability
      5. rank surviving candidates by stock descending
    """
    fitting_part_numbers = {
        app.part_number
        for app in apps_by_part_type.get(part_terminology_id, [])
        if app.fits(target_config)
    }

    results: list[dict] = []
    seen: set[str] = set()

    for raw_candidate in interchange.candidates_for(primary_part):
        resolved, was_superseded = availability.resolve_supersession(raw_candidate)
        if resolved == primary_part or resolved in seen:
            continue
        seen.add(resolved)

        # ACES re-validation gate
        if resolved not in fitting_part_numbers:
            continue

        if not availability.is_orderable(resolved):
            continue

        results.append({
            "part_number": resolved,
            "stock_qty": availability.stock(resolved),
            "from_interchange": raw_candidate,
            "supersession_applied": was_superseded,
        })

    results.sort(key=lambda r: r["stock_qty"], reverse=True)
    return results
