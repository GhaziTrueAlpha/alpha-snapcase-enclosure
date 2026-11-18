#!/usr/bin/env python3
"""SnapCase Studio CLI: validate specs and emit Onshape artifacts."""
import argparse
import json
import sys
from pathlib import Path

from fs_codegen import generate_fs
from onshape_csv import export_variables_csv
from snap_spec import SpecError, load_spec, resolve_spec, safe_name


def build_parser():
    parser = argparse.ArgumentParser(description="Generate Onshape FeatureScript, variable CSV and resolved JSON for a sensor enclosure.")
    parser.add_argument("spec", help="path to enclosure JSON spec")
    parser.add_argument("--out-dir", default="out", help="directory for generated artifacts (default: out)")
    parser.add_argument("--fix-latch", action="store_true", help="lengthen cantilever latch beams that exceed the strain limit")
    parser.add_argument("--json", action="store_true", help="print a JSON summary instead of text")
    parser.add_argument("--print-fs", action="store_true", help="print generated FeatureScript to stdout after writing artifacts")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.json and args.print_fs:
        parser.error("--json and --print-fs cannot be combined")
    try:
        spec = load_spec(args.spec)
        resolved = resolve_spec(spec, fix_latch=args.fix_latch)
        script = generate_fs(resolved)
        csv_text = export_variables_csv(resolved)
        out_dir = Path(args.out_dir)
        if out_dir.exists() and not out_dir.is_dir():
            raise SpecError("--out-dir exists but is not a directory: " + str(out_dir))
        out_dir.mkdir(parents=True, exist_ok=True)
        name = safe_name(resolved["name"])
        paths = [
            out_dir / (name + ".resolved.json"),
            out_dir / (name + ".onshape-variables.csv"),
            out_dir / (name + ".snapcase.fs"),
        ]
        paths[0].write_text(json.dumps(resolved, indent=2) + "\n", encoding="utf-8")
        paths[1].write_text(csv_text, encoding="utf-8")
        paths[2].write_text(script, encoding="utf-8")
    except (SpecError, ValueError, OSError) as exc:
        parser.error(str(exc))
    summary = {
        "name": resolved["name"], "dimensions": resolved["dimensions"], "latch": resolved["latch"],
        "vents": {"cols": resolved["vents"]["cols"], "rows": resolved["vents"]["rows"], "openArea": resolved["vents"]["openArea"]},
        "outputs": [str(p) for p in paths],
    }
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        d = resolved["dimensions"]
        latch = resolved["latch"]
        print(f"SnapCase {resolved['name']}: {d['outerLength']:.2f} x {d['outerWidth']:.2f} x {d['totalHeight']:.2f} mm")
        print(f"Latch: {latch['count']} tab(s), beam {latch['beamLength']:.2f} mm, strain {latch['strain']:.5f} ({latch['status']})")
        print(f"Vents: {resolved['vents']['openRatio'] * 100:.1f} percent of lid footprint")
        for path in paths:
            print("Wrote " + str(path))
        if args.print_fs:
            print(script)
    return 0


if __name__ == "__main__":
    sys.exit(main())
