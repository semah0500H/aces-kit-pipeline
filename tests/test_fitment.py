"""
test_fitment.py — containment and specificity tests for the fitment module.
"""

import unittest
from src.fitment import Application, VehicleConfig


def _app(**kwargs) -> Application:
    defaults = dict(
        app_id="TEST", part_number="P1", part_terminology_id=6030,
        position_id=1, base_vehicle_id=12345,
    )
    defaults.update(kwargs)
    return Application(**defaults)


class TestContainment(unittest.TestCase):

    def test_base_vehicle_mismatch(self):
        app = _app(base_vehicle_id=99999)
        cfg = VehicleConfig(base_vehicle_id=12345, drive_type_id=1)
        self.assertFalse(app.fits(cfg))

    def test_base_level_app_fits_all_drive_types(self):
        """An app with no DriveType should fit FWD, AWD, and any other drive type."""
        app = _app()  # no drive_type_id
        for dt in [1, 2, 3]:
            cfg = VehicleConfig(base_vehicle_id=12345, drive_type_id=dt)
            self.assertTrue(app.fits(cfg), f"Expected fit for drive_type_id={dt}")

    def test_specific_app_does_not_fit_other_drive_type(self):
        app = _app(drive_type_id=1)  # FWD only
        cfg = VehicleConfig(base_vehicle_id=12345, drive_type_id=3)
        self.assertFalse(app.fits(cfg))

    def test_specific_app_fits_matching_drive_type(self):
        app = _app(drive_type_id=1)
        cfg = VehicleConfig(base_vehicle_id=12345, drive_type_id=1)
        self.assertTrue(app.fits(cfg))

    def test_app_specific_on_unresolved_config_dim_does_not_fit(self):
        """App pins DriveType but config hasn't resolved DriveType -> no fit."""
        app = _app(drive_type_id=1)
        cfg = VehicleConfig(base_vehicle_id=12345)  # drive_type_id=None
        self.assertFalse(app.fits(cfg))

    def test_multi_dimension_all_match(self):
        app = _app(drive_type_id=1, engine_base_id=401, brake_abs_id=1)
        cfg = VehicleConfig(base_vehicle_id=12345, drive_type_id=1, engine_base_id=401, brake_abs_id=1)
        self.assertTrue(app.fits(cfg))

    def test_multi_dimension_one_mismatch(self):
        app = _app(drive_type_id=1, engine_base_id=401)
        cfg = VehicleConfig(base_vehicle_id=12345, drive_type_id=1, engine_base_id=999)
        self.assertFalse(app.fits(cfg))


class TestSpecificity(unittest.TestCase):

    def test_zero_qualifiers(self):
        app = _app()
        self.assertEqual(app.specificity(), 0)

    def test_one_qualifier(self):
        app = _app(drive_type_id=1)
        self.assertEqual(app.specificity(), 1)

    def test_three_qualifiers(self):
        app = _app(drive_type_id=1, engine_base_id=401, brake_abs_id=2)
        self.assertEqual(app.specificity(), 3)

    def test_most_specific_wins_ordering(self):
        """Higher specificity should sort first when reversed."""
        apps = [_app(), _app(drive_type_id=1), _app(drive_type_id=1, brake_abs_id=2)]
        ranked = sorted(apps, key=lambda a: a.specificity(), reverse=True)
        self.assertEqual(ranked[0].specificity(), 2)
        self.assertEqual(ranked[-1].specificity(), 0)


if __name__ == "__main__":
    unittest.main()
