"""Primitive-array schema and row conversion regressions."""

import json
import sqlite3
import unittest

from json2sql.converter import JSONToSQLConverter
from json2sql.dialects import Dialect


class PrimitiveInference(unittest.TestCase):
    def test_schema_and_conversion_match(self):
        for dialect, integer, real, string, boolean in (
            (Dialect.POSTGRES, "INTEGER", "DOUBLE PRECISION", "TEXT", "BOOLEAN"),
            (Dialect.MYSQL, "INT", "DOUBLE", "VARCHAR(255)", "TINYINT(1)"),
            (Dialect.SQLITE, "INTEGER", "REAL", "TEXT", "INTEGER"),
        ):
            for values, expected in (
                ([1, 2], integer),
                ([None, 42], integer),
                ([42, None], integer),
                ([None, 1.5], real),
                ([None, "hello"], string),
                ([None, True], boolean),
                ([1, "hello"], "TEXT"),
                (["hello", 1], "TEXT"),
                ([1, 1.5], "TEXT"),
                ([None, None], "TEXT"),
            ):
                with self.subTest(dialect=dialect, values=values):
                    converter = JSONToSQLConverter(dialect=dialect)
                    data = json.dumps(values)
                    schema = converter.generate_schema(data)
                    self.assertEqual(schema, converter.convert(data).split("\n\n")[0])
                    self.assertIn(f" {expected}\n", schema)

    def test_sqlite_roundtrip(self):
        for values, expected in (
            ([None, 42], [(None,), (42,)]),
            ([1, 1.5], [("1",), ("1.5",)]),
            ([1, "hello"], [("1",), ("hello",)]),
            (["hello", 1], [("hello",), ("1",)]),
        ):
            with self.subTest(values=values), sqlite3.connect(":memory:") as db:
                result = JSONToSQLConverter(dialect=Dialect.SQLITE).convert(json.dumps(values))
                db.executescript(result)
                self.assertEqual(db.execute("SELECT value FROM data").fetchall(), expected)


if __name__ == "__main__":
    unittest.main()
