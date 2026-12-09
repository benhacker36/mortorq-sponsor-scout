import csv
import os
import tempfile

import pytest

from sponsor_scout.loader import load_sponsors, EmptySponsorFileError


def _write_csv(rows, fieldnames):
    fd, path = tempfile.mkstemp(suffix=".csv")
    with os.fdopen(fd, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return path


FIELDNAMES = [
    "name", "industry", "city", "distance_tier", "employee_count",
    "prior_frc_or_stem_support", "existing_relationship", "notes",
]


def test_loads_well_formed_rows():
    path = _write_csv([
        {"name": "Acme Corp", "industry": "aerospace", "city": "LA",
         "distance_tier": "local", "employee_count": "100",
         "prior_frc_or_stem_support": "true", "existing_relationship": "false",
         "notes": ""},
    ], FIELDNAMES)
    sponsors = load_sponsors(path)
    assert len(sponsors) == 1
    assert sponsors[0].name == "Acme Corp"
    assert sponsors[0].employee_count == 100
    assert sponsors[0].prior_frc_or_stem_support is True
    os.remove(path)


def test_row_missing_name_is_skipped_not_crashed():
    path = _write_csv([
        {"name": "", "industry": "aerospace", "city": "LA",
         "distance_tier": "local", "employee_count": "100",
         "prior_frc_or_stem_support": "true", "existing_relationship": "false",
         "notes": "no name, bad row"},
        {"name": "Valid Co", "industry": "software", "city": "LA",
         "distance_tier": "local", "employee_count": "50",
         "prior_frc_or_stem_support": "false", "existing_relationship": "false",
         "notes": ""},
    ], FIELDNAMES)
    sponsors = load_sponsors(path)
    assert len(sponsors) == 1
    assert sponsors[0].name == "Valid Co"
    os.remove(path)


def test_malformed_employee_count_becomes_missing_not_crash():
    path = _write_csv([
        {"name": "Weird Co", "industry": "aerospace", "city": "LA",
         "distance_tier": "local", "employee_count": "a lot of people",
         "prior_frc_or_stem_support": "true", "existing_relationship": "false",
         "notes": ""},
    ], FIELDNAMES)
    sponsors = load_sponsors(path)
    assert sponsors[0].employee_count is None
    assert "employee_count" in sponsors[0].missing_fields
    os.remove(path)


def test_empty_file_raises_clear_error():
    path = _write_csv([], FIELDNAMES)
    with pytest.raises(EmptySponsorFileError):
        load_sponsors(path)
    os.remove(path)


def test_file_with_only_nameless_rows_raises_error():
    path = _write_csv([
        {"name": "", "industry": "aerospace"},
    ], FIELDNAMES)
    with pytest.raises(EmptySponsorFileError):
        load_sponsors(path)
    os.remove(path)


def test_duplicate_names_are_merged_keeping_fuller_row():
    path = _write_csv([
        {"name": "Dup Co", "industry": "aerospace", "city": "",
         "distance_tier": "", "employee_count": "", "prior_frc_or_stem_support": "",
         "existing_relationship": "", "notes": "first entry, sparse"},
        {"name": "Dup Co", "industry": "aerospace", "city": "LA",
         "distance_tier": "local", "employee_count": "50",
         "prior_frc_or_stem_support": "true", "existing_relationship": "true",
         "notes": "second entry, fuller"},
    ], FIELDNAMES)
    sponsors = load_sponsors(path)
    assert len(sponsors) == 1
    assert sponsors[0].employee_count == 50  # kept the fuller row
    os.remove(path)


def test_missing_input_file_raises_file_not_found():
    with pytest.raises(FileNotFoundError):
        load_sponsors("/tmp/does_not_exist_12345.csv")
