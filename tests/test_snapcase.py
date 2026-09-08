import copy
import csv
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fs_codegen import generate_fs, verify_feature_script
from onshape_csv import export_variables_csv, variable_rows
from snap_spec import SpecError, load_spec, resolve_spec, safe_name


class SnapCoreTests(unittest.TestCase):
    def test_sample_dimensions(self):
        resolved = resolve_spec(load_spec(ROOT / "specs" / "esp32-bme280.json"))
        d = resolved["dimensions"]
        self.assertAlmostEqual(d["outerLength"], 70.0)
        self.assertAlmostEqual(d["outerWidth"], 38.5)
        self.assertAlmostEqual(d["totalHeight"], 27.2)
        self.assertEqual(len(resolved["vents"]["slots"]), 9)
        self.assertTrue(verify_feature_script(generate_fs(resolved)))

    def test_csv_has_variables(self):
        resolved = resolve_spec(load_spec(ROOT / "specs" / "esp32-bme280.json"))
        rows = list(csv.DictReader(io.StringIO(export_variables_csv(resolved))))
        self.assertEqual(len(rows), 26)


if __name__ == "__main__":
    unittest.main()
