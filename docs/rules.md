# Rules

A rules file maps change types to severities. The engine evaluates `major` first, then
`minor`, then `patch`, and the first rule that matches a change assigns its severity. The
strongest severity found across all changes becomes the suggested bump; changes that match
no rule are reported as unclassified and do not affect the bump.

```yaml
major:
  - column_removed
  - row_count_decrease_greater_than: 20

minor:
  - column_added

patch:
  - nulls_fixed
```

Pass a file with `--rules custom.yaml` to replace the bundled defaults entirely, and run
`datasemver rules custom.yaml` to check how it was parsed.

## Change types

| Rule | Fires when |
| --- | --- |
| `column_added` | A column exists only in the new dataset |
| `column_removed` | A column exists only in the old dataset |
| `column_renamed` | A removed and an added column match by name and value similarity |
| `type_changed_incompatible` | A column changed to an unrelated type, e.g. `int64` to `string` |
| `type_changed_compatible` | A column widened along `bool` → `int64` → `float64` |
| `row_count_increased` | The new dataset has more rows |
| `row_count_decreased` | The new dataset has fewer rows |
| `nulls_fixed` | The null ratio of a column dropped by more than 1 point |
| `nulls_introduced` | The null ratio of a column grew by more than 1 point |
| `new_category_added` | A categorical column gained values |
| `category_removed` | A categorical column lost values |
| `cardinality_changed` | The share of distinct values of a column moved by more than 10 points |
| `distribution_shift` | A numeric or datetime column's whole distribution moved: a KS statistic of at least 0.1, and above what two identical samples of that size would produce |
| `category_balance_shift` | A categorical column's proportions moved: a PSI of at least 0.1, over at least 30 rows. Columns with more distinct values than are tracked individually are compared with their tail summed into one bucket |
| `minor_stat_change` | A numeric mean moved by more than 1% without the distribution moving |
| `rows_modified` | Rows present in both versions changed value; only with `--key` |
| `rows_replaced` | Rows were added or removed, matched on the key; only with `--key` |

A column is treated as categorical when it holds at most 200 distinct values and its
distinct values cover at most half of its non-null rows. Contiguous integer keys are
excluded from the numeric statistics, since their mean carries no business meaning.

## Threshold rules

These accept a numeric limit and match only when the metric is strictly above it.

| Rule | Metric |
| --- | --- |
| `row_count_decrease_greater_than` | Percentage of rows lost |
| `row_count_increase_greater_than` | Percentage of rows gained |
| `null_ratio_increase_greater_than` | Points of null ratio gained by a column |
| `null_ratio_decrease_greater_than` | Points of null ratio lost by a column |
| `mean_shift_greater_than` | Percentage the mean of a numeric column moved |
| `ks_statistic_greater_than` | Kolmogorov-Smirnov statistic between the two distributions, 0 to 1 |
| `psi_greater_than` | Population Stability Index of a categorical column: 0.1 unstable, 0.25 no longer the same population |
| `rows_modified_greater_than` | Percentage of the rows present in both that changed value |
| `rows_replaced_greater_than` | Percentage of the new dataset that was added or removed |
| `cardinality_change_greater_than` | Percentage the distinct value count moved |

Combine a threshold rule with its plain counterpart to get a fallback severity:

```yaml
major:
  - row_count_decrease_greater_than: 20
minor:
  - row_count_decreased
```

## Scoping a rule to columns

Any rule about a column takes a `columns` list, which is what turns a rule set into a contract
about particular data rather than one sensitivity applied everywhere:

```yaml
major:
  - column_removed
  - nulls_introduced: {columns: [user_id, email]}   # these two, never
minor:
  - nulls_introduced                                 # anywhere else, tolerable
  - mean_shift_greater_than: {threshold: 20, columns: [amount]}

ignore:
  - distribution_shift: {columns: [ingested_at, loaded_at]}
```

`ignore` is not a severity. A change it names is still detected and still reported, and is
left unclassified so it contributes nothing to the bump: "this was expected" and "nothing
happened" are different answers, and only one of them is true.

Without column scoping the only way to tolerate a column that drifts by design is to raise the
threshold for every column at once, which spends the signal everywhere to silence it in one
place.

The rules about the whole dataset, `row_count_*`, `rows_modified*` and `rows_replaced*`, have
no column to match, so they refuse a `columns` list rather than become rules that never fire.

An unknown rule name, an unknown severity, a threshold on a rule that does not take one, or a
`columns` written as a bare string instead of a list raises an error instead of being silently
ignored. So does a rules file with no rules, or with nothing but an `ignore` list: it would
classify nothing, and `--fail-on` could never fire. A rule written identically under two
severities is refused too; the same rule with a different threshold or different columns under
each severity is how tiers are written, and stays valid.
