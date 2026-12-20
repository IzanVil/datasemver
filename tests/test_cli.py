import gzip
import json
import tomllib
from pathlib import Path

import pytest
from typer.testing import CliRunner

import datasemver
from datasemver.cli.main import app

runner = CliRunner()


def run(*args):
    return runner.invoke(app, list(args))


def flat(result) -> str:
    """The output with its line breaks collapsed, for asserting on a phrase.

    Rich wraps to the console width, and the width depends on the terminal the suite runs in
    -- a long temporary path on a Windows runner pushed `repeat a key` across a line break and
    failed an assertion about a message that was perfectly correct. Any assertion spanning a
    space has to go through this.
    """
    return " ".join(result.output.split())


def test_reports_the_suggested_bump(old_csv, new_csv):
    result = run("diff", str(old_csv), str(new_csv))

    assert result.exit_code == 0
    assert "MAJOR" in result.stdout
    assert "legacy_code" in result.stdout


def test_json_output_is_parseable(old_csv, new_csv):
    result = run("diff", str(old_csv), str(new_csv), "--json")
    payload = json.loads(result.stdout)

    assert result.exit_code == 0
    assert payload["bump"] == "major"
    assert payload["next_version"] == "1.0.0"
    assert payload["diff"]["new"]["row_count"] == 10
    assert any(column["status"] == "removed" for column in payload["diff"]["columns"])


def test_json_output_carries_every_classified_change(old_csv, new_csv):
    payload = json.loads(run("diff", str(old_csv), str(new_csv), "--json").stdout)
    rules = {item["rule"] for item in payload["classified"]}

    assert {"column_removed", "type_changed_incompatible", "nulls_fixed"} <= rules


def test_writes_the_changelog(old_csv, new_csv, tmp_path):
    output = tmp_path / "CHANGELOG.md"

    result = run(
        "diff", str(old_csv), str(new_csv), "--output", str(output), "--current-version", "0.9.0"
    )

    assert result.exit_code == 0
    assert "## [1.0.0]" in output.read_text(encoding="utf-8")
    assert str(output) in result.stdout.replace("\n", "")


def _too_wide_to_pair(tmp_path, monkeypatch):
    """Two files whose columns were all renamed, with the pairing ceiling lowered under them."""
    monkeypatch.setattr("datasemver.core.differ.MAX_RENAME_PAIRS", 10)
    old, new = tmp_path / "old.csv", tmp_path / "new.csv"
    old.write_text(",".join(f"customer_{i}" for i in range(4)) + "\n1,2,3,4\n", encoding="utf-8")
    new.write_text(",".join(f"customers_{i}" for i in range(4)) + "\n1,2,3,4\n", encoding="utf-8")
    return old, new


def test_what_the_comparison_did_not_do_is_said(tmp_path, monkeypatch):
    old, new = _too_wide_to_pair(tmp_path, monkeypatch)
    result = run("diff", str(old), str(new))

    assert result.exit_code == 0
    assert "note: 4 columns were removed and 4 added, too many to pair up" in flat(result)


def test_the_notes_are_in_the_json_output(tmp_path, monkeypatch):
    old, new = _too_wide_to_pair(tmp_path, monkeypatch)
    payload = json.loads(run("diff", str(old), str(new), "--json").stdout)

    assert len(payload["diff"]["notes"]) == 1


def test_a_comparison_with_nothing_to_note_prints_no_note(old_csv, new_csv):
    assert "note:" not in run("diff", str(old_csv), str(new_csv)).stdout


def test_custom_rules_change_the_bump(old_csv, new_csv, tmp_path):
    rules = tmp_path / "lenient.yaml"
    rules.write_text("minor:\n  - column_removed\n", encoding="utf-8")

    payload = json.loads(
        run("diff", str(old_csv), str(new_csv), "--rules", str(rules), "--json").stdout
    )

    assert payload["bump"] == "minor"


