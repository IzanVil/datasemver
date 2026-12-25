import gzip as _gzip

import pandas as pd
import pytest

from datasemver import analyze
from datasemver.core.differ import diff_schemas
from datasemver.core.models import Severity
from datasemver.formats.loader import (
    DELIMITER_ENV_VAR,
    DatasetReadError,
    UnsupportedFormatError,
    csv_delimiter,
    dataset_suffix,
    detect_delimiter,
    load_feather,
    load_frame,
    load_parquet,
    load_schema,
)
from datasemver.formats.utils import canonical_dtype, infer_types


def test_load_csv_columns_and_types(old_csv):
    frame = load_frame(old_csv)

    assert list(frame.columns) == [
        "id",
        "name",
        "email",
        "phone",
        "age",
        "score",
        "legacy_code",
    ]
    assert canonical_dtype(frame["id"]) == "int64"
    assert canonical_dtype(frame["score"]) == "float64"
    assert canonical_dtype(frame["name"]) == "string"


def test_load_json_array_flattens_nested_objects(old_json):
    frame = load_frame(old_json)

    assert "user.name" in frame.columns
    assert "user.city" in frame.columns
    assert len(frame) == 4


def test_load_json_lines(new_json):
    frame = load_frame(new_json)

    assert len(frame) == 5
    assert frame["plan"].tolist() == ["pro", "free", "pro", "free", "pro"]


def test_schema_profiles_nulls_and_cardinality(old_csv):
    schema = load_schema(old_csv)

    assert schema.row_count == 8
    assert schema.columns["email"].null_ratio == pytest.approx(0.25)
    assert schema.columns["email"].cardinality == 6
    assert schema.columns["score"].mean == pytest.approx(72.46875)


def test_boolean_and_datetime_inference():
    frame = pd.DataFrame(
        {
            "flag": ["true", "false", "true"],
            "created_at": ["2024-01-01", "2024-02-15", "2024-03-30"],
            "label": ["a", "b", "c"],
        }
    )

    inferred = infer_types(frame)

    assert canonical_dtype(inferred["flag"]) == "bool"
    assert canonical_dtype(inferred["created_at"]) == "datetime64"
    assert canonical_dtype(inferred["label"]) == "string"


def test_numeric_strings_are_not_parsed_as_dates():
    frame = pd.DataFrame({"code": ["001", "002", "003"]})

    assert canonical_dtype(infer_types(frame)["code"]) == "int64"


def test_load_parquet_columns_and_types(old_parquet):
    frame = load_parquet(old_parquet)

    assert list(frame.columns) == [
        "id",
        "name",
        "email",
        "phone",
        "age",
        "score",
        "legacy_code",
    ]
    assert canonical_dtype(frame["phone"]) == "int64"
    assert canonical_dtype(frame["score"]) == "float64"
    assert canonical_dtype(frame["legacy_code"]) == "string"


def test_parquet_is_loaded_through_the_shared_entry_point(new_parquet):
    frame = load_frame(new_parquet)

    assert len(frame) == 10
    assert canonical_dtype(frame["phone"]) == "string"


def test_parquet_schema_matches_the_csv_profile(old_csv, old_parquet):
    from_csv = load_schema(old_csv)
    from_parquet = load_schema(old_parquet)

    assert from_parquet.row_count == from_csv.row_count
    assert from_parquet.column_names == from_csv.column_names
    for name, stats in from_parquet.columns.items():
        assert stats.dtype == from_csv.columns[name].dtype
        assert stats.null_ratio == from_csv.columns[name].null_ratio
        assert stats.cardinality == from_csv.columns[name].cardinality


def test_parquet_and_csv_produce_the_same_changes(old_csv, new_csv, old_parquet, new_parquet):
    from_csv = diff_schemas(load_schema(old_csv), load_schema(new_csv))
    from_parquet = diff_schemas(load_schema(old_parquet), load_schema(new_parquet))

    assert [change.description for change in from_parquet.changes] == [
        change.description for change in from_csv.changes
    ]


def test_parquet_schema_is_authoritative(tmp_path):
    path = tmp_path / "codes.parquet"
    pd.DataFrame({"zip_code": pd.Series(["08001", "28004"], dtype="string")}).to_parquet(path)

    assert canonical_dtype(load_frame(path)["zip_code"]) == "string"


