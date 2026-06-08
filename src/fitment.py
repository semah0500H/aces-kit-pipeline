"""
fitment.py — ACES fitment model with hierarchical qualifier resolution.

The central idea this module gets right (and the v1 prototype did not):

An ACES application specifies fitment at whatever level of detail the data
provider chose. A rotor might be specified as:

    [BaseVehicle 12345]                          -> fits ALL configs of 12345
    [BaseVehicle 12345 + DriveType FWD]          -> fits only FWD configs
    [BaseVehicle 12345 + DriveType FWD + Eng V6] -> fits only that exact config

To assemble a kit for a SPECIFIC vehicle configuration, every part's
application must be compatible with that configuration. "Compatible" means:
for each qualifier dimension, the application either (a) matches the target
config's value, or (b) leaves that dimension unspecified (= applies to all).

This is a containment test, NOT an equality test. That distinction is the
whole game — equality on the full qualifier tuple (the v1 approach) wrongly
rejects a broad-fitment part that should apply to a narrow config.

IMPORTANT: the VCdb attribute set modeled here is a reconstructed subset.
Real VCdb has many more dimensions (BodyType, BrakeABS, BrakeSystem, etc.).
The compatibility logic generalizes to all of them, but the specific
dimensions and their semantics must be validated against the real VCdb.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional


# The qualifier dimensions we reconcile on. In production this list is driven
# by the actual VCdb attribute tables present in the data, not hardcoded.
QUALIFIER_DIMENSIONS = (
    "engine_base_id",
    "drive_type_id",
    "sub_model_id",
    "body_type_id",
    "brake_abs_id",
)


@dataclass(frozen=True)
class VehicleConfig:
    """
    A fully-resolved target vehicle configuration we want a kit for.
    Unlike an application, a config has every dimension pinned to a value.
    """
    base_vehicle_id: int
    engine_base_id: Optional[int] = None
    drive_type_id: Optional[int] = None
    sub_model_id: Optional[int] = None
    body_type_id: Optional[int] = None
    brake_abs_id: Optional[int] = None

    def dimension(self, name: str) -> Optional[int]:
        return getattr(self, name)

    def label(self) -> str:
        parts = [f"BV{self.base_vehicle_id}"]
        for d in QUALIFIER_DIMENSIONS:
            v = self.dimension(d)
            if v is not None:
                parts.append(f"{d.replace('_id','')}={v}")
        return " | ".join(parts)


@dataclass
class Application:
    """
    One ACES application row. Qualifier fields left as None mean
    'unspecified' = applies to every value of that dimension.
    """
    app_id: str
    part_number: str
    part_terminology_id: int
    position_id: int
    base_vehicle_id: int
    engine_base_id: Optional[int] = None
    drive_type_id: Optional[int] = None
    sub_model_id: Optional[int] = None
    body_type_id: Optional[int] = None
    brake_abs_id: Optional[int] = None
    qdb_qualifier_ids: tuple = field(default_factory=tuple)
    qty: int = 1

    def specificity(self) -> int:
        """
        How many qualifier dimensions this application pins down.
        Used to prefer the most specific matching application when several
        applications of the same part type are compatible with a config.
        """
        return sum(
            1 for d in QUALIFIER_DIMENSIONS if getattr(self, d) is not None
        )

    def fits(self, config: VehicleConfig) -> bool:
        """
        Containment test: does this application apply to `config`?

        - BaseVehicle must match exactly.
        - For each qualifier dimension: the application either leaves it
          unspecified (applies to all) OR matches the config's value.
        - If the application pins a dimension the config has not resolved,
          it does NOT fit — we cannot claim fitment for an attribute we
          have not confirmed on the target vehicle.
        """
        if self.base_vehicle_id != config.base_vehicle_id:
            return False

        for d in QUALIFIER_DIMENSIONS:
            app_val = getattr(self, d)
            cfg_val = config.dimension(d)
            if app_val is None:
                continue  # application applies to all values of this dimension
            if cfg_val is None:
                return False  # app is specific here, config is not -> can't confirm
            if app_val != cfg_val:
                return False  # explicit mismatch
        return True
