import json
from collections.abc import Callable
from pathlib import Path

import pytest

from hotel_booking.importer.config import load_config
from hotel_booking.importer.exceptions import DataSourceError, RecordValidationError
from hotel_booking.importer.exporters import export_json
from hotel_booking.importer.main import main as importer_main
from hotel_booking.importer.services import run_import

CSV = """room_number,room_type,price,status,client
101,single,1200,free,
102,single,1150,booked,Olena
103,single,abc,free,
301,suite,4200,booked,Iryna
"""

pytestmark = pytest.mark.integration


def test_tolerant_import_exports_only_valid_records(make_config: Callable[..., Path]) -> None:
    config = load_config(make_config(CSV))
    stats = run_import(config)
    assert (stats.total, stats.valid, stats.invalid) == (4, 3, 1)
    exported = json.loads(config.output_path.read_text(encoding="utf-8"))
    assert [r["room_number"] for r in exported] == [101, 102, 301]
    errors = json.loads(config.errors_path.read_text(encoding="utf-8"))
    assert errors == [{"line": 4, "field": "price", "reason": "not a number"}]


def test_strict_import_stops_and_keeps_previous_output(make_config: Callable[..., Path]) -> None:
    config = load_config(make_config(CSV, skip_invalid=False))
    export_json(config.output_path, [{"room_number": 1}])
    with pytest.raises(RecordValidationError):
        run_import(config)
    assert json.loads(config.output_path.read_text(encoding="utf-8")) == [{"room_number": 1}]


def test_missing_input_file_raises_data_source_error(make_config: Callable[..., Path]) -> None:
    config = load_config(make_config(CSV))
    config.input_path.unlink()
    with pytest.raises(DataSourceError):
        run_import(config)


def test_wrong_header_is_reported(make_config: Callable[..., Path]) -> None:
    with pytest.raises(DataSourceError, match="header"):
        run_import(load_config(make_config("a,b\n1,2\n")))


def test_cli_exit_codes(make_config: Callable[..., Path], tmp_path: Path,
                        capsys: pytest.CaptureFixture[str]) -> None:
    cfg = make_config(CSV)
    assert importer_main(["--config", str(cfg)]) == 0
    assert "valid: 3" in capsys.readouterr().out
    assert importer_main(["--config", str(cfg), "--strict"]) == 1
    assert importer_main(["--config", str(tmp_path / "none.yaml")]) == 2
    cfg.write_text(cfg.read_text(encoding="utf-8").replace("rooms.csv", "missing.csv"),
                   encoding="utf-8")
    assert importer_main(["--config", str(cfg)]) == 3
