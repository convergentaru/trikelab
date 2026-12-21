#!/usr/bin/env python3
"""TrikeLab static stability & load model (planning-level, not a certified calculation).

Assumptions are explicit inputs. Output is an engineering pre-check for the
concept, not a substitute for a structural engineer's calculation.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, asdict
from pathlib import Path

G = 9.81

# Geometry (metres): rear axle at (0, 0), front axle at y=wheelbase.
DEFAULT_GEOMETRY = {
    "wheelbase_m": 1.80,
    "track_m": 0.78,
    "cog_x_m": 0.0,          # lateral offset (assume centred)
    "cog_y_m": 0.75,         # longitudinal position from rear axle
    "cog_z_m": 0.55,         # centre of gravity height
}

# Component masses (kg) — planning assumptions for the demo build.
DEFAULT_MASSES = {
    "frame_and_platform": 38.0,
    "wheels_tyres": 12.0,
    "battery_and_electronics": 16.0,
    "seat_and_cargo_box": 9.0,
    "rider": 80.0,
    "cargo_uniform": 60.0,   # distributed over cargo platform centre
}

CARGO_CENTRE = {"x": 0.0, "y": 1.60, "z": 0.70}

# Representative positions (m) of each mass group in the concept layout.
DEFAULT_POINTS = {
    "frame_and_platform": (0.0, 0.95, 0.42),
    "wheels_tyres": (0.0, 1.35, 0.30),
    "battery_and_electronics": (0.0, 0.25, 0.42),
    "seat_and_cargo_box": (0.0, 0.85, 0.60),
    "rider": (0.0, 0.30, 0.95),
    "cargo_uniform": (0.0, 1.60, 0.70),
}

# Improved layout after the pre-check: seat and rider moved forward, wider track.
IMPROVED_GEOMETRY = {
    "wheelbase_m": 1.90,
    "track_m": 0.90,
    "cog_x_m": 0.0,
    "cog_y_m": 0.75,
    "cog_z_m": 0.55,
}
IMPROVED_POINTS = {
    **DEFAULT_POINTS,
    "rider": (0.0, 0.75, 0.85),
    "seat_and_cargo_box": (0.0, 0.85, 0.60),
    "battery_and_electronics": (0.0, 0.55, 0.40),
    "frame_and_platform": (0.0, 1.05, 0.42),
    "wheels_tyres": (0.0, 1.45, 0.30),
    "cargo_uniform": (0.0, 1.55, 0.65),
}


@dataclass
class StabilityResult:
    total_mass_kg: float
    cog_x_m: float
    cog_y_m: float
    cog_z_m: float
    front_load_share: float
    rear_load_share: float
    lateral_critical_angle_deg: float
    lateral_critical_accel_g: float
    max_speed_10m_radius_kmh: float
    braking_distance_15kmh_m: float
    pitchover_decel_g: float


def combine_cog(geometry=None, masses=None, cargo_centre=None, points=None):
    geometry = geometry or DEFAULT_GEOMETRY
    masses = masses or DEFAULT_MASSES
    cargo_centre = cargo_centre or CARGO_CENTRE
    points = dict(points or DEFAULT_POINTS)
    if cargo_centre:
        points["cargo_uniform"] = (cargo_centre["x"], cargo_centre["y"], cargo_centre["z"])
    total = sum(masses.values())
    cx = sum(masses[k] * points[k][0] for k in masses) / total
    cy = sum(masses[k] * points[k][1] for k in masses) / total
    cz = sum(masses[k] * points[k][2] for k in masses) / total
    return total, cx, cy, cz


def point_line_distance_2d(px, py, x1, y1, x2, y2):
    """Perpendicular distance from point to infinite line through (x1,y1)-(x2,y2)."""
    num = abs((x2 - x1) * (y1 - py) - (x1 - px) * (y2 - y1))
    den = math.hypot(x2 - x1, y2 - y1)
    return num / den if den else 0.0


def stability(geometry=None, masses=None, speed_kmh=15.0, turn_radius_m=10.0, decel_mps2=3.0, points=None):
    geometry = geometry or DEFAULT_GEOMETRY
    masses = masses or DEFAULT_MASSES
    total, cx, cy, cz = combine_cog(geometry, masses, points=points)

    # Static load split: moment about front axle (y = wheelbase).
    # Rear axle at y=0, front at y=wb. Sum moments about front: F_rear*wb = M*g*(wb - cy)
    wb = geometry["wheelbase_m"]
    rear_share = max(0.0, min(1.0, (wb - cy) / wb))
    front_share = 1.0 - rear_share

    # Lateral rollover: line through rear contact (0,0) and one front contact (track/2, wb).
    half_track = geometry["track_m"] / 2.0
    d_perp = point_line_distance_2d(cx, cy, 0.0, 0.0, half_track, wb)
    roll_angle = math.atan2(d_perp, cz)
    roll_accel_g = math.tan(roll_angle)
    # v_max for lateral accel a = g*tan(angle) on radius R: v = sqrt(a*R)
    v_lim = math.sqrt(roll_accel_g * G * turn_radius_m)
    v_lim_kmh = v_lim * 3.6

    v = speed_kmh / 3.6
    braking_dist = (v * v) / (2 * max(decel_mps2, 0.1))

    # Longitudinal pitch-over under braking (front wheels grip; moment about front axle):
    pitchover_g = ((wb - cy) / cz) if cz > 0 else 0.0

    return StabilityResult(
        total_mass_kg=round(total, 1),
        cog_x_m=round(cx, 3),
        cog_y_m=round(cy, 3),
        cog_z_m=round(cz, 3),
        front_load_share=round(front_share, 3),
        rear_load_share=round(rear_share, 3),
        lateral_critical_angle_deg=round(math.degrees(roll_angle), 1),
        lateral_critical_accel_g=round(roll_accel_g, 2),
        max_speed_10m_radius_kmh=round(v_lim_kmh, 1),
        braking_distance_15kmh_m=round(braking_dist, 2),
        pitchover_decel_g=round(pitchover_g, 2),
    )


def scenarios():
    return {
        "unladen_no_rider": {k: (0.0 if k in ("rider", "cargo_uniform") else v) for k, v in DEFAULT_MASSES.items()},
        "rider_only": {k: (0.0 if k == "cargo_uniform" else v) for k, v in DEFAULT_MASSES.items()},
        "rider_plus_60kg_cargo": dict(DEFAULT_MASSES),
        "rider_plus_150kg_cargo": {**DEFAULT_MASSES, "cargo_uniform": 150.0},
    }


def main():
    outdir = Path(__file__).resolve().parents[1] / "exports"
    outdir.mkdir(exist_ok=True)
    report = {}
    for name, masses in scenarios().items():
        report[name] = asdict(stability(masses=masses))
    report["improved_layout_rider_plus_60kg"] = asdict(
        stability(geometry=IMPROVED_GEOMETRY, masses=dict(DEFAULT_MASSES), points=IMPROVED_POINTS)
    )
    report["improved_layout_rider_only"] = asdict(
        stability(geometry=IMPROVED_GEOMETRY, masses=scenarios()["rider_only"], points=IMPROVED_POINTS)
    )
    (outdir / "stability.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# TrikeLab — расчёт устойчивости (плановый предварительный)", "",
             "Допущения: база 1.80 м, колея 0.78 м, ЦТ по компонентам, торможение 3 м/с², радиус поворота 10 м.", "",
             "| Сценарий | Масса, кг | ЦТ: y / z, м | Передняя/задняя нагрузка | Крит. угол, ° | Крит. боковое ускорение, g | V на R=10 м, км/ч | Тормозной путь с 15 км/ч, м |",
             "|---|---|---|---|---|---|---|---|"]
    for name, r in report.items():
        lines.append(
            f"| {name} | {r['total_mass_kg']} | {r['cog_y_m']} / {r['cog_z_m']} | "
            f"{r['front_load_share']:.0%} / {r['rear_load_share']:.0%} | {r['lateral_critical_angle_deg']} | "
            f"{r['lateral_critical_accel_g']} | {r['max_speed_10m_radius_kmh']} | {r['braking_distance_15kmh_m']} |"
        )
    lines += ["", "Это предварительная оценка для выбора компоновки. Не заменяет расчёт прочности, "
              "тормозную динамику и испытания. Прототип — только закрытая площадка."]
    (outdir / "stability.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