def test_parquet_struct_columns_are_flattened(tmp_path):
    path = tmp_path / "nested.parquet"
    frame = pd.DataFrame(
        {
            "id": [1, 2],
            "user": [{"name": "ana", "city": "Madrid"}, {"name": "bruno", "city": "Sevilla"}],
        }
    )
    frame.to_parquet(path)

    loaded = load_frame(path)

    assert sorted(loaded.columns) == ["id", "user.city", "user.name"]
    assert loaded["user.name"].tolist() == ["ana", "bruno"]


def test_pq_extension_is_recognised(tmp_path, old_parquet):
    path = tmp_path / "dataset.pq"
    path.write_bytes(old_parquet.read_bytes())

    assert len(load_frame(path)) == 8


def test_a_first_row_longer_than_the_header_is_refused_not_shifted(tmp_path):
    """One value too many on the first row made pandas read the first column as an index.

    Every column then moved one place to the left, on every row, the well-formed ones too:
    `id` held the amounts and `amount` held `EXTRA`, and the comparison reported the type
    change and the 900% shift that made up. The same value on any later row was already an
    error, so the first row is now refused the same way.
    """
    path = tmp_path / "orders.csv"
    path.write_text("id,amount\n1,10,EXTRA\n2,20\n", encoding="utf-8")

    with pytest.raises(
        DatasetReadError, match=r"orders\.csv has more fields in its first row than its header"
    ):
        load_frame(path)


def test_a_delimiter_ending_every_line_is_not_read_as_an_index(tmp_path):
    """A trailing delimiter on every row is a common export style, and it shifted the same way."""
    path = tmp_path / "orders.csv"
    path.write_text("id,amount\n1,10,\n2,20,\n", encoding="utf-8")

    frame = load_frame(path)

    assert frame.to_dict("list") == {"id": [1, 2], "amount": [10, 20]}


def test_a_json_array_column_is_profiled_as_text(tmp_path):
    """A list field is ordinary JSON, and profiling one used to raise rather than answer.

    Every statistic here needs a hashable value, and `nunique` refuses a list with
    `TypeError: unhashable type`, which reached the command line as a traceback on a file
    nobody would call malformed. Read as text, the column still says how many distinct values
    it holds and how they are balanced, which is what a comparison is about to compare.
    """
    path = tmp_path / "posts.json"
    path.write_text(
        '[{"id": 1, "tags": ["a", "b"]}, {"id": 2, "tags": ["c"]}, {"id": 3, "tags": ["a", "b"]}]',
        encoding="utf-8",
    )

    tags = load_schema(path).columns["tags"]

    assert tags.dtype == "string"
    assert tags.cardinality == 2
    assert tags.null_ratio == 0.0


@pytest.mark.parametrize(
    "values",
    [
        ["true", "[1, 2]", "false", "[1, 2]"],
        ['"a"', '["a"]', '"b"', "null"],
        ["1", "2", "[3]", "[[4], 5]"],
    ],
    ids=["after-a-boolean", "after-text", "after-numbers"],
)
def test_a_json_column_where_a_list_comes_later_is_profiled_as_text(tmp_path, values):
    """JSON does not keep a column to one type, so the first value cannot speak for the rest.

    Deciding from the first value let a column that opened with `true` reach `nunique`
    holding a list further down, and the profile failed with `unhashable type: 'list'`.
    """
    path = tmp_path / "mixed.json"
    rows = ", ".join(f'{{"id": {i}, "p": {value}}}' for i, value in enumerate(values))
    path.write_text(f"[{rows}]", encoding="utf-8")

    p = load_schema(path).columns["p"]

    assert p.dtype == "string"
    non_null = [value for value in values if value != "null"]
    assert p.cardinality == len(set(non_null))


def test_a_dataset_with_a_mixed_list_column_can_be_compared(tmp_path):
    """End to end, the way it failed: the command, not one statistic."""
    old = tmp_path / "old.json"
    new = tmp_path / "new.json"
    old.write_text('[{"id": 1, "p": true}, {"id": 2, "p": false}]', encoding="utf-8")
    new.write_text('[{"id": 1, "p": true}, {"id": 2, "p": [1, 2]}]', encoding="utf-8")

    report = analyze(old, new)

    assert report.bump is not None


