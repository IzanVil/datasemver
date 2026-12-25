"""Tests for the stored profile: the file that lets a comparison outlive its dataset.

The promise here is narrow and worth pinning exactly. A profile written today is read back
by a later version, and a comparison against one never touches the dataset behind it -- so
the tests that matter are the round trip, the comparison made with the old dataset deleted,
and every way a file that is not a readable profile is refused instead of half-understood.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from datasemver import analyze
from datasemver.core.models import Severity
from datasemver.core.profile import (
    PROFILE_SUFFIX,
    PROFILE_VERSION,
    ProfileError,
    is_profile,
    read_profile,
    write_profile,
)
from datasemver.formats.loader import default_profile_path, load_schema, schema_from_frame

# --- naming ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("customers.profile.json", True),
        ("customers.PROFILE.JSON", True),
        ("/data/a/b.profile.json", True),
        ("customers.json", False),
        ("customers.parquet", False),
        ("profile.json", False),
    ],
)
def test_only_the_double_suffix_names_a_profile(source, expected):
    """`.json` on its own is a dataset format, so the two must never be confused."""
    assert is_profile(source) is expected


def test_a_profile_defaults_to_sitting_beside_its_dataset(tmp_path):
    assert default_profile_path(tmp_path / "customers.parquet").name == f"customers{PROFILE_SUFFIX}"


def test_a_compound_extension_does_not_leak_into_the_profile_name(tmp_path):
    assert default_profile_path(tmp_path / "dump.csv.gz").name == f"dump{PROFILE_SUFFIX}"


def test_two_dated_versions_of_a_dataset_get_two_profiles(tmp_path):
    """The whole name is kept, not the part before the first dot.

    Dating a file is how dataset versions are usually told apart, and it is this tool's own
    case: a name that collapsed to `sales` had the second version overwrite the first's
    profile silently, which is the one failure a stored profile cannot afford.
    """
    first = default_profile_path(tmp_path / "sales.2024.csv")
    second = default_profile_path(tmp_path / "sales.2025.csv")

    assert first.name == f"sales.2024{PROFILE_SUFFIX}"
    assert second.name == f"sales.2025{PROFILE_SUFFIX}"
    assert first != second


def test_a_connection_password_never_reaches_the_profile_name():
    """A file name is not a place to keep a password, and it outlives the command.

    The profile's contents are redacted already. The name it is written under was not, so
    profiling a table wrote the credential to disk -- and into whatever tracks that directory.
    """
    path = default_profile_path("postgresql://reader:s3cret@warehouse:5432/analytics#customers")

    assert path == Path(f"customers{PROFILE_SUFFIX}")
    assert "s3cret" not in str(path)


def test_a_table_name_cannot_name_a_directory():
    """It comes from a database, where nothing stopped it holding a path separator."""
    path = default_profile_path("sqlite:///data.db#sales/2024")

    assert path.name == f"sales-2024{PROFILE_SUFFIX}"
    assert path.parent == Path()


def test_two_sheets_of_one_workbook_get_two_profiles(tmp_path):
    """A workbook holds several datasets, so the sheet is part of what is being profiled."""
    third = default_profile_path(tmp_path / "quarterly.xlsx#Q3")
    fourth = default_profile_path(tmp_path / "quarterly.xlsx#Q4")

    assert third.name == f"quarterly-Q3{PROFILE_SUFFIX}"
    assert fourth.name == f"quarterly-Q4{PROFILE_SUFFIX}"
    assert third.parent == tmp_path


def test_a_workbook_without_a_sheet_is_named_after_the_workbook(tmp_path):
    """Naming no sheet means the first one, which is the whole of a single-sheet export."""
    assert default_profile_path(tmp_path / "quarterly.xlsx").name == f"quarterly{PROFILE_SUFFIX}"


def test_a_name_with_no_known_suffix_is_kept_whole(tmp_path):
    """Nothing to strip is not a reason to guess: only a suffix this tool reads comes off."""
    assert default_profile_path(tmp_path / "customers").name == f"customers{PROFILE_SUFFIX}"


def test_a_database_url_naming_no_table_still_names_a_profile():
    """Reading it fails first, so naming it is never the error that reports the problem."""
    path = default_profile_path("postgresql://reader:s3cret@warehouse/analytics")

    assert path == Path(f"dataset{PROFILE_SUFFIX}")
    assert "s3cret" not in str(path)


# --- the round trip -------------------------------------------------------------------------


def test_a_profile_read_back_is_the_one_that_was_written(tmp_path, old_csv):
    original = load_schema(old_csv)

    restored = read_profile(write_profile(original, tmp_path / f"old{PROFILE_SUFFIX}"))

    assert restored == original


def test_a_profile_keeps_the_quantile_grid(tmp_path, old_csv):
    """The grid is what makes a stored profile enough to compare distributions against."""
    restored = read_profile(write_profile(load_schema(old_csv), tmp_path / f"o{PROFILE_SUFFIX}"))

    assert restored.columns["score"].quantiles


def test_a_profile_keeps_the_category_counts(tmp_path):
    """The fixtures have no categorical column -- every string in them is unique."""
    frame = pd.DataFrame({"plan": ["pro", "free", "pro", "free", "pro", "free"]})
    schema = schema_from_frame(frame, source="plans.csv")

    restored = read_profile(write_profile(schema, tmp_path / f"plans{PROFILE_SUFFIX}"))

    assert restored.columns["plan"].category_counts == {"pro": 3, "free": 3}


def test_a_profile_records_where_it_came_from(tmp_path, old_csv):
    """A report names the dataset, not the profile: the source is what the reader recognises."""
    restored = read_profile(write_profile(load_schema(old_csv), tmp_path / f"o{PROFILE_SUFFIX}"))

    assert restored.source == str(old_csv)


def test_writing_a_profile_creates_the_directory_it_goes_in(tmp_path, old_csv):
    destination = tmp_path / "nested" / "deeper" / f"old{PROFILE_SUFFIX}"

    assert write_profile(load_schema(old_csv), destination).exists()


def test_a_profile_says_which_format_it_is_in(tmp_path, old_csv):
    written = write_profile(load_schema(old_csv), tmp_path / f"old{PROFILE_SUFFIX}")
    payload = json.loads(written.read_text(encoding="utf-8"))

    assert payload["profile_version"] == PROFILE_VERSION
    assert payload["created_with"]


# --- comparing against one ---------------------------------------------------------------------


def test_a_comparison_against_a_profile_matches_the_one_against_the_dataset(
    tmp_path, old_csv, new_csv
):
    direct = analyze(old_csv, new_csv, current_version="1.0.0")
    stored = write_profile(load_schema(old_csv), tmp_path / f"old{PROFILE_SUFFIX}")

    from_profile = analyze(stored, new_csv, current_version="1.0.0")

    assert from_profile.bump is direct.bump
    assert from_profile.next_version == direct.next_version
    assert [item.rule for item in from_profile.classified] == [
        item.rule for item in direct.classified
    ]


def test_the_dataset_a_profile_describes_does_not_have_to_exist(tmp_path, old_csv, new_csv):
    """This is the point of the whole feature: the previous version is never fetched."""
    copied = tmp_path / "old.csv"
    copied.write_bytes(old_csv.read_bytes())
    stored = write_profile(load_schema(copied), tmp_path / f"old{PROFILE_SUFFIX}")
    copied.unlink()

    report = analyze(stored, new_csv, current_version="1.0.0")

    assert report.bump is Severity.MAJOR


def test_a_profile_works_on_either_side_of_a_comparison(tmp_path, old_csv, new_csv):
    old_stored = write_profile(load_schema(old_csv), tmp_path / f"old{PROFILE_SUFFIX}")
    new_stored = write_profile(load_schema(new_csv), tmp_path / f"new{PROFILE_SUFFIX}")

    report = analyze(old_stored, new_stored, current_version="1.0.0")

    assert report.bump is Severity.MAJOR


# --- refusing what is not a profile -------------------------------------------------------------


def test_a_missing_profile_is_reported_as_missing(tmp_path):
    with pytest.raises(FileNotFoundError, match="profile not found"):
        read_profile(tmp_path / f"absent{PROFILE_SUFFIX}")


def test_a_file_that_is_not_json_is_refused(tmp_path):
    broken = tmp_path / f"broken{PROFILE_SUFFIX}"
    broken.write_text("{not json", encoding="utf-8")

    with pytest.raises(ProfileError, match="not valid JSON"):
        read_profile(broken)


def test_json_that_is_not_an_object_is_refused(tmp_path):
    listed = tmp_path / f"listed{PROFILE_SUFFIX}"
    listed.write_text("[1, 2, 3]", encoding="utf-8")

    with pytest.raises(ProfileError, match="expected an object"):
        read_profile(listed)


def test_json_shaped_like_something_else_is_refused_by_name(tmp_path):
    wrong = tmp_path / f"wrong{PROFILE_SUFFIX}"
    wrong.write_text(json.dumps({"hello": "world"}), encoding="utf-8")

    with pytest.raises(ProfileError, match="not a readable profile"):
        read_profile(wrong)


def test_a_profile_from_a_later_version_is_refused_rather_than_guessed_at(tmp_path, old_csv):
    """Reading a newer format on a best-effort basis would silently compare the wrong thing."""
    written = write_profile(load_schema(old_csv), tmp_path / f"future{PROFILE_SUFFIX}")
    payload = json.loads(written.read_text(encoding="utf-8"))
    payload["profile_version"] = PROFILE_VERSION + 1
    written.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ProfileError, match="Upgrade to read it"):
        read_profile(written)


# --- the footer caveat, stored ---------------------------------------------------------------


def test_the_footer_caveat_survives_the_round_trip(tmp_path, old_parquet):
    """Written down and read back: the point of the field is that it outlives the command."""
    schema = load_schema(old_parquet, schema_only=True)
    destination = write_profile(schema, tmp_path / f"footer{PROFILE_SUFFIX}")

    assert read_profile(destination).schema_only is True


def test_an_ordinary_profile_round_trips_as_one(tmp_path, old_csv):
    assert (
        read_profile(
            write_profile(load_schema(old_csv), tmp_path / f"rows{PROFILE_SUFFIX}")
        ).schema_only
        is False
    )


def test_a_profile_written_before_the_field_existed_is_still_readable(tmp_path, old_csv):
    """Adding an optional field does not bump `PROFILE_VERSION`, so this has to hold.

    A reader that ignored the new field still reads the file correctly, which is the rule
    stated where the constant is defined -- and the same precedent `engine` set.
    """
    destination = write_profile(load_schema(old_csv), tmp_path / f"old{PROFILE_SUFFIX}")
    payload = json.loads(destination.read_text(encoding="utf-8"))
    del payload["dataset"]["schema_only"]
    assert payload["profile_version"] == PROFILE_VERSION
    destination.write_text(json.dumps(payload), encoding="utf-8")

    assert read_profile(destination).schema_only is False


@pytest.mark.parametrize("engine", ["pandas", "duckdb", "duckdb-sketch"])
def test_a_profile_holds_no_value_of_a_column_that_identifies(tmp_path, engine):
    """A profile is meant to be committed, and it carried the first value of every column.

    That was the mode, kept for every column and read by nothing. On a column where nearly
    every value is distinct -- an email, a password, an id -- the mode is just one of its
    values, and it went into the repository with the profile. The category counts were
    already kept only for columns whose values repeat; the mode now follows the same rule.
    """
    if engine != "pandas":
        pytest.importorskip("duckdb")
    source = tmp_path / "users.csv"
    source.write_text(
        "email,password,plan\n"
        "a@example.com,hunter2,free\n"
        "b@example.com,s3cret!,free\n"
        "c@example.com,qwerty,pro\n"
        "d@example.com,letmein,free\n",
        encoding="utf-8",
    )

    text = json.dumps(load_schema(source, engine=engine).model_dump(mode="json"))

    for secret in ("example.com", "hunter2", "s3cret!", "qwerty", "letmein"):
        assert secret not in text, secret
    assert "free" in text  # a category is still a category


def _tampered_profile(tmp_path, tamper):
    frame = pd.DataFrame({"age": [30, 41, 25, 38, 52, 47], "plan": ["pro", "free"] * 3})
    path = tmp_path / f"orders{PROFILE_SUFFIX}"
    write_profile(schema_from_frame(frame, "orders.csv"), path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    tamper(
        payload["dataset"],
        payload["dataset"]["columns"]["age"],
        payload["dataset"]["columns"]["plan"],
    )
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _set(target, key, value):
    target[key] = value


@pytest.mark.parametrize(
    ("tamper", "problem"),
    [
        (lambda data, age, plan: _set(data, "row_count", -5), "row_count"),
        (lambda data, age, plan: _set(age, "row_count", -1), "row_count"),
        (lambda data, age, plan: _set(age, "null_ratio", 7.5), "null_ratio"),
        (lambda data, age, plan: _set(age, "null_ratio", float("nan")), "null_ratio"),
        (lambda data, age, plan: _set(age, "cardinality", -2), "cardinality"),
        (lambda data, age, plan: _set(age, "cardinality", 99), "cardinality"),
        (lambda data, age, plan: _set(age, "mean", float("nan")), "mean"),
        (lambda data, age, plan: _set(age, "maximum", float("inf")), "maximum"),
        (lambda data, age, plan: _set(age, "std", -1.0), "std"),
        (lambda data, age, plan: _set(age, "minimum", 100.0), "minimum"),
        (lambda data, age, plan: _set(age, "quantiles", [30.0]), "quantiles"),
        (lambda data, age, plan: _set(age, "quantiles", [float("inf")] * 11), "quantiles"),
        (
            lambda data, age, plan: _set(plan, "category_counts", {"pro": -3, "free": 3}),
            "category_counts",
        ),
        (lambda data, age, plan: _set(age, "dtype", "complex128"), "dtype"),
    ],
)
def test_a_profile_holding_values_no_dataset_could_have_is_refused(tmp_path, tamper, problem):
    path = _tampered_profile(tmp_path, tamper)

    with pytest.raises(ProfileError, match=rf"orders.*{problem}"):
        read_profile(path)


def test_an_untampered_profile_passes_the_checks(tmp_path):
    path = _tampered_profile(tmp_path, lambda data, age, plan: None)

    assert read_profile(path).row_count == 6


def test_a_footer_profile_may_record_an_arrow_type_as_written(tmp_path):
    def footer(data, age, plan):
        data["schema_only"] = True
        age["dtype"] = "decimal128(10, 2)"
        age["quantiles"] = None

    assert (
        read_profile(_tampered_profile(tmp_path, footer)).columns["age"].dtype
        == "decimal128(10, 2)"
    )
