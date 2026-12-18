"""Offline unit and consistency checks. No external accounts required."""
import ast
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "dags"), str(ROOT / "src")]
from ingestion import SOURCES, install_views, load
from wijzer_keys import FK, PK
from wijzer_publish import publish_all, verify
from wijzer_quality import check_categories, validate


def manifest(file, name):
    tree = ast.parse((ROOT / "dags" / file).read_text())
    return next(ast.literal_eval(n.value) for n in tree.body
                if isinstance(n, ast.Assign) and n.targets[0].id == name)


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.db = Mock()
        self.row = dict.fromkeys(SOURCES["contracten"]["columns"], "synthetic")

    def test_batch(self):
        self.db.query.return_value.result_rows = [(1,)]
        load(self.db, "contracten", [self.row])
        first = self.db.insert.call_args.args[1][0][0]
        load(self.db, "contracten", [self.row])
        self.assertNotEqual(first, self.db.insert.call_args.args[1][0][0])

    def test_reject_before_insert(self):
        for rows in ([], [{}], [dict(self.row, extra=1)], [dict(self.row, Type_contract=" ")]):
            with self.assertRaises(ValueError):
                load(self.db, "contracten", rows)
        self.db.insert.assert_not_called()

    def test_partial_insert(self):
        self.db.query.return_value.result_rows = [(0,)]
        with self.assertRaises(ValueError):
            load(self.db, "contracten", [self.row])

    def test_dimension_keys(self):
        for counts in [(0, 0, 0), (2, 1, 0), (2, 2, 1)]:
            self.db.query.return_value.result_rows = [counts]
            with self.assertRaises(ValueError):
                validate(self.db, "Dim_Medewerker", "Medewerker_ID")

    def test_intervals(self):
        rows = [(1, "Kort verzuim", 1, 7), (2, "Middellang verzuim", 8, 42),
                (3, "Lang verzuim", 43, 365), (4, "Extra lang verzuim", 366, None)]
        check_categories(rows)
        with self.assertRaises(ValueError):
            check_categories(rows[:-1])

    def test_incomplete_release(self):
        with self.assertRaises(ValueError):
            publish_all(self.db, list(PK)[:-1])
        self.db.command.assert_not_called()

    def test_checksum_difference(self):
        self.db.query.side_effect = [Mock(result_rows=[(1, 2, 3)]), Mock(result_rows=[(1, 2, 4)])]
        with self.assertRaises(ValueError):
            verify(self.db, "stage", "copy")

    def test_lineage(self):
        self.assertEqual(set(manifest("afas_raw_ready.py", "EXTRACTIONS")),
                         {"afas_" + k for k in SOURCES})
        self.assertEqual(set(manifest("raw_to_staging.py", "TABLES")),
                         {s["table"].split(".")[1] for s in SOURCES.values()})
        self.assertEqual(set(PK), set(manifest("staging_to_reporting.py", "TABLES")))
        install_views(self.db)
        names = [c.args[0].split("wijzer_staging.")[1].split()[0]
                 for c in self.db.command.call_args_list]
        self.assertCountEqual(names, PK)
        for child, _, parent in FK:
            self.assertIn(child, PK)
            self.assertIn(parent, PK)
