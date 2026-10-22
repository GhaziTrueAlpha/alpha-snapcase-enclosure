"""Spec loading, validation, latch solver and derived dimensions for SnapCase Studio."""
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
    latch = _section(spec, "latch")
    vent = _section(spec, "vent")
    count = _integer(_field(latch, "count", "latch.count"), "latch.count", 2, 6)
    if count % 2 != 0:
        raise SpecError("latch.count must be even (latches are split across two long sides)")
    latch_width = _number(_field(latch, "width", "latch.width"), "latch.width", 4.0, 24.0)
    thickness = _number(_field(latch, "thickness", "latch.thickness"), "latch.thickness", 0.8, 3.0)
    hook = _number(_field(latch, "hook_depth", "latch.hook_depth"), "latch.hook_depth", 0.2, 2.0)
    beam = _number(_field(latch, "beam_length", "latch.beam_length"), "latch.beam_length", 6.0, 80.0)
    allowable = _number(_field(latch, "allowable_strain", "latch.allowable_strain"), "latch.allowable_strain", 0.004, 0.05)
    window_h = _number(_field(latch, "window_height", "latch.window_height"), "latch.window_height", 2.0, 8.0)
    margin = _number(_field(latch, "margin", "latch.margin"), "latch.margin", 8.0, 100.0)
    cols = _integer(_field(vent, "cols", "vent.cols"), "vent.cols", 0, 12)
    rows = _integer(_field(vent, "rows", "vent.rows"), "vent.rows", 0, 12)
    if (cols == 0) != (rows == 0):
        raise SpecError("vent.cols and vent.rows must both be zero or both be positive")
    slot_length = _number(_field(vent, "slot_length", "vent.slot_length"), "vent.slot_length", 1.0, 100.0)
    slot_width = _number(_field(vent, "slot_width", "vent.slot_width"), "vent.slot_width", 1.0, 50.0)
    gap_x = _number(_field(vent, "gap_x", "vent.gap_x"), "vent.gap_x", 1.0, 50.0)
    gap_y = _number(_field(vent, "gap_y", "vent.gap_y"), "vent.gap_y", 1.0, 50.0)
    edge_margin = _number(_field(vent, "edge_margin", "vent.edge_margin"), "vent.edge_margin", 2.0, 80.0)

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
    if flange_outer_l <= 0 or flange_outer_w <= 0 or flange_outer_l >= inner_l or flange_outer_w >= inner_w:
        raise SpecError("lid flange must sit inside the case inner walls")
    if flange_inner_l < 4.0 or flange_inner_w < 4.0:
        raise SpecError("lid flange leaves an opening smaller than 4 mm; reduce flange_wall or lip_clearance")

    per_side = count // 2
    if margin < latch_width / 2.0 + 4.0:
        raise SpecError("latch.margin must leave at least 4 mm beyond the latch half-width")
    span = outer_l - 2.0 * margin
    if span <= 0:
        raise SpecError("latch.margin leaves no room along the outer length")
    step = span / (per_side + 1)
    if per_side > 1 and step < latch_width + 2.0:
        raise SpecError("latch spacing is too tight; reduce latch.count or latch.width")
    positions = [round(margin + (i + 1) * step, 3) for i in range(per_side)]

    def strain_for(length):
        return 1.5 * thickness * hook / (length * length)

    strain = strain_for(beam)
    recommended = math.sqrt(1.5 * thickness * hook / allowable)
    fixed = False
    status = "ok"
    if strain > allowable + 1e-12:
        if not fix_latch:
            raise SpecError(f"latch strain {strain:.4f} exceeds allowable {allowable:.4f}; beam_length must be at least {recommended:.2f} mm (or pass --fix-latch)")
        beam = math.ceil(recommended * 100.0) / 100.0
        strain = strain_for(beam)
        if strain > allowable + 1e-12:
            beam = round(beam + 0.01, 2)
            strain = strain_for(beam)
        fixed = True
        status = "auto_fixed"
    window_z = lid_bottom - beam
    if beam < window_h + 1.0:
        raise SpecError("latch.beam_length must exceed latch.window_height by at least 1 mm")
    if window_z < floor + 4.0:
        raise SpecError(f"latch beam_length {beam:.2f} mm pushes the snap window into the floor zone; reduce beam_length or raise board.height")
    if window_z + window_h > lid_bottom - 1.0:
        raise SpecError("snap window must finish at least 1 mm below the lid")

    disabled = cols == 0
    slots = []
    vent_open = 0.0
    if not disabled:
        required_margin = wall + lip_clearance + flange_wall + 1.0
        if edge_margin + 1e-9 < required_margin:
            raise SpecError(f"vent.edge_margin must be at least {required_margin:.2f} mm to clear the lid flange by 1 mm")
        total_x = cols * slot_length + (cols - 1) * gap_x
        total_y = rows * slot_width + (rows - 1) * gap_y
        avail_x = outer_l - 2.0 * edge_margin
        avail_y = outer_w - 2.0 * edge_margin
        if total_x > avail_x + 1e-9:
            raise SpecError(f"vent rows are too wide: need {total_x:.2f} mm, only {avail_x:.2f} mm available; reduce cols or slot_length")
        if total_y > avail_y + 1e-9:
            raise SpecError(f"vent rows are too deep: need {total_y:.2f} mm, only {avail_y:.2f} mm available; reduce rows or slot_width")
        x0 = (outer_l - total_x) / 2.0 + slot_length / 2.0
        y0 = (outer_w - total_y) / 2.0 + slot_width / 2.0
        step_x = slot_length + gap_x
        step_y = slot_width + gap_y
        slots = [{"x": round(x0 + c * step_x, 3), "y": round(y0 + r * step_y, 3)} for r in range(rows) for c in range(cols)]
        vent_open = cols * rows * slot_length * slot_width

    dimensions = {
        "wall": round(wall, 4), "floor": round(floor, 4), "lid": round(lid, 4), "clearance": round(clearance, 4),
        "innerLength": round(inner_l, 4), "innerWidth": round(inner_w, 4), "innerHeight": round(inner_h, 4),
        "outerLength": round(outer_l, 4), "outerWidth": round(outer_w, 4), "lidBottom": round(lid_bottom, 4),
        "totalHeight": round(total_h, 4), "lipClearance": round(lip_clearance, 4),
        "flangeDepth": round(flange_depth, 4), "flangeWall": round(flange_wall, 4),
        "flangeOuterLength": round(flange_outer_l, 4), "flangeOuterWidth": round(flange_outer_w, 4),
        "flangeInnerLength": round(flange_inner_l, 4), "flangeInnerWidth": round(flange_inner_w, 4),
    }
    latch_info = {
        "count": count, "perSide": per_side, "positions": positions, "width": round(latch_width, 4),
        "thickness": round(thickness, 4), "hookDepth": round(hook, 4), "beamLength": round(beam, 4),
        "windowHeight": round(window_h, 4), "windowZ": round(window_z, 4), "strain": round(strain, 5),
        "allowableStrain": round(allowable, 5), "recommendedBeamLength": round(recommended, 3), "status": status,
    }
    vent_info = {
        "cols": cols, "rows": rows, "enabled": not disabled, "slots": slots,
        "slotLength": round(slot_length, 4), "slotWidth": round(slot_width, 4),
        "gapX": round(gap_x, 4), "gapY": round(gap_y, 4), "edgeMargin": round(edge_margin, 4),
        "openArea": round(vent_open, 2), "openRatio": round(vent_open / (outer_l * outer_w), 4),
    }
    return {
        "name": name, "material": material,
        "board": {"length": round(board_l, 4), "width": round(board_w, 4), "height": round(board_h, 4)},
        "dimensions": dimensions, "latch": latch_info, "vents": vent_info,
        "metrics": {"latchFixed": fixed, "ventOpenArea": round(vent_open, 2), "ventOpenRatio": round(vent_open / (outer_l * outer_w), 4)},
    }
