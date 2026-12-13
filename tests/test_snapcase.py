import copy
import csv
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fs_codegen import generate_fs, safe_label, verify_feature_script
from onshape_csv import export_variable_table, export_variables_csv, variable_rows
from snap_spec import SpecError, load_spec, resolve_spec, safe_name
from snapcase import main


def sample_spec():
    return load_spec(ROOT / "specs" / "esp32-bme280.json")


class SnapDimensionTests(unittest.TestCase):
    def test_sample_dimensions_and_latch(self):
        resolved = resolve_spec(sample_spec())
        d = resolved["dimensions"]
        self.assertAlmostEqual(d["innerLength"], 65.2)
        self.assertAlmostEqual(d["innerWidth"], 33.7)
        self.assertAlmostEqual(d["innerHeight"], 22.8)
        self.assertAlmostEqual(d["outerLength"], 70.0)
        self.assertAlmostEqual(d["outerWidth"], 38.5)
        self.assertAlmostEqual(d["lidBottom"], 24.8)
        self.assertAlmostEqual(d["totalHeight"], 27.2)
        self.assertAlmostEqual(d["flangeInnerLength"], 61.5)
        self.assertAlmostEqual(d["flangeInnerWidth"], 30.0)
        latch = resolved["latch"]
        self.assertEqual(latch["positions"], [35.0])
        self.assertAlmostEqual(latch["strain"], 0.00444, places=5)
        self.assertEqual(latch["status"], "ok")
        self.assertAlmostEqual(latch["windowZ"], 6.8)
        self.assertFalse(resolved["metrics"]["latchFixed"])

    def test_second_sample_resolves(self):
        resolved = resolve_spec(load_spec(ROOT / "specs" / "raspberry-pi-pico.json"))
        self.assertEqual(resolved["name"], "pico-climate-node")
        self.assertTrue(resolved["vents"]["enabled"])
        self.assertEqual(len(resolved["vents"]["slots"]), 4)
        self.assertEqual(resolved["latch"]["status"], "ok")
        self.assertGreater(resolved["dimensions"]["flangeInnerWidth"], 4.0)

    def test_vent_layout(self):
        resolved = resolve_spec(sample_spec())
        vents = resolved["vents"]
        self.assertTrue(vents["enabled"])
        self.assertEqual(len(vents["slots"]), 9)
        self.assertAlmostEqual(vents["openArea"], 216.0)
        self.assertAlmostEqual(vents["openRatio"], 216.0 / (70.0 * 38.5), places=4)
        xs = sorted({slot["x"] for slot in vents["slots"]})
        self.assertEqual(len(xs), 3)
        self.assertAlmostEqual((xs[0] + xs[-1]) / 2.0, 35.0, places=2)

    def test_validation_errors(self):
        base = sample_spec()
        cases = []
        bad = copy.deepcopy(base); bad["wall"] = 1.0; cases.append(bad)
        bad = copy.deepcopy(base); bad["wall"] = True; cases.append(bad)
        bad = copy.deepcopy(base); bad["latch"]["count"] = 3; cases.append(bad)
        bad = copy.deepcopy(base); bad["latch"]["beam_length"] = 22.0; cases.append(bad)
        bad = copy.deepcopy(base); del bad["vent"]["slot_length"]; cases.append(bad)
        bad = copy.deepcopy(base); bad["vent"]["cols"] = 20; cases.append(bad)
        bad = copy.deepcopy(base); bad["vent"]["cols"] = 0; cases.append(bad)
        bad = copy.deepcopy(base); bad["vent"]["edge_margin"] = 5.0; cases.append(bad)
        bad = copy.deepcopy(base); bad["board"]["width"] = 8.0; bad["wall"] = 2.0; bad["flange_wall"] = 3.0; bad["lip_clearance"] = 0.6; cases.append(bad)
        bad = copy.deepcopy(base); del bad["board"]; cases.append(bad)
        bad = copy.deepcopy(base); bad["clearance"] = float("nan"); cases.append(bad)
        for spec in cases:
            with self.assertRaises(SpecError):
                resolve_spec(spec)

    def test_latch_auto_fix(self):
        spec = sample_spec()
        spec["latch"]["beam_length"] = 8.0
        with self.assertRaises(SpecError) as ctx:
            resolve_spec(spec)
        self.assertIn("--fix-latch", str(ctx.exception))
        fixed = resolve_spec(spec, fix_latch=True)
        latch = fixed["latch"]
        self.assertEqual(latch["status"], "auto_fixed")
        self.assertTrue(fixed["metrics"]["latchFixed"])
        self.assertGreaterEqual(latch["beamLength"], latch["recommendedBeamLength"])
        self.assertLessEqual(latch["strain"], latch["allowableStrain"])
        self.assertAlmostEqual(latch["beamLength"], 8.95)
        self.assertAlmostEqual(latch["windowZ"], 24.8 - latch["beamLength"], places=3)

    def test_four_latches_are_evenly_spaced(self):
        spec = sample_spec()
        spec["latch"]["count"] = 4
        latch = resolve_spec(spec)["latch"]
        self.assertEqual(latch["count"], 4)
        self.assertEqual(len(latch["positions"]), 2)
        self.assertAlmostEqual(latch["positions"][0], 29.333, places=3)
        self.assertAlmostEqual(latch["positions"][1], 40.667, places=3)
        self.assertGreater(latch["positions"][0], latch["width"] / 2.0)
        self.assertLess(latch["positions"][1], 70.0 - latch["width"] / 2.0)

    def test_vents_can_be_disabled(self):
        spec = sample_spec()
        spec["vent"]["cols"] = 0
        spec["vent"]["rows"] = 0
        vents = resolve_spec(spec)["vents"]
        self.assertFalse(vents["enabled"])
        self.assertEqual(vents["slots"], [])
        self.assertEqual(vents["openArea"], 0.0)
        self.assertEqual(vents["openRatio"], 0.0)

    def test_load_and_name_helpers(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text("{not json", encoding="utf-8")
            with self.assertRaises(SpecError):
                load_spec(bad)
            with self.assertRaises(SpecError):
                load_spec(Path(tmp) / "missing.json")
            listy = Path(tmp) / "list.json"
            listy.write_text("[]", encoding="utf-8")
            with self.assertRaises(SpecError):
                load_spec(listy)
        self.assertEqual(safe_name("ESP32 BME/280"), "esp32-bme-280")
        self.assertEqual(safe_name("***"), "snapcase")
        self.assertEqual(safe_label("my case (rev 2)"), "my-case-rev-2")


class SnapArtifactTests(unittest.TestCase):
    def test_csv_rows(self):
        resolved = resolve_spec(sample_spec())
        rows = variable_rows(resolved)
        self.assertEqual(len(rows), 26)
        parsed = list(csv.DictReader(io.StringIO(export_variables_csv(resolved))))
        self.assertEqual(list(parsed[0].keys()), ["Name", "Value", "Units", "Description"])
        by_name = {row["Name"]: row for row in parsed}
        self.assertEqual(by_name["outerLength"]["Value"], "70")
        self.assertEqual(by_name["outerLength"]["Units"], "mm")
        self.assertEqual(by_name["latchCount"]["Value"], "2")
        self.assertEqual(by_name["latchCount"]["Units"], "count")
        self.assertEqual(by_name["latchStrain"]["Value"], "0.00444")
        self.assertIn("| outerLength | 70 | mm |", export_variable_table(resolved))

    def test_feature_script_structure(self):
        resolved = resolve_spec(sample_spec())
        code = generate_fs(resolved)
        self.assertTrue(verify_feature_script(code))
        self.assertIn("FeatureScript 2069;", code)
        self.assertIn('annotation { "Feature Type Name" : "SnapCase Generated" }', code)
        self.assertEqual(code.count("cutBodies(context"), 12)
        self.assertEqual(code.count("joinBodies(context"), 13)
        self.assertIn("version : \"2069.0\"", code)
        self.assertNotIn("NaN", code)
        self.assertEqual(code.count("{"), code.count("}"))
        self.assertEqual(code.count("("), code.count(")"))

    def test_feature_script_verifier(self):
        with self.assertRaises(ValueError):
            verify_feature_script("")
        with self.assertRaises(ValueError):
            verify_feature_script("FeatureScript 2069; {")
        with self.assertRaises(ValueError):
            verify_feature_script("FeatureScript 2069; defineFeature( addBox( joinBodies( cutBodies( BooleanOperationType.UNION BooleanOperationType.SUBTRACTION { nan")
        good = (
            'FeatureScript 2069; defineFeature( function addBox( function joinBodies( function cutBodies( '
            'BooleanOperationType.UNION BooleanOperationType.SUBTRACTION {}))))'
        )
        self.assertTrue(verify_feature_script(good))
        with self.assertRaises(ValueError):
            verify_feature_script("FeatureScript 2069; nan")


class SnapCliTests(unittest.TestCase):
    def test_cli_writes_three_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            with redirect_stdout(out):
                rc = main([str(ROOT / "specs" / "esp32-bme280.json"), "--out-dir", tmp])
            self.assertEqual(rc, 0)
            self.assertIn("SnapCase esp32-bme280: 70.00 x 38.50 x 27.20 mm", out.getvalue())
            self.assertIn("strain 0.00444 (ok)", out.getvalue())
            out_dir = Path(tmp)
            resolved = json.loads((out_dir / "esp32-bme280.resolved.json").read_text(encoding="utf-8"))
            self.assertEqual(resolved["latch"]["count"], 2)
            csv_text = (out_dir / "esp32-bme280.onshape-variables.csv").read_text(encoding="utf-8")
            self.assertIn("Name,Value,Units,Description", csv_text)
            fs_text = (out_dir / "esp32-bme280.snapcase.fs").read_text(encoding="utf-8")
            self.assertTrue(verify_feature_script(fs_text))

    def test_cli_fix_latch_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = sample_spec()
            spec["latch"]["beam_length"] = 8.0
            spec_path = Path(tmp) / "stiff.json"
            spec_path.write_text(json.dumps(spec), encoding="utf-8")
            out_dir = Path(tmp) / "artifacts"
            out = io.StringIO()
            with redirect_stdout(out):
                rc = main([str(spec_path), "--fix-latch", "--json", "--out-dir", str(out_dir)])
            self.assertEqual(rc, 0)
            summary = json.loads(out.getvalue())
            self.assertEqual(summary["latch"]["status"], "auto_fixed")
            self.assertEqual(summary["latch"]["beamLength"], 8.95)
            self.assertEqual(len(summary["outputs"]), 3)
            self.assertTrue(all(Path(p).exists() for p in summary["outputs"]))

    def test_cli_prints_fs_and_rejects_bad_requests(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            with redirect_stdout(out):
                rc = main([str(ROOT / "specs" / "raspberry-pi-pico.json"), "--out-dir", tmp, "--print-fs"])
            self.assertEqual(rc, 0)
            self.assertIn("defineFeature(", out.getvalue())
            file_path = Path(tmp) / "not_a_dir"
            file_path.write_text("x", encoding="utf-8")
            with redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit) as ctx:
                    main([str(ROOT / "specs" / "esp32-bme280.json"), "--out-dir", str(file_path)])
            self.assertEqual(ctx.exception.code, 2)
            self.assertIn("not a directory", err.getvalue())
        for argv in (["--json", "--print-fs", str(ROOT / "specs" / "esp32-bme280.json")], ["missing.json"], []):
            with redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as ctx:
                    main(argv)
            self.assertEqual(ctx.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
