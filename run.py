"""
run.py — entry point for the ACES/PIES kit assembly pipeline.

Usage:
    python run.py

No third-party dependencies. Requires Python 3.10+.
"""

import os
from src.aces_parser import parse_aces_xml
from src.availability import AvailabilityIndex
from src.interchange import InterchangeIndex
from src.kit_builder import load_kit_templates, load_target_configs, build_kits
from src.writers import write_kit_output, write_exception_list

DATA = "data/sample"
OUTPUT = "output"


def main() -> None:
    print("Parsing ACES applications...")
    apps = parse_aces_xml(os.path.join(DATA, "aces_sample.xml"))
    print(f"  {len(apps)} applications loaded")

    print("Loading availability + supersession...")
    availability = AvailabilityIndex.from_single_csv(
        os.path.join(DATA, "availability.csv")
    )

    print("Loading interchange index...")
    interchange = InterchangeIndex.from_csv(
        os.path.join(DATA, "pies_interchange.csv")
    )

    print("Loading kit templates...")
    kit_templates = load_kit_templates(os.path.join(DATA, "kit_templates.csv"))

    print("Loading target vehicle configs...")
    target_configs = load_target_configs(os.path.join(DATA, "target_configs.csv"))
    print(f"  {len(target_configs)} configs loaded")

    print("Building kits...")
    kits = build_kits(apps, kit_templates, target_configs, availability, interchange)
    print(f"  {len(kits)} kit x config combinations resolved")

    kit_path = os.path.join(OUTPUT, "kit_output.csv")
    exc_path = os.path.join(OUTPUT, "exception_list.csv")

    write_kit_output(kits, kit_path)
    write_exception_list(kits, exc_path)

    print(f"\nOutputs written:")
    print(f"  {kit_path}")
    print(f"  {exc_path}")


if __name__ == "__main__":
    main()
