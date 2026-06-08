"""
aces_parser.py — single-pass ACES XML -> Application objects.

Parses a minimal ACES 3.x XML structure. Only the attribute elements listed in
_ATTR_ELEMENTS are extracted as qualifier dimensions; extend this dict to cover
additional VCdb attributes (BodyType, BrakeSystem, etc.) as needed.
"""

from __future__ import annotations
import xml.etree.ElementTree as ET
from src.fitment import Application

_ATTR_ELEMENTS = {
    "EngineBase":  "engine_base_id",
    "DriveType":   "drive_type_id",
    "SubModel":    "sub_model_id",
    "BodyType":    "body_type_id",
    "BrakeABS":    "brake_abs_id",
}


def parse_aces_xml(path: str) -> list[Application]:
    tree = ET.parse(path)
    root = tree.getroot()
    apps: list[Application] = []

    for app_el in root.iter("App"):
        app_id = app_el.get("id", "")
        qty = int(app_el.findtext("Qty") or "1")

        part_el = app_el.find("Part")
        if part_el is None:
            continue
        part_number = part_el.text or ""
        part_terminology_id = int(part_el.get("PartTerminologyID", 0))
        position_id = int((app_el.findtext("Position") or "0"))

        bv_el = app_el.find("BaseVehicle")
        if bv_el is None:
            continue
        base_vehicle_id = int(bv_el.get("id", 0))

        qualifiers: dict[str, int] = {}
        for tag, field_name in _ATTR_ELEMENTS.items():
            el = app_el.find(tag)
            if el is not None:
                try:
                    qualifiers[field_name] = int(el.get("id", el.text or "0"))
                except (ValueError, TypeError):
                    pass

        qdb_ids: list[int] = []
        for qual_el in app_el.findall("Qual"):
            try:
                qdb_ids.append(int(qual_el.get("id", 0)))
            except (ValueError, TypeError):
                pass

        apps.append(Application(
            app_id=app_id,
            part_number=part_number,
            part_terminology_id=part_terminology_id,
            position_id=position_id,
            base_vehicle_id=base_vehicle_id,
            engine_base_id=qualifiers.get("engine_base_id"),
            drive_type_id=qualifiers.get("drive_type_id"),
            sub_model_id=qualifiers.get("sub_model_id"),
            body_type_id=qualifiers.get("body_type_id"),
            brake_abs_id=qualifiers.get("brake_abs_id"),
            qdb_qualifier_ids=tuple(qdb_ids),
            qty=qty,
        ))

    return apps
