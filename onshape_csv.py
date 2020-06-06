"""Onshape Variables CSV export for resolved SnapCase specs."""
import csv
import io

FIELDS = [
    ("outerLength", "dimensions", "outerLength", "mm", "Outer enclosure length"),
    ("outerWidth", "dimensions", "outerWidth", "mm", "Outer enclosure width"),
    ("innerLength", "dimensions", "innerLength", "mm", "Inner cavity length including wire allowance"),
    ("innerWidth", "dimensions", "innerWidth", "mm", "Inner cavity width"),
    ("innerHeight", "dimensions", "innerHeight", "mm", "Inner cavity height including flange pocket"),
    ("outerHeight", "dimensions", "totalHeight", "mm", "Overall height from base underside to lid top"),
    ("wallThickness", "dimensions", "wall", "mm", "Case wall thickness"),
    ("floorThickness", "dimensions", "floor", "mm", "Base floor thickness"),
    ("lidThickness", "dimensions", "lid", "mm", "Lid top plate thickness"),
    ("lidBottomHeight", "dimensions", "lidBottom", "mm", "Height of the lid underside above the base underside"),
    ("lidFlangeDepth", "dimensions", "flangeDepth", "mm", "Depth of the inner lid flange"),
    ("lidFlangeWidth", "dimensions", "flangeWall", "mm", "Radial wall thickness of the lid flange"),
    ("lidFlangeClearance", "dimensions", "lipClearance", "mm", "Radial clearance between flange and case wall"),
    ("latchCount", "latch", "count", "count", "Number of cantilever latch tabs"),
    ("latchWidth", "latch", "width", "mm", "Width of each latch tab"),
    ("latchThickness", "latch", "thickness", "mm", "Radial thickness of each latch tab"),
    ("latchHookDepth", "latch", "hookDepth", "mm", "Hook engagement depth and cantilever deflection"),
    ("latchBeamLength", "latch", "beamLength", "mm", "Effective cantilever beam length"),
    ("latchWindowHeight", "latch", "windowHeight", "mm", "Snap window height in the case wall"),
    ("latchWindowZ", "latch", "windowZ", "mm", "Snap window bottom above the base underside"),
    ("latchStrain", "latch", "strain", "ratio", "Solved cantilever bending strain"),
    ("ventColumns", "vents", "cols", "count", "Number of lid vent columns"),
    ("ventRows", "vents", "rows", "count", "Number of lid vent rows"),
    ("ventSlotLength", "vents", "slotLength", "mm", "Vent slot length along case length"),
    ("ventSlotWidth", "vents", "slotWidth", "mm", "Vent slot width along case width"),
    ("ventOpenArea", "vents", "openArea", "mm^2", "Total lid vent opening area"),
]


def _fmt(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if value != 0.0 and abs(value) < 0.01:
            text = f"{value:.6f}".rstrip("0").rstrip(".")
        else:
            text = f"{value:.4f}".rstrip("0").rstrip(".")
        return "0" if text in ("", "-0") else text
    return str(value)


def variable_rows(resolved):
    rows = []
    for name, group, key, unit, description in FIELDS:
        rows.append({"Name": name, "Value": _fmt(resolved[group][key]), "Units": unit, "Description": description})
    return rows


def export_variables_csv(resolved):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=["Name", "Value", "Units", "Description"], lineterminator="\n")
    writer.writeheader()
    for row in variable_rows(resolved):
        writer.writerow(row)
    return buffer.getvalue()


def export_variable_table(resolved):
    lines = ["| Name | Value | Units | Description |", "| --- | --- | --- | --- |"]
    for row in variable_rows(resolved):
        lines.append(f"| {row['Name']} | {row['Value']} | {row['Units']} | {row['Description']} |")
    return "\n".join(lines)
