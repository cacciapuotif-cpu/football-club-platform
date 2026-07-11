from __future__ import annotations

import pytest

from app.importers.generic_csv import GenericCsvLoadImporter


def test_generic_csv_adapter_maps_yaml_to_canonical_load(tmp_path):
    mapping = tmp_path / "mapping.yaml"
    mapping.write_text(
        """source: vest_csv
columns:
  source_player_name: athlete
  source_player_yob: yob
  date: date
  duration_min: minutes
  session_type: kind
  external_session_id: source_session
  total_distance_m: distance
  hid_m: hid
  sprint_count: sprints
defaults:
  session_type: training
metrics_extra:
  device: device
""",
        encoding="utf-8",
    )
    csv_path = tmp_path / "load.csv"
    csv_path.write_text(
        "athlete,yob,date,minutes,kind,source_session,distance,hid,sprints,device\n"
        "Mario Rossi,2010,2026-06-01,75,Training,csv-1,8123.5,420,11,Vest A\n",
        encoding="utf-8",
    )

    records = list(GenericCsvLoadImporter(mapping).parse(csv_path))

    assert len(records) == 1
    record = records[0]
    assert record.source == "vest_csv"
    assert record.source_player_name == "Mario Rossi"
    assert record.source_player_key == "mario rossi|yob:2010"
    assert record.session_type == "training"
    assert record.duration_min == 75
    assert record.total_distance_m == 8123.5
    assert record.metrics_extra == {"device": "Vest A"}


def test_generic_csv_adapter_rejects_implausible_physical_ranges(tmp_path):
    mapping = tmp_path / "mapping.yaml"
    mapping.write_text(
        """source: vest_csv
columns:
  source_player_name: athlete
  date: date
  duration_min: minutes
  total_distance_m: distance
""",
        encoding="utf-8",
    )
    csv_path = tmp_path / "load.csv"
    csv_path.write_text(
        "athlete,date,minutes,distance\n"
        "Mario Rossi,2026-06-01,75,40000\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="total_distance_m"):
        list(GenericCsvLoadImporter(mapping).parse(csv_path))
