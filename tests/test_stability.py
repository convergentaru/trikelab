import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import stability as s  # noqa: E402


def test_default_result_consistency():
    r = s.stability()
    assert 150 < r.total_mass_kg < 260
    assert abs(r.front_load_share + r.rear_load_share - 1.0) < 1e-3
    assert 5 < r.lateral_critical_angle_deg < 60
    assert r.lateral_critical_accel_g > 0.1
    assert r.braking_distance_15kmh_m > 2


def test_heavier_cargo_raises_mass_and_share_front():
    light = s.stability(masses=s.scenarios()["rider_only"])
    heavy = s.stability(masses=s.scenarios()["rider_plus_150kg_cargo"])
    assert heavy.total_mass_kg > light.total_mass_kg
    assert heavy.front_load_share > light.front_load_share


def test_improved_layout_is_more_stable_with_rider():
    base = s.stability(masses=s.scenarios()["rider_only"])
    improved = s.stability(geometry=s.IMPROVED_GEOMETRY, masses=s.scenarios()["rider_only"], points=s.IMPROVED_POINTS)
    assert improved.lateral_critical_angle_deg > base.lateral_critical_angle_deg
    assert improved.lateral_critical_accel_g > base.lateral_critical_accel_g


def test_exports_written():
    for name in ["stability.json", "stability.md"]:
        assert (ROOT / "exports" / name).exists(), name
    assert (ROOT / "exports" / "cargo_trike.stl").stat().st_size > 10000
    assert (ROOT / "exports" / "cargo_trike_iso.png").stat().st_size > 5000


def test_scad_uses_improved_layout():
    scad = (ROOT / "cad" / "cargo_trike.scad").read_text(encoding="utf-8")
    assert "wheelbase = 1900" in scad
    assert "track = 900" in scad
    assert "seat_y = 700" in scad
    assert "cargo_start = 850" in scad