def test_identical_datasets_keep_the_version(old_csv):
    result = run("diff", str(old_csv), str(old_csv), "--current-version", "2.1.0")

    assert result.exit_code == 0
    assert "NONE" in result.stdout
    assert "2.1.0 -> 2.1.0" in result.stdout.replace("\n", "")


def test_missing_file_exits_with_two(tmp_path, new_csv):
    result = run("diff", str(tmp_path / "absent.csv"), str(new_csv))

    assert result.exit_code == 2


def test_unsupported_extension_exits_with_two(tmp_path, new_csv):
    other = tmp_path / "data.avro"
    other.write_text("noop", encoding="utf-8")

    result = run("diff", str(other), str(new_csv))

    assert result.exit_code == 2


def test_invalid_current_version_exits_with_two(old_csv, new_csv):
    assert run("diff", str(old_csv), str(new_csv), "--current-version", "one").exit_code == 2


def test_unknown_rule_exits_with_two(old_csv, new_csv, tmp_path):
    rules = tmp_path / "broken.yaml"
    rules.write_text("major:\n  - column_exploded\n", encoding="utf-8")

    assert run("diff", str(old_csv), str(new_csv), "--rules", str(rules)).exit_code == 2


def test_missing_rules_file_exits_with_two(old_csv, new_csv, tmp_path):
    result = run("diff", str(old_csv), str(new_csv), "--rules", str(tmp_path / "absent.yaml"))

    assert result.exit_code == 2


def test_rules_command_prints_the_defaults():
    result = run("rules")

    assert result.exit_code == 0
    for severity in ("major", "minor", "patch"):
        assert severity in result.stdout
    assert "row_count_decrease_greater_than > 20" in result.stdout


def test_rules_command_reads_a_custom_file(tmp_path):
    rules = tmp_path / "custom.yaml"
    rules.write_text("major:\n  - column_removed\n", encoding="utf-8")

    result = run("rules", str(rules))

    assert result.exit_code == 0
    assert "column_removed" in result.stdout


def test_rules_command_with_a_missing_file_exits_with_two(tmp_path):
    assert run("rules", str(tmp_path / "absent.yaml")).exit_code == 2


def test_rules_json_reports_severities_thresholds_and_ignore(tmp_path):
    rules = tmp_path / "custom.yaml"
    rules.write_text(
        "major:\n"
        "  - row_count_decrease_greater_than: 20\n"
        "ignore:\n"
        "  - column_added:\n"
        "      columns: [zeta, alpha]\n"
    )

    payload = json.loads(run("rules", str(rules), "--json").stdout)

    assert set(payload) == {"major", "minor", "patch", "ignore"}
    assert payload["minor"] == []
    assert payload["patch"] == []
    assert payload["major"] == [
        {"name": "row_count_decrease_greater_than", "metric": "decrease_pct", "threshold": 20}
    ]
    assert payload["ignore"] == [{"name": "column_added", "columns": ["alpha", "zeta"]}]


def test_json_and_output_can_be_combined(old_csv, new_csv, tmp_path):
    output = tmp_path / "CHANGELOG.md"

    result = run("diff", str(old_csv), str(new_csv), "--json", "--output", str(output))

    assert json.loads(result.stdout)["bump"] == "major"
    assert output.exists()


def test_without_arguments_the_help_is_shown():
    result = run()

    assert "Usage" in result.stdout
    assert "diff" in result.stdout


