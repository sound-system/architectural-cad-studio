"""AVAES geometry kernel (SI metres, degrees, right-handed Z-up)."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Sequence

Vec3 = tuple[float, float, float]


def _number(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("expected a finite number")
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError("expected a finite number") from exc
    if not math.isfinite(result):
        raise ValueError("expected a finite number")
    return result


def vec3(values: Sequence[float]) -> Vec3:
    if len(values) != 3:
        raise ValueError("a point/vector must contain three coordinates")
    return (_number(values[0]), _number(values[1]), _number(values[2]))


def _sub(a: Vec3, b: Vec3) -> Vec3:
    return tuple(x - y for x, y in zip(a, b))  # type: ignore[return-value]


def _dot(a: Vec3, b: Vec3) -> float:
    return math.fsum(x * y for x, y in zip(a, b))


def _unit(v: Vec3) -> Vec3:
    v = vec3(v)
    n = math.hypot(*v)
    if n == 0 or not math.isfinite(n):
        raise ValueError("direction must have nonzero finite magnitude")
    return tuple(x / n for x in v)  # type: ignore[return-value]


def aim_vector(azimuth_deg: float, elevation_deg: float) -> Vec3:
    """Azimuth from +X CCW toward +Y; elevation positive above horizontal."""
    azimuth_deg, elevation_deg = _number(azimuth_deg), _number(elevation_deg)
    if not 0 <= azimuth_deg < 360 or not -90 <= elevation_deg <= 90:
        raise ValueError("azimuth must be in [0,360), elevation in [-90,90]")
    a, e = math.radians(azimuth_deg), math.radians(elevation_deg)
    # Exact poles prevent arbitrary azimuth from appearing due to roundoff.
    if abs(elevation_deg) == 90:
        return (0.0, 0.0, math.copysign(1.0, elevation_deg))
    return (math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))


def source_receiver(source: Vec3, receiver: Vec3,
                    azimuth_deg: float, elevation_deg: float) -> dict:
    """Distance and angular relationship, not measured acoustic coverage."""
    source, receiver = vec3(source), vec3(receiver)
    delta = _sub(receiver, source)
    horizontal = math.hypot(delta[0], delta[1])
    distance = math.hypot(*delta)
    if distance == 0 or not math.isfinite(distance):
        raise ValueError("source and receiver must be distinct finite positions")
    direction = _unit(delta)
    aiming = aim_vector(azimuth_deg, elevation_deg)
    # atan2(cross magnitude,dot) is stable near both 0 and 180 degrees.
    cross = (aiming[1]*direction[2]-aiming[2]*direction[1],
             aiming[2]*direction[0]-aiming[0]*direction[2],
             aiming[0]*direction[1]-aiming[1]*direction[0])
    return {
        "distance_m": distance,
        "horizontal_distance_m": horizontal,
        "receiver_azimuth_deg": (math.degrees(math.atan2(delta[1], delta[0])) % 360
                                 if horizontal else None),
        "receiver_elevation_deg": math.degrees(math.atan2(delta[2], horizontal)),
        "off_axis_deg": math.degrees(math.atan2(math.hypot(*cross), _dot(aiming, direction))),
    }


def ray_plane(origin: Vec3, direction: Vec3, plane_point: Vec3,
              plane_normal: Vec3) -> dict:
    """Forward ray intersection with infinite plane; never extrapolate backward."""
    origin, plane_point = vec3(origin), vec3(plane_point)
    direction, normal = _unit(direction), _unit(plane_normal)
    denom = _dot(direction, normal)
    offset = _dot(_sub(plane_point, origin), normal)
    if abs(denom) <= 1e-12:
        return {"status": "coplanar" if abs(offset) <= 1e-12 else "parallel",
                "point_m": None, "distance_m": None}
    distance = offset / denom
    if not math.isfinite(distance):
        raise ValueError("intersection distance exceeds finite numeric range")
    if distance < 0:
        return {"status": "behind", "point_m": None, "distance_m": None}
    point = vec3(tuple(x + distance*d for x,d in zip(origin,direction)))
    return {"status": "hit", "point_m": point, "distance_m": distance}


def equipment_pose(model: dict, equipment_id: str) -> tuple[Vec3,float]:
    """Read the 0.1 minimal-model pose. Run Validate-Avaes.ps1 for full schema validation."""
    if not isinstance(model, dict) or model.get("schema_version") != "0.1":
        raise ValueError("expected AVAES minimal model schema_version 0.1")
    coord = model.get("coordinate_system", {})
    if (coord.get("length_unit"), coord.get("angle_unit"), coord.get("axes")) != ("m", "deg", "X right, Y up, Z up"):
        raise ValueError("unsupported coordinate convention or units")
    matches = [x for x in model.get("equipment", []) if x.get("id") == equipment_id]
    if len(matches) != 1:
        raise ValueError("equipment ID must resolve exactly once")
    pose = matches[0]
    point = pose["position"]
    return vec3([point[k] for k in ("x","y","z")]), _number(pose["azimuth_deg"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--equipment-id", required=True)
    parser.add_argument("--receiver", nargs=3, type=float, required=True, metavar=("X","Y","Z"))
    parser.add_argument("--elevation-deg", type=float, required=True,
                        help="explicit aim elevation: negative points downward")
    parser.add_argument("--plane-z", type=float, help="optional infinite horizontal ear plane, metres")
    args = parser.parse_args(argv)
    try:
        model = json.loads(args.model.read_text(encoding="utf-8-sig"))
        pos, az = equipment_pose(model, args.equipment_id)
        result = {"geometry_version":"0.1.0", "equipment_id":args.equipment_id,
                  "aim_azimuth_deg":az, "aim_elevation_deg":args.elevation_deg,
                  **source_receiver(pos, vec3(args.receiver), az, args.elevation_deg)}
        if args.plane_z is not None:
            result["axis_plane_intersection"] = ray_plane(pos, aim_vector(az,args.elevation_deg),
                                                         (0,0,args.plane_z), (0,0,1))
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.exit(2, f"geometry error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
