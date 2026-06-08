"""
kit_builder.py — assemble vehicle-specific kits from templates + ACES fitment.

Why config enumeration matters (the core fix over the prototype):

The set of vehicle configurations we build kits for must come from the VEHICLE
universe (VCdb), not from the part applications. If we derive configs from the
applications themselves, a broad-fitment part (specified only at BaseVehicle
level) never generates the specific FWD/AWD configs it actually covers, and the
kit for the real-world FWD vehicle ends up with phantom MISSING rows.

So the flow is:
  1. enumerate real target configs from the VCdb vehicle/engine/drive tables
  2. for each (kit template x config), test every part's application via the
     containment test in fitment.Application.fits()
  3. pick the most specific fitting part per position, resolve supersession,
     gather re-validated backups, and flag gaps
"""

from __future__ import annotations
import csv
from dataclasses import dataclass, field
from collections import defaultdict
from itertools import product

from src.fitment import Application, VehicleConfig, QUALIFIER_DIMENSIONS
from src.availability import AvailabilityIndex
from src.interchange import InterchangeIndex, ranked_backups


@dataclass
class KitPosition:
    kit_id: str
    kit_name: str
    part_terminology_id: int
    part_type_name: str
    required: bool


@dataclass
class ResolvedPosition:
    part_type_name: str
    part_terminology_id: int
    required: bool
    primary_part: str | None
    backups: list[str] = field(default_factory=list)
    flags: list[dict] = field(default_factory=list)


@dataclass
class ResolvedKit:
    kit_id: str
    kit_name: str
    config: VehicleConfig
    positions: list[ResolvedPosition]

    @property
    def is_complete(self) -> bool:
        return all(p.primary_part for p in self.positions if p.required)


def load_kit_templates(path: str) -> dict[str, list[KitPosition]]:
    kits: dict[str, list[KitPosition]] = defaultdict(list)
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            kits[row["kit_id"]].append(KitPosition(
                kit_id=row["kit_id"],
                kit_name=row["kit_name"],
                part_terminology_id=int(row["part_type_id"]),
                part_type_name=row["part_type_name"],
                required=row["required"].strip().lower() == "true",
            ))
    return dict(kits)


def load_target_configs(path: str) -> list[VehicleConfig]:
    """
    Load fully-resolved target vehicle configurations from a CSV exported
    from the VCdb (vehicle x engine x drive x submodel ...). In production
    this is a SQL query joining the VCdb attribute tables; here we read a
    flattened CSV with the same columns.
    """
    configs: list[VehicleConfig] = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            configs.append(VehicleConfig(
                base_vehicle_id=int(row["base_vehicle_id"]),
                engine_base_id=_opt_int(row.get("engine_base_id")),
                drive_type_id=_opt_int(row.get("drive_type_id")),
                sub_model_id=_opt_int(row.get("sub_model_id")),
                body_type_id=_opt_int(row.get("body_type_id")),
                brake_abs_id=_opt_int(row.get("brake_abs_id")),
            ))
    return configs


def _opt_int(value):
    if value is None or str(value).strip() == "":
        return None
    return int(value)


def _index_apps_by_part_type(apps: list[Application]) -> dict[int, list[Application]]:
    idx: dict[int, list[Application]] = defaultdict(list)
    for app in apps:
        idx[app.part_terminology_id].append(app)
    return dict(idx)


def resolve_position(
    pos: KitPosition,
    config: VehicleConfig,
    apps_by_part_type: dict[int, list[Application]],
    availability: AvailabilityIndex,
    interchange: InterchangeIndex,
) -> ResolvedPosition:
    flags: list[dict] = []

    # All applications of this part type that fit the target config,
    # most specific first (so a FWD-specific rotor beats a base-level rotor).
    fitting = sorted(
        (a for a in apps_by_part_type.get(pos.part_terminology_id, []) if a.fits(config)),
        key=lambda a: a.specificity(),
        reverse=True,
    )

    if not fitting:
        if pos.required:
            flags.append({
                "issue": "NO_FITMENT",
                "detail": f"No ACES application for PartTerminologyID {pos.part_terminology_id} fits {config.label()}",
            })
        return ResolvedPosition(pos.part_type_name, pos.part_terminology_id, pos.required, None, [], flags)

    # Pick the first fitting part that resolves to an orderable SKU.
    primary = None
    for app in fitting:
        resolved, was_superseded = availability.resolve_supersession(app.part_number)
        if was_superseded:
            flags.append({
                "issue": "SUPERSESSION_RESOLVED",
                "detail": f"{app.part_number} -> {resolved}",
            })
        if availability.is_orderable(resolved):
            primary = resolved
            break
        else:
            flags.append({
                "issue": "CANDIDATE_UNAVAILABLE",
                "detail": f"{resolved} fits but is not orderable",
            })

    if primary is None:
        flags.append({
            "issue": "NO_AVAILABLE_PART",
            "detail": f"All fitting candidates for {pos.part_type_name} are unavailable",
        })
        return ResolvedPosition(pos.part_type_name, pos.part_terminology_id, pos.required, None, [], flags)

    backups = ranked_backups(
        primary, config, pos.part_terminology_id,
        apps_by_part_type, interchange, availability,
    )

    return ResolvedPosition(
        part_type_name=pos.part_type_name,
        part_terminology_id=pos.part_terminology_id,
        required=pos.required,
        primary_part=primary,
        backups=[b["part_number"] for b in backups],
        flags=flags,
    )


def build_kits(
    apps: list[Application],
    kit_templates: dict[str, list[KitPosition]],
    target_configs: list[VehicleConfig],
    availability: AvailabilityIndex,
    interchange: InterchangeIndex,
) -> list[ResolvedKit]:
    apps_by_part_type = _index_apps_by_part_type(apps)
    resolved_kits: list[ResolvedKit] = []

    for kit_id, positions in kit_templates.items():
        kit_part_types = {p.part_terminology_id for p in positions}

        for config in target_configs:
            # Only build this kit for configs where at least one kit part type
            # has a fitting application — skip configs the kit can't touch.
            has_any = any(
                any(a.fits(config) for a in apps_by_part_type.get(pt, []))
                for pt in kit_part_types
            )
            if not has_any:
                continue

            resolved_positions = [
                resolve_position(pos, config, apps_by_part_type, availability, interchange)
                for pos in positions
            ]
            resolved_kits.append(ResolvedKit(
                kit_id=kit_id,
                kit_name=positions[0].kit_name,
                config=config,
                positions=resolved_positions,
            ))

    return resolved_kits
