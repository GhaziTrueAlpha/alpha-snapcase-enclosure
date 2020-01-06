"""Spec loading, validation and core dimensions for SnapCase Studio."""
import json
import math
import re
from pathlib import Path


class SpecError(ValueError):
    pass


def _number(value, label, lo=None, hi=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise SpecError(label + " must be a finite number")
    if lo is not None and value < lo:
        raise SpecError(f"{label} must be >= {lo}")
    if hi is not None and value > hi:
        raise SpecError(f"{label} must be <= {hi}")
    return float(value)


def _integer(value, label, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise SpecError(f"{label} must be an integer from {lo} to {hi}")
    return int(value)


def _section(spec, key):
    value = spec.get(key)
    if not isinstance(value, dict):
        raise SpecError(key + " section is required")
    return value


def _field(section, key, label):
    if key not in section:
        raise SpecError("missing field: " + label)
    return section[key]


def load_spec(path):
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise SpecError("cannot read spec: " + str(exc))
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SpecError("spec is not valid JSON: " + str(exc))
    if not isinstance(data, dict):
        raise SpecError("spec root must be a JSON object")
    return data


def safe_name(name):
    slug = re.sub(r"[^a-z0-9-]+", "-", str(name).lower()).strip("-")
    return slug or "snapcase"


def resolve_spec(spec, fix_latch=False):
    if not isinstance(spec, dict):
        raise SpecError("spec must be a JSON object")
    name = str(spec.get("name", "snapcase")).strip() or "snapcase"
    material = str(spec.get("material", "PETG")).strip().upper() or "PETG"
    board = _section(spec, "board")
    board_l = _number(_field(board, "length", "board.length"), "board.length", 5.0, 500.0)
    board_w = _number(_field(board, "width", "board.width"), "board.width", 5.0, 500.0)
    board_h = _number(_field(board, "height", "board.height"), "board.height", 2.0, 300.0)
    clearance = _number(_field(spec, "clearance", "clearance"), "clearance", 0.2, 2.0)
    wire = _number(_field(spec, "wire_allowance", "wire_allowance"), "wire_allowance", 0.0, 40.0)
    wall = _number(_field(spec, "wall", "wall"), "wall", 1.6, 6.0)
    floor = _number(_field(spec, "floor", "floor"), "floor", 1.2, 6.0)
    lid = _number(_field(spec, "lid", "lid"), "lid", 1.6, 6.0)
    lip_height = _number(_field(spec, "lip_height", "lip_height"), "lip_height", 1.2, 8.0)
    lip_clearance = _number(_field(spec, "lip_clearance", "lip_clearance"), "lip_clearance", 0.1, 0.6)
    flange_wall = _number(_field(spec, "flange_wall", "flange_wall"), "flange_wall", 1.0, 3.0)
    flange_depth = lip_height
    inner_l = board_l + wire + 2.0 * clearance
    inner_w = board_w + 2.0 * clearance
    inner_h = board_h + clearance + flange_depth + 1.0
    outer_l = inner_l + 2.0 * wall
    outer_w = inner_w + 2.0 * wall
    lid_bottom = floor + inner_h
    total_h = lid_bottom + lid
    flange_outer_l = inner_l - 2.0 * lip_clearance
    flange_outer_w = inner_w - 2.0 * lip_clearance
    flange_inner_l = flange_outer_l - 2.0 * flange_wall
    flange_inner_w = flange_outer_w - 2.0 * flange_wall
    dimensions = {
        "wall": round(wall, 4), "floor": round(floor, 4), "lid": round(lid, 4), "clearance": round(clearance, 4),
        "innerLength": round(inner_l, 4), "innerWidth": round(inner_w, 4), "innerHeight": round(inner_h, 4),
        "outerLength": round(outer_l, 4), "outerWidth": round(outer_w, 4), "lidBottom": round(lid_bottom, 4),
        "totalHeight": round(total_h, 4), "lipClearance": round(lip_clearance, 4),
        "flangeDepth": round(flange_depth, 4), "flangeWall": round(flange_wall, 4),
        "flangeOuterLength": round(flange_outer_l, 4), "flangeOuterWidth": round(flange_outer_w, 4),
        "flangeInnerLength": round(flange_inner_l, 4), "flangeInnerWidth": round(flange_inner_w, 4),
    }
    return {"name": name, "material": material, "board": {"length": round(board_l, 4), "width": round(board_w, 4), "height": round(board_h, 4)}, "dimensions": dimensions}
