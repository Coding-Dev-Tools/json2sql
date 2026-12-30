import json
import sqlite3

import pytest
from typer.testing import CliRunner

from json2sql.cli import app
from json2sql.converter import JSONToSQLConverter
from json2sql.dialects import Dialect


@pytest.mark.parametrize(
    "records",
    [
        [{"id": 1, "meta": {"city": "NYC"}}, {"id": 2, "meta": "legacy"}],
        [{"id": 2, "meta": "legacy"}, {"id": 1, "meta": {"city": "NYC"}}],
        [{"id": 1, "meta": {"city": "NYC"}}, {"id": 2, "meta": "legacy"}, {"id": 3}],
        [{"id": 2, "meta": "legacy"}, {"id": 1, "meta": {"city": "NYC"}}, {"id": 3}],
    ],
)
def test_mixed_scalar_object_alignment(records):
    conv = JSONToSQLConverter(dialect=Dialect.SQLITE, flatten=True)
    data = json.dumps(records)
    with sqlite3.connect(":memory:") as conn:
        conn.executescript(conv.convert(data))
        rows = conn.execute("SELECT id, meta, meta_city FROM data ORDER BY id").fetchall()
    expected = [(1, None, "NYC"), (2, "legacy", None)]
    if len(records) == 3:
        expected.append((3, None, None))
    assert rows == expected


@pytest.mark.parametrize(
    "records",
    [
        [{"a_b": "flat", "a": {"b": "nested"}}],
        [{"a": {"b": "nested"}, "a_b": "flat"}],
        [{"a_b": "flat"}, {"a": {"b": "nested"}}],
        [{"a": {"b": "nested"}}, {"a_b": "flat"}],
        [{"a_b": {"c": "one"}, "a": {"b_c": "two"}}],
        [{"a": {"b_c": "two"}, "a_b": {"c": "one"}}],
        [{"a_b": {"c": "one"}}, {"a": {"b_c": "two"}}],
        [{"a": {"b_c": "two"}}, {"a_b": {"c": "one"}}],
    ],
)
@pytest.mark.parametrize("schema_only", [True, False])
def test_path_collision_rejected(records, schema_only):
    conv = JSONToSQLConverter(dialect=Dialect.SQLITE, flatten=True)
    with pytest.raises(ValueError, match="Flattened column collision"):
        (conv.generate_schema if schema_only else conv.convert)(json.dumps(records))


def test_mixed_child_array_and_scalar():
    conv = JSONToSQLConverter(dialect=Dialect.SQLITE, flatten=True)
    records = [{"id": 1, "items": [{"name": "child"}]}, {"id": 2, "items": "legacy"}]
    with sqlite3.connect(":memory:") as conn:
        conn.executescript(conv.convert(json.dumps(records)))
        assert conn.execute("SELECT id,items FROM data ORDER BY id").fetchall() == [(1, None), (2, "legacy")]
        assert conn.execute("SELECT data_id,name FROM data_items").fetchall() == [(1, "child")]


@pytest.mark.parametrize("schema_only", [True, False])
def test_cli_collision_preserves_output(tmp_path, schema_only):
    inp = tmp_path / "input.json"
    out = tmp_path / "output.sql"
    inp.write_text('{"a_b":"flat","a":{"b":"nested"}}', encoding="utf-8")
    out.write_text("existing", encoding="utf-8")
    args = ["convert", str(inp), "--flatten", "--dialect", "sqlite", "--output", str(out)]
    if schema_only:
        args.append("--schema-only")
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 1
    assert "Flattened column collision" in result.output
    assert out.read_text(encoding="utf-8") == "existing"