@pytest.mark.parametrize("suffix", [".parquet", ".feather"])
def test_an_arrow_list_column_is_profiled_as_text(tmp_path, suffix):
    """The same column read from Arrow arrives as a numpy array, which `hash` refuses too."""
    path = tmp_path / f"posts{suffix}"
    frame = pd.DataFrame({"id": [1, 2, 3], "tags": [["a", "b"], ["c"], ["a", "b"]]})
    frame.to_parquet(path) if suffix == ".parquet" else frame.to_feather(path)

    tags = load_schema(path).columns["tags"]

    assert tags.dtype == "string"
    assert tags.cardinality == 2


def test_a_dataset_with_an_array_column_can_be_compared(tmp_path):
    """End to end, because what this broke was the command rather than one statistic."""
    old = tmp_path / "old.json"
    new = tmp_path / "new.json"
    old.write_text('[{"id": 1, "tags": ["a"]}, {"id": 2, "tags": ["b"]}]', encoding="utf-8")
    new.write_text(
        '[{"id": 1, "tags": ["a"]}, {"id": 2, "tags": ["b"]}, {"id": 3, "tags": ["c"]}]',
        encoding="utf-8",
    )

    report = analyze(old, new, current_version="1.0.0")

    assert report.bump is Severity.MINOR
    assert report.diff.new.columns["tags"].cardinality == 3


def test_feather_is_loaded_through_the_shared_entry_point(old_csv, tmp_path):
    path = tmp_path / "customers.feather"
    load_frame(old_csv).to_feather(path)

    frame = load_frame(path)

    assert list(frame.columns) == [
        "id",
        "name",
        "email",
        "phone",
        "age",
        "score",
        "legacy_code",
    ]
    assert len(frame) == 8


def test_arrow_extension_is_recognised(old_csv, tmp_path):
    """The same bytes under the name Arrow's own tooling writes them with."""
    path = tmp_path / "customers.arrow"
    load_frame(old_csv).to_feather(path)

    assert len(load_frame(path)) == 8


def test_feather_schema_is_authoritative(tmp_path):
    """Arrow states the type, so inferring it again would lose the leading zero."""
    path = tmp_path / "codes.feather"
    pd.DataFrame({"zip_code": pd.Series(["08001", "28004"], dtype="string")}).to_feather(path)

    frame = load_frame(path)

    assert canonical_dtype(frame["zip_code"]) == "string"
    assert frame["zip_code"].tolist() == ["08001", "28004"]


def test_feather_and_the_csv_of_the_same_data_compare_as_unchanged(old_csv, tmp_path):
    """Changing the container is not changing the dataset, and a bump would say it was."""
    path = tmp_path / "old.feather"
    load_frame(old_csv).to_feather(path)

    diff = diff_schemas(load_schema(old_csv), load_schema(path))

    assert diff.changes == []


def test_feather_struct_columns_are_flattened(tmp_path):
    path = tmp_path / "nested.feather"
    pd.DataFrame(
        {
            "id": [1, 2],
            "user": [{"name": "ana", "city": "Madrid"}, {"name": "bruno", "city": "Sevilla"}],
        }
    ).to_feather(path)

    loaded = load_frame(path)

    assert sorted(loaded.columns) == ["id", "user.city", "user.name"]
    assert loaded["user.name"].tolist() == ["ana", "bruno"]


def test_corrupt_feather_file(tmp_path):
    path = tmp_path / "broken.feather"
    path.write_bytes(b"this is not a feather file")

    with pytest.raises(DatasetReadError):
        load_frame(path)


def test_missing_feather_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_feather(tmp_path / "absent.feather")


def test_feather_without_pyarrow_explains_itself(tmp_path, monkeypatch):
    path = tmp_path / "data.feather"
    pd.DataFrame({"id": [1]}).to_feather(path)

    def raise_import_error(*args, **kwargs):
        raise ImportError("no pyarrow")

    monkeypatch.setattr(pd, "read_feather", raise_import_error)

    with pytest.raises(DatasetReadError, match="pyarrow"):
        load_feather(path)


def test_corrupt_parquet_file(tmp_path):
    path = tmp_path / "broken.parquet"
    path.write_bytes(b"this is not a parquet file")

    with pytest.raises(DatasetReadError):
        load_frame(path)


def test_missing_parquet_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_parquet(tmp_path / "absent.parquet")


