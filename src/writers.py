"""
writers.py — emit kit CSV and exception list from resolved kits.
"""

from __future__ import annotations
import csv
import os
from src.kit_builder import ResolvedKit
from src.fitment import QUALIFIER_DIMENSIONS


def write_kit_output(kits: list[ResolvedKit], path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fieldnames = [
        "kit_id", "kit_name",
        "base_vehicle_id",
        *QUALIFIER_DIMENSIONS,
        "part_terminology_id", "part_type_name", "required",
        "primary_part", "backup_1", "backup_2",
        "kit_complete", "has_flags",
    ]
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for kit in kits:
            for pos in kit.positions:
                backups = pos.backups
                row = {
                    "kit_id": kit.kit_id,
                    "kit_name": kit.kit_name,
                    "base_vehicle_id": kit.config.base_vehicle_id,
                    **{d: kit.config.dimension(d) for d in QUALIFIER_DIMENSIONS},
                    "part_terminology_id": pos.part_terminology_id,
                    "part_type_name": pos.part_type_name,
                    "required": pos.required,
                    "primary_part": pos.primary_part or "MISSING",
                    "backup_1": backups[0] if len(backups) > 0 else "",
                    "backup_2": backups[1] if len(backups) > 1 else "",
                    "kit_complete": kit.is_complete,
                    "has_flags": bool(pos.flags),
                }
                writer.writerow(row)


def write_exception_list(kits: list[ResolvedKit], path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fieldnames = [
        "kit_id", "kit_name", "vehicle_config",
        "part_type_name", "issue_type", "detail",
    ]
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for kit in kits:
            for pos in kit.positions:
                for flag in pos.flags:
                    writer.writerow({
                        "kit_id": kit.kit_id,
                        "kit_name": kit.kit_name,
                        "vehicle_config": kit.config.label(),
                        "part_type_name": pos.part_type_name,
                        "issue_type": flag["issue"],
                        "detail": flag["detail"],
                    })
