# ACES/PIES Kit Assembly Pipeline

A Python pipeline that turns kit templates into vehicle-specific part kits using ACES fitment data, PIES interchange, and a live availability feed. It resolves fitment by **qualifier containment**, ranks ACES-revalidated backups, resolves supersession, and emits a clean kit CSV plus a structured exception list.

> **Scope note.** This repository ships with a small reconstructed sample dataset and a simplified VCdb/PCdb/Qdb schema for demonstration. The reconciliation logic is the point — the specific attribute set and schema column names should be validated against the official AutoCare release before production use.

---

## The problem this solves

A kit template (e.g. *Front Brake Kit = Rotor + Pad + Hardware*) lists part **types**, not part numbers. To produce a real kit you must, for every vehicle configuration, find the specific part number of each type that fits **that exact configuration** — not merely the same base vehicle.

### Why a BaseVehicle join is wrong

Two parts can share a `BaseVehicle` yet apply to different configurations (FWD vs AWD, standard vs HD brakes, different submodel). Joining on BaseVehicle alone bundles parts that don't belong together.

### Why this isn't a full-qualifier equality join either

An equality join on the complete qualifier tuple is the opposite error. ACES applications are specified at **whatever level of detail the provider chose**. A rotor given at BaseVehicle level (no DriveType) is meant to fit *all* drivetrains of that vehicle. Equality matching rejects it for every specific config and produces phantom gaps.

### The correct test: containment

For a part's application to fit a target configuration:
- `BaseVehicle` must match, and
- for every qualifier dimension, the application either leaves it **unspecified** (applies to all) or **matches** the config's value, and
- an application that pins a dimension the target config hasn't resolved does **not** fit — you can't claim fitment on an attribute you haven't confirmed.

When several applications of the same part type fit, the **most specific** one wins (an HD-brake-specific rotor beats a base-level rotor on the HD config).

This logic lives in [`src/fitment.py`](src/fitment.py) and is locked in by [`tests/test_fitment.py`](tests/test_fitment.py).

---

## Backups: interchange proposes, ACES disposes

PIES interchange asserts **product equivalence**, never fitment. Each interchange candidate offered as a backup is:
1. supersession-resolved to a live SKU,
2. **re-validated through ACES** — it must have its own application that fits the same target config,
3. checked for orderable availability,
4. ranked by stock descending.

A candidate that interchange lists as equivalent but that has no fitting application is rejected — even if it has the highest stock. The sample data includes exactly this case (`BR-WRONGFIT-9001`, stock 999) to prove the gate works.

---

## Architecture

```
run.py                     entry point
src/
  fitment.py               VehicleConfig, Application, containment test
  aces_parser.py           single-pass ACES XML -> Application objects
  availability.py          availability feed + supersession chains
  interchange.py           PIES interchange + ACES re-validation gate
  kit_builder.py           config enumeration + per-position resolution
  writers.py               kit CSV + exception list
sql/
  reference_schema.sql     reconstructed VCdb/PCdb/Qdb subset
tests/
  test_fitment.py          containment + specificity tests
data/sample/               sample ACES, configs, interchange, availability
output/                    generated CSVs
```

Target vehicle configurations come from the **vehicle universe** (`target_configs.csv`, in production a SQL query over the VCdb attribute tables), not from the part applications — this is what avoids phantom gaps.

---

## Quickstart

```bash
python run.py          # no third-party deps; Python 3.10+
python -m unittest tests.test_fitment -v
```

Outputs:
- `output/kit_output.csv` — one row per kit × vehicle config × position, with primary + ranked backups
- `output/exception_list.csv` — every flagged event (no fitment, unavailable, supersession applied) with full config context

---

## What the sample run demonstrates

| Behavior | Evidence in output |
|---|---|
| Base-level rotor covers FWD **and** AWD configs | `BR-1001` appears as primary on both drive types of BV 12345 |
| Most-specific application wins | HD-brake config (`brake_abs=2`) gets `BR-HD-1005`, not `BR-1001` |
| Interchange backup re-validated through ACES | `BR-WRONGFIT-9001` (highest stock) never appears as a backup |
| Supersession resolved | `BR-1003 → BR-1003-NEW`, logged in the exception list |
| Optional position gap handled quietly | AWD hardware shows `MISSING` without failing the kit |

---

## Adapting to real data

1. Export your VCdb target configurations to `target_configs.csv` (or replace `load_target_configs` with a direct SQL query).
2. Point `run.py` at your real ACES XML, PIES interchange, and availability feed.
3. Extend `QUALIFIER_DIMENSIONS` in `src/fitment.py` and `_ATTR_ELEMENTS` in `src/aces_parser.py` to cover every VCdb attribute your data uses (BodyType, BrakeSystem, etc.). The containment logic generalizes unchanged.
4. Add Qdb qualifier handling where your fitment depends on `<Qual>` elements (the parser already captures them on each application).

---

## Pilot approach

1. Client provides a few kit templates plus the corresponding ACES/PIES slice and VCdb config export.
2. Pipeline runs across all configs in that slice.
3. Output reviewed jointly — kit CSV against the exception list.
4. Edge cases resolved and the qualifier dimension list tuned, then scaled to the full catalog by adding rows to `kit_templates.csv`.
