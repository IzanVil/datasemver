"""Reading and writing a dataset profile as a file of its own.

A profile is everything a comparison actually consults: the columns, their types, their null
ratios, the quantile grid and the category counts. It is a few hundred bytes where the
dataset is megabytes, which changes what a comparison can be. Keep the profile beside the
data -- in git, next to the DVC pointer -- and the previous version never has to be fetched
to be compared against, because the part of it that mattered was kept.

That also makes a bump auditable. Six months later the datasets may be gone or rewritten;
the profile still says exactly what the suggestion was computed from.
"""

from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from datasemver.core.models import ColumnStats, DatasetSchema
from datasemver.utils.statistics import QUANTILE_LEVELS

# A profile is written to be read back by a later version, so it says which shape it is in.
# Bumped only when a change would make an older reader misinterpret a newer file; adding an
# optional field does not qualify, because a reader that ignores it still reads it correctly.
PROFILE_VERSION = 1

# Two suffixes rather than one, so a profile is never mistaken for a JSON dataset. `.json`
# alone is a format this library reads as data, and guessing between the two from the
# contents would be a coin flip on a file that happens to hold objects with the right keys.
PROFILE_SUFFIX = ".profile.json"


def _library_version() -> str:
    """The running version, read late.

    `datasemver/__init__.py` imports the analyser, which imports the loader, which imports
    this module: importing the package root here at module level would close that circle
    before `__version__` is bound. A default factory runs when a profile is built instead,
    by which point the package is fully imported.
    """
    from datasemver import __version__

    return __version__


class ProfileError(ValueError):
    """Raised when a file cannot be read as a profile."""


# What wrote a profile that does not say. Every profile written before the field existed came
# from the dataframe path, so reading one as `pandas` is a fact rather than an assumption.
DEFAULT_ENGINE = "pandas"


class Profile(BaseModel):
    """A stored dataset profile, with what is needed to read it back safely."""

    profile_version: int = PROFILE_VERSION
    created_with: str = Field(default_factory=_library_version)
    created_at: date = Field(default_factory=date.today)
    # Which engine computed it, recorded for the reason the version is: a profile outlives the
    # dataset it describes, and "what was this computed with" is the question someone reading
    # it months later has. The engines agree today; a profile that says which one it was is
    # what makes that checkable rather than assumed.
    engine: str = DEFAULT_ENGINE
    dataset: DatasetSchema


def is_profile(source: str | Path) -> bool:
    """Whether a source names a stored profile rather than a dataset."""
    return str(source).lower().endswith(PROFILE_SUFFIX)


def to_json(value: Any, **options: Any) -> str:
    """JSON that parsers outside Python read: a number that is not finite is written as null.

    `json.dumps` writes `NaN` and `Infinity` by default, which is valid Python and invalid JSON,
    so a report or profile carrying one broke `jq`, a browser and anything else reading it.
    `allow_nan=False` turns a value that slips past the conversion into an error here rather
    than a file nobody else can read.
    """
    return json.dumps(_finite(value), allow_nan=False, **options)


def _finite(value: Any) -> Any:
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {key: _finite(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [_finite(item) for item in value]
    return value


def write_profile(schema: DatasetSchema, path: str | Path, engine: str | None = None) -> Path:
    """Write a profile, creating the directory it goes in."""
    destination = Path(path)
    if destination.parent != Path():
        destination.parent.mkdir(parents=True, exist_ok=True)
    profile = Profile(dataset=schema, engine=engine or DEFAULT_ENGINE)
    destination.write_text(
        to_json(profile.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return destination


def read_profile(path: str | Path, *, label: str | None = None) -> DatasetSchema:
    """Read a profile back, refusing one this version cannot be trusted to understand."""
    source = Path(path)
    display = label or str(source)
    if not source.exists():
        raise FileNotFoundError(f"profile not found: {display}")

    try:
        payload = json.loads(source.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ProfileError(f"{display} is not valid JSON: {error}") from error

    if not isinstance(payload, dict):
        raise ProfileError(f"{display} does not hold a profile: expected an object")

    version = payload.get("profile_version")
    if version is not None and isinstance(version, int) and version > PROFILE_VERSION:
        raise ProfileError(
            f"{display} was written in profile format {version}, and this DataSemver "
            f"({_library_version()}) reads up to {PROFILE_VERSION}. Upgrade to read it."
        )

    try:
        schema = Profile.model_validate(payload).dataset
    except ValidationError as error:
        problem = _first_problem(error)
        raise ProfileError(f"{display} is not a readable profile: {problem}") from error

    implausible = _implausible(schema)
    if implausible is not None:
        raise ProfileError(f"{display} is not a readable profile: {implausible}")
    return schema


PROFILED_DTYPES = frozenset({"bool", "int64", "float64", "datetime64", "string"})


def _implausible(schema: DatasetSchema) -> str | None:
    if schema.row_count < 0:
        return f"row_count must not be negative, got {schema.row_count}"
    for column in schema.columns.values():
        problem = _implausible_column(column, schema.schema_only)
        if problem is not None:
            return f"column {column.name!r}: {problem}"
    return None


def _implausible_column(column: ColumnStats, schema_only: bool) -> str | None:
    if not schema_only and column.dtype not in PROFILED_DTYPES:
        return f"dtype {column.dtype!r} is not one a profile records"
    if column.row_count < 0:
        return f"row_count must not be negative, got {column.row_count}"
    if not 0.0 <= column.null_ratio <= 1.0:
        return f"null_ratio must be between 0 and 1, got {column.null_ratio}"
    if not 0 <= column.cardinality <= column.row_count:
        return f"cardinality must be between 0 and the row count, got {column.cardinality}"
    for name in ("mean", "std", "minimum", "maximum"):
        value = getattr(column, name)
        if value is not None and not math.isfinite(value):
            return f"{name} must be a finite number, got {value}"
    if column.std is not None and column.std < 0:
        return f"std must not be negative, got {column.std}"
    low, high = column.minimum, column.maximum
    if low is not None and high is not None and low > high:
        return f"minimum {low} is above maximum {high}"
    return _implausible_shape(column)


def _implausible_shape(column: ColumnStats) -> str | None:
    quantiles = column.quantiles
    if quantiles is not None:
        if len(quantiles) != len(QUANTILE_LEVELS):
            return f"quantiles must hold {len(QUANTILE_LEVELS)} values, got {len(quantiles)}"
        if not all(math.isfinite(value) for value in quantiles):
            return "quantiles must be finite numbers"
    counts = column.category_counts
    if counts is not None and any(count < 0 for count in counts.values()):
        return "category_counts must not be negative"
    return None


def _first_problem(error: ValidationError) -> str:
    """One line from a pydantic error, which otherwise arrives as a paragraph per field."""
    problems = error.errors()
    if not problems:  # pragma: no cover - pydantic always reports at least one
        return "no detail"
    first = problems[0]
    location = ".".join(str(part) for part in first["loc"]) or "profile"
    return f"{location}: {first['msg']}"