def test_the_declared_version_matches_the_packaging_metadata():
    """`__version__` and `pyproject.toml` drift apart silently; the release flow needs both."""
    pyproject = (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(encoding="utf-8")

    assert datasemver.__version__ == tomllib.loads(pyproject)["project"]["version"]


def test_square_brackets_in_an_error_reach_the_terminal(old_csv, new_csv, monkeypatch):
    """Rich reads `[sql]` as a style tag and prints nothing for it.

    The message that says how to install the database support is
    `pip install "datasemver[sql]"`, and it arrived as `pip install "datasemver"` -- advice
    that installs the wrong thing. Every error the CLI prints goes through the same line, so
    any bracket in any message was being eaten the same way.
    """
    import datasemver.cli.main as main
    from datasemver.formats.sql import install_hint

    def refuse(*args, **kwargs):
        raise ValueError(install_hint())

    monkeypatch.setattr(main, "analyze", refuse)

    result = run("diff", str(old_csv), str(new_csv))

    assert result.exit_code == 2
    assert "datasemver[sql]" in flat(result)


def test_the_console_does_not_use_the_pre_vt_windows_api():
    """Rich falls back to the Win32 console API when it cannot confirm VT support, which it
    cannot do when stdout is a pipe. It then calls that API on the pipe, and
    `datasemver rules | findstr x` dies with `OSError: [Errno 22]`. Nothing here is
    Windows-only, so the setting is asserted rather than the platform."""
    from datasemver.cli.main import console, error_console

    assert console.legacy_windows is False
    assert error_console.legacy_windows is False


# --- the gate -------------------------------------------------------------------------------


def test_a_breaking_change_exits_zero_when_nothing_was_asked_of_it(old_csv, new_csv):
    """The gate is opt-in: without --fail-on the command reports and says nothing about it."""
    assert run("diff", str(old_csv), str(new_csv)).exit_code == 0


def test_a_breaking_change_is_refused_when_the_gate_is_set(old_csv, new_csv):
    result = run("diff", str(old_csv), str(new_csv), "--fail-on", "major")

    assert result.exit_code == 1
    assert "refused" in result.output


def test_the_gate_lets_through_what_it_was_not_asked_to_stop(old_csv):
    """Identical datasets suggest no bump at all, so even the lowest threshold passes."""
    assert run("diff", str(old_csv), str(old_csv), "--fail-on", "patch").exit_code == 0


def test_a_run_that_could_not_happen_is_not_the_same_as_one_that_was_refused(new_csv):
    """Exit 2 means the command failed; a caller that cannot tell them apart is stuck."""
    assert run("diff", "no-such-file.csv", str(new_csv), "--fail-on", "major").exit_code == 2


def test_the_gate_still_prints_the_report_it_is_refusing(old_csv, new_csv):
    result = run("diff", str(old_csv), str(new_csv), "--fail-on", "major")

    assert "MAJOR" in result.output


def test_the_gate_leaves_json_output_parseable(old_csv, new_csv):
    """The refusal goes to stderr so a caller can gate on the code and still read the JSON."""
    result = runner.invoke(
        app, ["diff", str(old_csv), str(new_csv), "--json", "--fail-on", "major"]
    )

    assert result.exit_code == 1
    assert json.loads(result.stdout)["bump"] == "major"


def test_an_unknown_severity_is_rejected_by_the_parser(old_csv, new_csv):
    assert run("diff", str(old_csv), str(new_csv), "--fail-on", "enormous").exit_code == 2


# --- profiling from the footer ---------------------------------------------------------------


def test_a_profile_can_be_written_from_the_footer(tmp_path, old_parquet):
    """The command's own case: storing a profile is what you do when the dataset is large."""
    destination = tmp_path / "footer.profile.json"

    result = run("profile", str(old_parquet), "-o", str(destination), "--schema-only")

    assert result.exit_code == 0
    assert json.loads(destination.read_text(encoding="utf-8"))["dataset"]["schema_only"] is True


def test_a_footer_profile_says_so_when_it_is_written(tmp_path, old_parquet):
    result = run(
        "profile", str(old_parquet), "-o", str(tmp_path / "f.profile.json"), "--schema-only"
    )

    assert "no distribution comparison" in flat(result)


def test_profiling_without_the_flag_reads_the_data(tmp_path, old_parquet):
    destination = tmp_path / "rows.profile.json"

    run("profile", str(old_parquet), "-o", str(destination))

    assert json.loads(destination.read_text(encoding="utf-8"))["dataset"]["schema_only"] is False


def test_asking_for_a_footer_a_format_does_not_have_says_what_happened(tmp_path, old_csv):
    """`--schema-only` is ignored for anything but Parquet, and silence there is a trap.

    Someone asks for a seek, gets a full read, and stores a profile that carries the grid --
    which is the harmless direction. Saying nothing is what makes the flag look like it worked
    on a format where it never can.
    """
    destination = tmp_path / "csv.profile.json"

    result = run("profile", str(old_csv), "-o", str(destination), "--schema-only")

    assert result.exit_code == 0
    assert "applies to Parquet" in flat(result)
    assert json.loads(destination.read_text(encoding="utf-8"))["dataset"]["schema_only"] is False


def test_a_comparison_from_the_footer_says_no_distribution_was_checked(old_parquet, new_parquet):
    """Without this the report reads exactly like one where nothing moved."""
    result = run("diff", str(old_parquet), str(new_parquet), "--schema-only")

    assert "no distribution comparison" in flat(result)


def test_an_ordinary_comparison_carries_no_such_caveat(old_csv, new_csv):
    assert "no distribution comparison" not in flat(run("diff", str(old_csv), str(new_csv)))


def test_the_caveat_follows_a_stored_footer_profile_into_a_later_comparison(
    tmp_path, old_parquet, new_parquet
):
    """The whole point of storing the field: the run that reads it back never saw the footer.

    This is the case the issue was about. The profile is committed, the dataset it describes
    may be gone, and the comparison months later has nothing else to learn the caveat from.
    """
    stored = tmp_path / "footer.profile.json"
    run("profile", str(old_parquet), "-o", str(stored), "--schema-only")

    result = run("diff", str(stored), str(new_parquet))

    assert result.exit_code == 0
    assert "no distribution comparison" in flat(result)


def test_the_caveat_reaches_json_output_too(old_parquet, new_parquet):
    """A caveat only a human can see is no use to the pipeline reading the report."""
    result = run("diff", str(old_parquet), str(new_parquet), "--schema-only", "--json")
    payload = json.loads(result.stdout)

    assert payload["diff"]["old"]["schema_only"] is True
    assert payload["diff"]["new"]["schema_only"] is True


# --- the version sidecar --------------------------------------------------------------------


def test_writing_the_version_records_the_number_the_run_computed(tmp_path, old_csv, new_csv):
    """The point of the flag: the number written down is not one a human retyped."""
    dataset = tmp_path / "new.csv"
    dataset.write_text(new_csv.read_text(encoding="utf-8"), encoding="utf-8")

    result = run("diff", str(old_csv), str(dataset), "-c", "1.4.2", "--write-version")

    assert result.exit_code == 0
    assert (tmp_path / "new.csv.version").read_text(encoding="utf-8").strip() == "2.0.0"


def test_the_sidecar_keeps_the_whole_dataset_name(tmp_path, old_csv, new_csv):
    """`sales.csv.version`, not `sales.version`, which a `sales.parquet` would share."""
    dataset = tmp_path / "sales.csv"
    dataset.write_text(new_csv.read_text(encoding="utf-8"), encoding="utf-8")

    run("diff", str(old_csv), str(dataset), "--write-version")

    assert (tmp_path / "sales.csv.version").is_file()
    assert not (tmp_path / "sales.version").exists()


def test_the_version_is_written_where_none_existed(tmp_path, old_csv, new_csv):
    """Creating it is the useful half: the first run is where the number is most missing."""
    dataset = tmp_path / "new.csv"
    dataset.write_text(new_csv.read_text(encoding="utf-8"), encoding="utf-8")
    assert not (tmp_path / "new.csv.version").exists()

    run("diff", str(old_csv), str(dataset), "--write-version")

    assert (tmp_path / "new.csv.version").is_file()


def test_writing_the_version_replaces_what_was_there(tmp_path, old_csv, new_csv):
    dataset = tmp_path / "new.csv"
    dataset.write_text(new_csv.read_text(encoding="utf-8"), encoding="utf-8")
    sidecar = tmp_path / "new.csv.version"
    sidecar.write_text("1.4.2\n", encoding="utf-8")

    run("diff", str(old_csv), str(dataset), "-c", "1.4.2", "--write-version")

    assert sidecar.read_text(encoding="utf-8").strip() == "2.0.0"


def test_a_refused_bump_leaves_no_version_behind(tmp_path, old_csv, new_csv):
    """The sidecar is what the next run bumps from, so a rejected number must not land in it.

    Without this the gate refuses the release and still writes down the version it refused,
    and the next comparison continues from a number nobody accepted -- which is the drift the
    sidecar exists to stop.
    """
    dataset = tmp_path / "new.csv"
    dataset.write_text(new_csv.read_text(encoding="utf-8"), encoding="utf-8")

    result = run(
        "diff", str(old_csv), str(dataset), "-c", "1.4.2", "--write-version", "--fail-on", "major"
    )

    assert result.exit_code == 1
    assert not (tmp_path / "new.csv.version").exists()


def test_a_refused_bump_does_not_touch_the_version_already_recorded(tmp_path, old_csv, new_csv):
    """Not merely 'writes no new file': the number that was there has to survive."""
    dataset = tmp_path / "new.csv"
    dataset.write_text(new_csv.read_text(encoding="utf-8"), encoding="utf-8")
    sidecar = tmp_path / "new.csv.version"
    sidecar.write_text("1.4.2\n", encoding="utf-8")

    run("diff", str(old_csv), str(dataset), "-c", "1.4.2", "--write-version", "--fail-on", "major")

    assert sidecar.read_text(encoding="utf-8").strip() == "1.4.2"


def test_a_bump_below_the_threshold_still_writes(tmp_path, old_csv):
    """The gate has to refuse the run, not merely be present on the command line."""
    dataset = tmp_path / "same.csv"
    dataset.write_text(old_csv.read_text(encoding="utf-8"), encoding="utf-8")

    result = run(
        "diff", str(old_csv), str(dataset), "-c", "1.4.2", "--write-version", "--fail-on", "major"
    )

    assert result.exit_code == 0
    assert (tmp_path / "same.csv.version").read_text(encoding="utf-8").strip() == "1.4.2"


def test_the_version_is_not_written_unless_it_is_asked_for(tmp_path, old_csv, new_csv):
    dataset = tmp_path / "new.csv"
    dataset.write_text(new_csv.read_text(encoding="utf-8"), encoding="utf-8")

    run("diff", str(old_csv), str(dataset))

    assert not (tmp_path / "new.csv.version").exists()


def test_writing_the_version_reports_where_it_went(tmp_path, old_csv, new_csv):
    dataset = tmp_path / "new.csv"
    dataset.write_text(new_csv.read_text(encoding="utf-8"), encoding="utf-8")

    result = run("diff", str(old_csv), str(dataset), "-c", "1.4.2", "--write-version")

    assert "2.0.0 written to" in flat(result)


# --- the profile command --------------------------------------------------------------------


def test_writing_a_profile_reports_where_it_went(tmp_path, old_csv):
    destination = tmp_path / "old.profile.json"

    result = run("profile", str(old_csv), "-o", str(destination))

    assert result.exit_code == 0
    assert destination.exists()
    assert "profile written" in flat(result)


def test_a_profile_can_be_compared_against_without_the_dataset(tmp_path, old_csv, new_csv):
    copied = tmp_path / "old.csv"
    copied.write_bytes(old_csv.read_bytes())
    destination = tmp_path / "old.profile.json"
    run("profile", str(copied), "-o", str(destination))
    copied.unlink()

    payload = json.loads(run("diff", str(destination), str(new_csv), "--json").stdout)

    assert payload["bump"] == "major"


def test_profiling_something_that_is_not_there_fails_cleanly(tmp_path):
    result = run("profile", str(tmp_path / "absent.csv"))

    assert result.exit_code == 2
    assert "error" in result.output


# --- the version flag -------------------------------------------------------------------------


def test_the_version_flag_prints_the_running_version():
    """A profile records the version that wrote it, so a reader needs to name its own."""
    result = run("--version")

    assert result.exit_code == 0
    assert datasemver.__version__ in result.output


# --- keying on a column -----------------------------------------------------------------------


def test_a_key_reports_the_rows_that_changed(tmp_path):
    old, new = tmp_path / "old.csv", tmp_path / "new.csv"
    old.write_text("id,v\n1,a\n2,b\n3,c\n", encoding="utf-8")
    new.write_text("id,v\n1,a\n2,B\n3,C\n", encoding="utf-8")

    payload = json.loads(run("diff", str(old), str(new), "--key", "id", "--json").stdout)

    modified = next(c for c in payload["diff"]["changes"] if c["type"] == "rows_modified")
    assert modified["metrics"]["rows_modified"] == 2


def test_a_composite_key_is_given_one_flag_per_column(tmp_path):
    old, new = tmp_path / "old.csv", tmp_path / "new.csv"
    old.write_text("a,b,v\n1,1,x\n1,2,y\n", encoding="utf-8")
    new.write_text("a,b,v\n1,1,x\n1,2,Y\n", encoding="utf-8")

    payload = json.loads(run("diff", str(old), str(new), "-k", "a", "-k", "b", "--json").stdout)

    assert any(c["type"] == "rows_modified" for c in payload["diff"]["changes"])


def test_a_key_that_cannot_identify_a_row_fails_cleanly(tmp_path):
    old, new = tmp_path / "old.csv", tmp_path / "new.csv"
    old.write_text("id,v\n1,a\n1,b\n", encoding="utf-8")
    new.write_text("id,v\n1,a\n2,b\n", encoding="utf-8")

    result = run("diff", str(old), str(new), "--key", "id")

    assert result.exit_code == 2
    assert "repeat a key" in flat(result)


# --- the schema-only shortcut -------------------------------------------------------------------


def test_schema_only_answers_the_breaking_question(tmp_path):
    import pandas as pd

    old, new = tmp_path / "old.parquet", tmp_path / "new.parquet"
    pd.DataFrame({"id": range(20), "legacy": ["x"] * 20}).to_parquet(old)
    pd.DataFrame({"id": range(20)}).to_parquet(new)

    result = run("diff", str(old), str(new), "--schema-only", "--json")
    payload = json.loads(result.stdout)

    assert payload["bump"] == "major"
    assert any(c["type"] == "column_removed" for c in payload["diff"]["changes"])


def test_diff_warns_before_a_load_that_may_not_fit(monkeypatch, old_csv, new_csv):
    """Said before reading, on stderr: a run the system kills never reaches a note after it."""
    monkeypatch.setattr("datasemver.formats.memory.physical_memory", lambda: 1)
    result = run("diff", str(old_csv), str(new_csv), "--json")
    assert result.exit_code == 0
    assert json.loads(result.stdout)["bump"] == "major"
    warning = " ".join(result.stderr.split())
    assert "--engine duckdb" in warning
    assert old_csv.name in warning and new_csv.name in warning


def test_diff_says_nothing_about_memory_when_the_load_fits(old_csv, new_csv):
    result = run("diff", str(old_csv), str(new_csv))
    assert result.exit_code == 0
    assert "--engine duckdb" not in result.stderr


def test_profile_warns_before_a_load_that_may_not_fit(monkeypatch, tmp_path, old_csv):
    monkeypatch.setattr("datasemver.formats.memory.physical_memory", lambda: 1)
    result = run("profile", str(old_csv), "--output", str(tmp_path / "old.profile.json"))
    assert result.exit_code == 0
    assert "--engine duckdb" in " ".join(result.stderr.split())
    assert (tmp_path / "old.profile.json").exists()


def _strict_json(text: str):
    """Parse JSON as a browser or `jq` would: `NaN` and `Infinity` are not JSON."""

    def refuse(token):
        raise ValueError(f"{token} is not JSON")

    return json.loads(text, parse_constant=refuse)


INFINITE_COLUMN = "a,b\ninf,nan\n-inf,NaN\n1e308,1\n"


def test_json_output_stays_json_when_a_statistic_is_not_finite(tmp_path):
    """A column holding `inf` has an infinite maximum and no mean, and both were printed bare.

    `NaN` and `Infinity` are what Python's encoder writes by default and what no JSON parser
    outside Python accepts, so `--json` on such a column broke `jq`, a browser and every other
    consumer that the flag exists for. They are written as null, as the dashboard already did.
    """
    old = tmp_path / "old.csv"
    new = tmp_path / "new.csv"
    old.write_text("a,b\n1,2\n3,4\n", encoding="utf-8")
    new.write_text(INFINITE_COLUMN, encoding="utf-8")

    result = run("diff", str(old), str(new), "--json")

    assert result.exit_code == 0, result.output
    report = _strict_json(result.stdout)
    assert report["diff"]["new"]["columns"]["a"]["mean"] is None


def test_a_profile_file_stays_json_when_a_statistic_is_not_finite(tmp_path):
    source = tmp_path / "data.csv"
    source.write_text(INFINITE_COLUMN, encoding="utf-8")
    target = tmp_path / "data.profile.json"

    result = run("profile", str(source), "-o", str(target))

    assert result.exit_code == 0, result.output
    _strict_json(target.read_text(encoding="utf-8"))


def test_profiling_a_column_that_is_not_finite_prints_no_numpy_warnings(tmp_path, recwarn):
    source = tmp_path / "data.csv"
    source.write_text(INFINITE_COLUMN, encoding="utf-8")

    run("profile", str(source), "-o", str(tmp_path / "out.profile.json"))

    assert not [w for w in recwarn if issubclass(w.category, RuntimeWarning)]


def test_a_changelog_goes_into_a_directory_that_does_not_exist_yet(old_csv, new_csv, tmp_path):
    """`-o` into a missing directory gave a traceback and exit 1, the code the gate fails with.

    A pipeline reading the exit code could not tell that from a refused change. The profile
    command already creates the directory its output goes in; the changelog now does too.
    """
    target = tmp_path / "notes" / "data" / "CHANGELOG.md"

    result = run("diff", str(old_csv), str(new_csv), "-o", str(target))

    assert result.exit_code == 0, result.output
    assert target.read_text(encoding="utf-8").startswith("# ")


def test_a_changelog_that_cannot_be_written_is_an_error_not_a_crash(old_csv, new_csv, tmp_path):
    result = run("diff", str(old_csv), str(new_csv), "-o", str(tmp_path))

    assert result.exit_code == 2
    assert "Traceback" not in result.output
    assert result.exception is None or isinstance(result.exception, SystemExit)


@pytest.mark.parametrize(
    "content",
    [b"\x1f\x8bnot really gzip", gzip.compress(b"id,amount\n1,10\n2,20\n" * 50)[:40]],
    ids=["not-gzip", "cut-short"],
)
@pytest.mark.parametrize("command", ["profile", "diff"])
def test_a_broken_gzip_file_is_an_error_that_names_it(tmp_path, old_csv, content, command):
    broken = tmp_path / "orders.csv.gz"
    broken.write_bytes(content)
    arguments = [str(broken)] if command == "profile" else [str(old_csv), str(broken)]

    result = run(command, *arguments)

    assert result.exit_code == 2, result.output
    assert "orders.csv.gz" in flat(result)
    assert result.exception is None or isinstance(result.exception, SystemExit)
