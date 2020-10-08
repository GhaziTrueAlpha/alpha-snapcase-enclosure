"""Generate the base shell half of a SnapCase Onshape FeatureScript custom feature."""
import math


def _num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("FeatureScript literal must be a finite number")
    text = f"{float(value):.3f}".rstrip("0").rstrip(".")
    return text if text not in ("", "-0") else "0"


def generate_fs(resolved):
    d = resolved["dimensions"]
    latch = resolved["latch"]
    lines = []

    def add(line=""):
        lines.append(line)

    add("FeatureScript 2069;")
    add('import(path : "onshape/std/geometry.fs", version : "2069.0");')
    add("")
    add("function addBox(context is Context, id is Id, x0 is number, y0 is number, z0 is number, x1 is number, y1 is number, z1 is number) returns Query")
    add("{")
    add('    const sketch = newSketchOnPlane(context, id + "sketch", {')
    add('        "sketchPlane" : plane(vector(0, 0, z0) * millimeter, vector(0, 0, 1))')
    add("    });")
    add('    skRectangle(sketch, "rect", {')
    add('        "firstCorner" : vector(x0, y0) * millimeter,')
    add('        "secondCorner" : vector(x1, y1) * millimeter')
    add("    });")
    add("    skSolve(sketch);")
    add('    opExtrude(context, id + "extrude", {')
    add('        "entities" : qSketchRegion(id + "sketch"),')
    add('        "direction" : vector(0, 0, 1),')
    add('        "endBound" : BoundingType.BLIND,')
    add('        "endDepth" : (z1 - z0) * millimeter')
    add("    });")
    add('    opDeleteBodies(context, id + "cleanup", {')
    add('        "entities" : qCreatedBy(id + "sketch", EntityType.BODY)')
    add("    });")
    add('    return qCreatedBy(id + "extrude", EntityType.BODY);')
    add("}")
    add("")
    add("function joinBodies(context is Context, id is Id, target is Query, tool is Query) returns Query")
    add("{")
    add('    opBoolean(context, id, { "tools" : tool, "targets" : target, "operationType" : BooleanOperationType.UNION });')
    add('    return qCreatedBy(id, EntityType.BODY);')
    add("}")
    add("")
    add("function cutBodies(context is Context, id is Id, target is Query, tool is Query) returns Query")
    add("{")
    add('    opBoolean(context, id, { "tools" : tool, "targets" : target, "operationType" : BooleanOperationType.SUBTRACTION });')
    add('    return qCreatedBy(id, EntityType.BODY);')
    add("}")
    add("")
    add('annotation { "Feature Type Name" : "SnapCase Generated" }')
    add("export const snapCaseGenerated = defineFeature(function(context is Context, id is Id, definition is map)")
    add("    precondition")
    add("    {")
    add("    }")
    add("    {")
    add("        // Base shell only; lid geometry is added by the full generator.")
    add('        var base = addBox(context, id + "base", 0, 0, 0, ' + ", ".join(_num(v) for v in (d["outerLength"], d["outerWidth"], d["floor"])) + ");")
    add("    });")
    return "\n".join(lines) + "\n"