def test_unsupported_extension(tmp_path):
    path = tmp_path / "data.avro"
    path.write_text("noop", encoding="utf-8")

    with pytest.raises(UnsupportedFormatError):
        load_frame(path)


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_frame(tmp_path / "absent.csv")


def test_tab_separated_file(tmp_path):
    path = tmp_path / "data.tsv"
    path.write_text("id\tname\tscore\n1\tana\t10.5\n2\tbruno\t11.0\n", encoding="utf-8")

    frame = load_frame(path)

    assert list(frame.columns) == ["id", "name", "score"]
    assert canonical_dtype(frame["score"]) == "float64"


def test_semicolon_delimiter_is_detected(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("id;name\n1;ana\n2;bruno\n", encoding="utf-8")

    frame = load_frame(path)

    assert list(frame.columns) == ["id", "name"]
    assert frame["name"].tolist() == ["ana", "bruno"]


def test_pipe_delimiter_is_detected(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("id|name|score\n1|ana|10\n2|bruno|11\n", encoding="utf-8")

    assert list(load_frame(path).columns) == ["id", "name", "score"]


def test_tab_delimiter_inside_a_csv_extension(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("id\tname\n1\tana\n2\tbruno\n", encoding="utf-8")

    assert list(load_frame(path).columns) == ["id", "name"]


def test_delimiters_inside_quoted_values_do_not_win(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text(
        'id,name\n1,"Ruiz; Ana"\n2,"Diaz; Bruno"\n',
        encoding="utf-8",
    )

    frame = load_frame(path)

    assert list(frame.columns) == ["id", "name"]
    assert frame["name"].tolist() == ["Ruiz; Ana", "Diaz; Bruno"]


def test_a_single_column_file_falls_back_to_the_comma(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("id\n1\n2\n", encoding="utf-8")

    assert list(load_frame(path).columns) == ["id"]


def test_an_inconsistent_candidate_is_ignored(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("id;name\n1;ana;extra\n2;bruno\n", encoding="utf-8")

    assert detect_delimiter(path) == ","


def test_delimiter_detection_of_an_empty_file(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("", encoding="utf-8")

    assert detect_delimiter(path) == ","


def test_the_comma_wins_a_tie(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("a,b;c\n1,2;3\n", encoding="utf-8")

    assert detect_delimiter(path) == ","


def test_tsv_extension_forces_the_tab(tmp_path):
    path = tmp_path / "data.tsv"
    path.write_text("id,with,commas\tname\n1,2,3\tana\n", encoding="utf-8")

    assert list(load_frame(path).columns) == ["id,with,commas", "name"]


def test_the_environment_overrides_the_detected_delimiter(tmp_path, monkeypatch):
    path = tmp_path / "data.csv"
    path.write_text("id;name\n1;ana\n2;bruno\n", encoding="utf-8")
    monkeypatch.setenv(DELIMITER_ENV_VAR, ",")

    assert list(load_frame(path).columns) == ["id;name"]


def test_the_environment_overrides_the_tab_forced_by_a_tsv(tmp_path, monkeypatch):
    path = tmp_path / "data.tsv"
    path.write_text("id;name\n1;ana\n", encoding="utf-8")
    monkeypatch.setenv(DELIMITER_ENV_VAR, ";")

    assert list(load_frame(path).columns) == ["id", "name"]


def test_a_tab_override_is_written_as_an_escape(tmp_path, monkeypatch):
    path = tmp_path / "data.csv"
    path.write_text("id,with,commas\tname\n1,2,3\tana\n", encoding="utf-8")
    monkeypatch.setenv(DELIMITER_ENV_VAR, "\\t")

    assert list(load_frame(path).columns) == ["id,with,commas", "name"]


def test_an_empty_override_means_unset(tmp_path, monkeypatch):
    path = tmp_path / "data.csv"
    path.write_text("id;name\n1;ana\n", encoding="utf-8")
    monkeypatch.setenv(DELIMITER_ENV_VAR, "")

    assert csv_delimiter(path) == ";"


def test_an_override_of_several_characters_is_rejected(tmp_path, monkeypatch):
    path = tmp_path / "data.csv"
    path.write_text("id,name\n1,ana\n", encoding="utf-8")
    monkeypatch.setenv(DELIMITER_ENV_VAR, "::")

    with pytest.raises(DatasetReadError, match=DELIMITER_ENV_VAR):
        load_frame(path)


def test_duplicate_headers_are_disambiguated(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("id,score,score\n1,10,20\n2,11,21\n", encoding="utf-8")

    schema = load_schema(path)

    assert schema.column_names == ["id", "score", "score.1"]
    assert schema.columns["score"].mean == pytest.approx(10.5)
    assert schema.columns["score.1"].mean == pytest.approx(20.5)


def test_missing_values_are_counted_as_nulls(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("id,email,score\n1,,10\n2,b@x.com,\n3,c@x.com,12\n4,,13\n", encoding="utf-8")

    schema = load_schema(path)

    assert schema.columns["email"].null_ratio == pytest.approx(0.5)
    assert schema.columns["score"].null_ratio == pytest.approx(0.25)
    assert schema.columns["score"].dtype == "float64"


def test_column_of_only_nulls(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("id,note\n1,\n2,\n", encoding="utf-8")

    stats = load_schema(path).columns["note"]

    assert stats.null_ratio == 1.0
    assert stats.cardinality == 0
    assert stats.mean is None
    assert stats.categories is None


def test_deeply_nested_json(tmp_path):
    path = tmp_path / "data.json"
    path.write_text(
        '[{"id": 1, "user": {"address": {"city": "Madrid", "zip": "28004"}}},'
        ' {"id": 2, "user": {"address": {"city": "Bilbao", "zip": "48001"}}}]',
        encoding="utf-8",
    )

    frame = load_frame(path)

    assert sorted(frame.columns) == ["id", "user.address.city", "user.address.zip"]


def test_json_records_with_missing_keys(tmp_path):
    path = tmp_path / "data.json"
    path.write_text('[{"id": 1, "plan": "pro"}, {"id": 2}]', encoding="utf-8")

    schema = load_schema(path)

    assert schema.columns["plan"].null_ratio == pytest.approx(0.5)


def test_json_object_is_read_as_a_single_row(tmp_path):
    path = tmp_path / "data.json"
    path.write_text('{"id": 1, "score": 10}', encoding="utf-8")

    assert len(load_frame(path)) == 1


def test_empty_json_array(tmp_path):
    path = tmp_path / "data.json"
    path.write_text("[]", encoding="utf-8")

    schema = load_schema(path)

    assert schema.row_count == 0
    assert schema.column_names == []


def test_empty_file_is_rejected(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("", encoding="utf-8")

    with pytest.raises(ValueError):
        load_frame(path)


def test_header_only_csv(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("id,name\n", encoding="utf-8")

    schema = load_schema(path)

    assert schema.row_count == 0
    assert schema.columns["id"].null_ratio == 0.0


def test_malformed_json_is_rejected(tmp_path):
    path = tmp_path / "data.json"
    path.write_text("{not json at all", encoding="utf-8")

    with pytest.raises(ValueError):
        load_frame(path)


def test_parquet_preserves_datetimes(tmp_path):
    path = tmp_path / "events.parquet"
    frame = pd.DataFrame({"seen_at": pd.to_datetime(["2026-01-01", "2026-02-01"])})
    frame.to_parquet(path)

    assert canonical_dtype(load_frame(path)["seen_at"]) == "datetime64"


def test_parquet_with_nulls(tmp_path):
    path = tmp_path / "scores.parquet"
    pd.DataFrame({"score": [1.0, None, 3.0, None]}).to_parquet(path)

    stats = load_schema(path).columns["score"]

    assert stats.null_ratio == pytest.approx(0.5)
    assert stats.mean == pytest.approx(2.0)


def test_date_like_strings_that_do_not_parse_stay_strings(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("seen_at\n2024-13-45\n2024-99-01\n", encoding="utf-8")

    assert load_schema(path).columns["seen_at"].dtype == "string"


def test_empty_json_file_is_read_as_an_empty_dataset(tmp_path):
    path = tmp_path / "data.json"
    path.write_text("   ", encoding="utf-8")

    schema = load_schema(path)

    assert schema.row_count == 0
    assert schema.column_names == []


def test_parquet_without_pyarrow_explains_itself(tmp_path, monkeypatch):
    path = tmp_path / "data.parquet"
    pd.DataFrame({"id": [1]}).to_parquet(path)

    def raise_import_error(*args, **kwargs):
        raise ImportError("no pyarrow")

    monkeypatch.setattr(pd, "read_parquet", raise_import_error)

    with pytest.raises(DatasetReadError, match="pyarrow"):
        load_parquet(path)


def test_delimiter_detection_only_samples_the_first_lines(tmp_path):
    path = tmp_path / "data.csv"
    header_and_rows = ["id;name"] + [f"{index};name{index}" for index in range(50)]
    path.write_text("\n".join(header_and_rows) + "\n", encoding="utf-8")

    assert detect_delimiter(path) == ";"
    assert len(load_frame(path)) == 50


# --- inference on columns longer than the sample -------------------------------------------


def test_a_long_text_column_stays_text():
    """The rejection path only runs above the sample size, so short fixtures never reach it."""
    frame = pd.DataFrame({"email": [f"user{index}@example.com" for index in range(5_000)]})

    assert canonical_dtype(infer_types(frame)["email"]) == "string"


def test_a_value_past_the_sample_still_blocks_the_conversion():
    """The sample may reject a column, never accept one.

    Two thousand numeric strings followed by one word: a sample taken from the head sees
    only numbers. If passing the sample were taken as proof, this column would be converted
    and the stray value silently lost.
    """
    values = [str(index) for index in range(2_000)] + ["not a number"]
    frame = pd.DataFrame({"code": values})

    inferred = infer_types(frame)

    assert canonical_dtype(inferred["code"]) == "string"
    assert inferred["code"].iloc[-1] == "not a number"


def test_a_date_past_the_sample_still_blocks_the_conversion():
    values = [f"2026-01-{(index % 28) + 1:02d}" for index in range(2_000)] + ["last tuesday"]
    frame = pd.DataFrame({"seen": values})

    assert canonical_dtype(infer_types(frame)["seen"]) == "string"


def test_a_long_numeric_column_still_converts():
    frame = pd.DataFrame({"score": [str(index) for index in range(3_000)]})

    inferred = infer_types(frame)

    assert canonical_dtype(inferred["score"]) == "int64"
    assert inferred["score"].iloc[-1] == 2_999


def test_a_long_date_column_still_converts():
    frame = pd.DataFrame({"day": [f"2026-01-{(index % 28) + 1:02d}" for index in range(3_000)]})

    assert canonical_dtype(infer_types(frame)["day"]) == "datetime64"


def test_a_long_boolean_column_still_converts():
    frame = pd.DataFrame({"flag": ["true", "false"] * 1_500})

    assert canonical_dtype(infer_types(frame)["flag"]) == "bool"


# ---------------------------------------------------------------------------
# gzip-compressed CSV / TSV
# ---------------------------------------------------------------------------


def test_dataset_suffix_keeps_compound_compressed_extensions():
    assert dataset_suffix("data.csv.gz") == ".csv.gz"
    assert dataset_suffix("data.tsv.gz") == ".tsv.gz"


def test_load_csv_gz_comma_delimited(tmp_path):
    """A comma-delimited .csv.gz is read and typed correctly."""
    csv_content = "id,name,score\n1,alice,9.5\n2,bob,8.0\n"
    gz_path = tmp_path / "data.csv.gz"
    with _gzip.open(gz_path, "wt", encoding="utf-8") as f:
        f.write(csv_content)

    frame = load_frame(gz_path)

    assert list(frame.columns) == ["id", "name", "score"]
    assert canonical_dtype(frame["id"]) == "int64"
    assert canonical_dtype(frame["score"]) == "float64"
    assert canonical_dtype(frame["name"]) == "string"


def test_load_csv_gz_semicolon_delimited(tmp_path):
    """A semicolon-delimited .csv.gz has its delimiter detected inside the compressed file."""
    csv_content = "id;value\n1;hello\n2;world\n"
    gz_path = tmp_path / "data.csv.gz"
    with _gzip.open(gz_path, "wt", encoding="utf-8") as f:
        f.write(csv_content)

    frame = load_frame(gz_path)

    assert list(frame.columns) == ["id", "value"]
    assert len(frame) == 2


def test_load_tsv_gz_tab_delimited(tmp_path):
    """A .tsv.gz file is read with tab delimiter without sniffing."""
    tsv_content = "id\tname\n1\talice\n2\tbob\n"
    gz_path = tmp_path / "data.tsv.gz"
    with _gzip.open(gz_path, "wt", encoding="utf-8") as f:
        f.write(tsv_content)

    frame = load_frame(gz_path)

    assert list(frame.columns) == ["id", "name"]
    assert frame["name"].tolist() == ["alice", "bob"]


def test_csv_gz_and_plain_csv_produce_same_profile(tmp_path):
    """A .csv.gz and its uncompressed equivalent produce identical schemas."""
    csv_content = "x,y\n1,2.5\n3,4.0\n"

    plain_path = tmp_path / "data.csv"
    plain_path.write_text(csv_content, encoding="utf-8")

    gz_path = tmp_path / "data.csv.gz"
    with _gzip.open(gz_path, "wt", encoding="utf-8") as f:
        f.write(csv_content)

    plain_schema = load_schema(plain_path)
    gz_schema = load_schema(gz_path)

    diff = diff_schemas(plain_schema, gz_schema)
    assert diff.changes == [], f"schemas differ: {diff.changes}"


def test_a_json_file_nested_without_end_is_refused_not_crashed(tmp_path):
    """Whether the parser or pandas gives up first depends on the Python and the build."""
    from datasemver.formats.loader import DatasetReadError, load_frame

    deep = tmp_path / "deep.json"
    deep.write_text("[" * 100_000 + "]" * 100_000, encoding="utf-8")

    with pytest.raises(DatasetReadError, match=r"nested too deeply|list of JSON objects"):
        load_frame(deep)


@pytest.mark.parametrize(
    "text", ["[1, 2, 3]", "[[1, 2], [3]]", '["a", "b"]', "42", '[{"a": 1}, 2]']
)
def test_json_that_is_not_records_is_refused_by_name_not_by_pandas(tmp_path, text):
    from datasemver.formats.loader import DatasetReadError, load_frame

    path = tmp_path / "shape.json"
    path.write_text(text, encoding="utf-8")

    with pytest.raises(DatasetReadError, match=r"shape\.json is not a list of JSON objects"):
        load_frame(path)


# Records chosen to differ between batches in every way a batch can: a column that is null
# for a whole batch, one null in every record, keys that appear late, a nested key that is
# an object in one record and a plain value in another, and a record that is null itself.
_AWKWARD_RECORDS = [
    {"id": 1, "age": 30, "name": "Ana", "plan": None, "user": {"city": "Madrid"}},
    {"id": 2, "age": 41, "name": "Luis", "plan": None, "user": {"city": "Bilbao"}},
    {"id": 3, "age": None, "name": None, "plan": None, "user": None},
    {"id": 4, "age": None, "name": None, "plan": None},
    None,
    {"id": 6, "age": 25, "name": "Eva", "plan": None, "active": True, "user": "unknown"},
    {"id": 7, "age": 52.5, "name": "Iker", "plan": None, "active": False, "tags": ["a", "b"]},
]


def _read_whole(records):
    """What reading a JSON dataset meant before it was read a batch at a time."""
    return infer_types(pd.json_normalize(records, sep="."))


@pytest.mark.parametrize("batch", [1, 2, 3, 100])
@pytest.mark.parametrize("lines", [False, True])
def test_json_read_in_batches_is_the_json_read_whole(tmp_path, monkeypatch, batch, lines):
    import json

    monkeypatch.setattr("datasemver.formats.loader.JSON_BATCH", batch)
    path = tmp_path / ("data.jsonl" if lines else "data.json")
    if lines:
        path.write_text("\n".join(json.dumps(r) for r in _AWKWARD_RECORDS) + "\n", "utf-8")
    else:
        path.write_text(json.dumps(_AWKWARD_RECORDS, indent=2), encoding="utf-8")

    pd.testing.assert_frame_equal(load_frame(path), _read_whole(_AWKWARD_RECORDS))


def test_no_more_than_a_batch_of_json_records_is_held_at_once(tmp_path, monkeypatch):
    """The point of the batches: the rows never all exist as Python objects together."""
    import json

    from datasemver.formats import loader

    sizes = []
    batches = loader._json_batches

    def spy(path):
        for batch in batches(path):
            sizes.append(len(batch))
            yield batch

    monkeypatch.setattr(loader, "JSON_BATCH", 3)
    monkeypatch.setattr(loader, "_json_batches", spy)
    for name, text in [
        ("rows.json", json.dumps([{"n": i} for i in range(10)])),
        ("rows.jsonl", "".join(json.dumps({"n": i}) + "\n" for i in range(10))),
    ]:
        sizes.clear()
        path = tmp_path / name
        path.write_text(text, encoding="utf-8")
        assert load_frame(path)["n"].tolist() == list(range(10))
        assert sizes == [3, 3, 3, 1]


def test_a_json_object_written_over_several_lines_is_one_row(tmp_path):
    path = tmp_path / "data.json"
    path.write_text('{\n  "id": 1,\n  "score": 10\n}\n', encoding="utf-8")

    frame = load_frame(path)

    assert len(frame) == 1
    assert list(frame.columns) == ["id", "score"]


def test_json_lines_skip_blank_lines(tmp_path):
    path = tmp_path / "data.jsonl"
    path.write_text('{"id": 1}\n\n   \n{"id": 2}\n', encoding="utf-8")

    assert load_frame(path)["id"].tolist() == [1, 2]


@pytest.mark.parametrize(
    "text",
    [
        "{not json at all",
        '[{"id": 1}, {"id": 2}',
        '[{"id": 1},]',
        '[{"id": 1}] trailing',
        '{"id": 1}\n{"id": \n',
    ],
)
def test_json_that_does_not_parse_is_refused_by_name(tmp_path, text):
    from datasemver.formats.loader import DatasetReadError

    path = tmp_path / "broken.json"
    path.write_text(text, encoding="utf-8")

    with pytest.raises(DatasetReadError, match=r"broken\.json is not valid JSON"):
        load_frame(path)


def _same_frame(got, want):
    """Equal, dtypes included, with a null spelled `None` the same as one spelled `NaN`.

    A batch typed as text or floats keeps a null as `NaN` where the whole file, typed as
    objects, kept the `None` that was written. Pandas reads both as missing, and so does
    every statistic in a profile.
    """
    assert list(got.dtypes) == list(want.dtypes)
    pd.testing.assert_frame_equal(
        got.astype(object).where(got.notna(), None),
        want.astype(object).where(want.notna(), None),
    )


@pytest.mark.parametrize("seed", range(40))
def test_random_json_read_in_batches_is_the_json_read_whole(tmp_path, monkeypatch, seed):
    """The awkward cases above are the ones thought of; these are a few hundred more."""
    import json
    import random

    chooser = random.Random(seed)
    kinds = [
        lambda: chooser.randint(-5, 5),
        lambda: round(chooser.uniform(-1, 1), 3),
        lambda: chooser.choice(["a", "b", "1", "2024-01-01", "true"]),
        lambda: chooser.choice([True, False]),
        lambda: None,
        lambda: {"x": chooser.randint(0, 3)},
        lambda: {},
        lambda: chooser.choice([2**70, 5.0, -0.0]),
    ]
    # Each column keeps to a few kinds, the way real columns do, and is sometimes absent.
    plan = {name: chooser.sample(kinds, chooser.choice([1, 1, 2, 3])) for name in "pqrstu"}
    records = [
        None
        if chooser.random() < 0.05
        else {
            name: chooser.choice(makers)()
            for name, makers in plan.items()
            if chooser.random() < 0.8
        }
        for _ in range(chooser.choice([1, 5, 60]))
    ]
    monkeypatch.setattr("datasemver.formats.loader.JSON_BATCH", chooser.choice([1, 3, 7, 25]))
    for lines in (False, True):
        path = tmp_path / ("data.jsonl" if lines else "data.json")
        if lines:
            path.write_text("\n".join(json.dumps(r) for r in records), encoding="utf-8")
        else:
            path.write_text(json.dumps(records), encoding="utf-8")

        _same_frame(load_frame(path), _read_whole(records))


@pytest.mark.parametrize(
    "content",
    [b"", b"a\n1\n2,3\n", b"a,b\n\xd0\x9f\xff\xfe,1\n"],
    ids=["empty", "ragged", "not-utf8"],
)
def test_an_unreadable_csv_is_an_error_that_names_it(tmp_path, content):
    path = tmp_path / "orders.csv"
    path.write_bytes(content)

    with pytest.raises(DatasetReadError, match=r"orders\.csv"):
        load_frame(path)
