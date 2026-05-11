# SpecCheck Report: parse_date

## Summary
- Mode: `spec_plus_implementation`
- Target: `parse_date(value: 'str | None', assume_utc: 'bool' = True) -> 'str | None'`
- Cases: 12 checked, 7 disagreement(s), 0 expected-result violation(s)
- Confidence: exploratory (0 high-confidence finding(s))

## Ambiguity Analysis
- **date-only parsing semantics** (3): Date-only input semantics differ from datetime input semantics and need an explicit contract. Example: `args=['2024-01-02'], kwargs={}`
- **timezone handling** (2): Timezone handling differs across plausible implementations. Example: `args=['2024-01-02T03:04:05Z'], kwargs={}`
- **baseline behavior** (1): Behavior around baseline behavior appears underspecified. Example: `args=['2024-01-02T03:04:05', True], kwargs={}`
- **None/null handling** (1): None/null handling is not pinned down by tests or spec text. Example: `args=[None, True], kwargs={}`
- **exception behavior** (1): Behavior around exception behavior appears underspecified. Example: `args=[None, True], kwargs={}`

## Suggested Tests
### Add regression for parse_date date-only parsing semantics
- Confidence: likely ambiguity (0.6)
- Why it matters: date-only parsing semantics produced different plausible outputs, which is exactly where regressions and review confusion tend to hide.
- Trigger: args=['2024-01-02', True], kwargs={} split candidates: drop_timezone_output -> value:'2024-01-02T00:00:00'; target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_bool_operator_flip,ast_string_empty_boundary -> value:'2024-01-02T00:00:00+00:00'; ast_numeric_plus_one -> value:'2024-01-02T01:01:01+00:00'; ast_compare_boundary_flip,ast_numeric_minus_one -> value:None
- Likely failure modes: midnight default and timezone attachment

```python
from date_utils import parse_date

result = parse_date(*['2024-01-02', True], **{})
assert repr(result) == "'2024-01-02T00:00:00+00:00'"
```

### Add regression for parse_date date-only parsing semantics
- Confidence: likely ambiguity (0.6)
- Why it matters: date-only parsing semantics produced different plausible outputs, which is exactly where regressions and review confusion tend to hide.
- Trigger: args=['2024-02-29', True], kwargs={} split candidates: drop_timezone_output -> value:'2024-02-29T00:00:00'; target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_bool_operator_flip,ast_string_empty_boundary -> value:'2024-02-29T00:00:00+00:00'; ast_numeric_plus_one -> value:'2024-02-29T01:01:01+00:00'; ast_compare_boundary_flip,ast_numeric_minus_one -> value:None
- Likely failure modes: midnight default and timezone attachment

```python
from date_utils import parse_date

result = parse_date(*['2024-02-29', True], **{})
assert repr(result) == "'2024-02-29T00:00:00+00:00'"
```

### Add regression for parse_date baseline behavior
- Confidence: likely ambiguity (0.6)
- Why it matters: baseline behavior produced different plausible outputs, which is exactly where regressions and review confusion tend to hide.
- Trigger: args=['2024-01-02T03:04:05', True], kwargs={} split candidates: casefold_string_inputs -> value:'2024-01-02T00:00:00+00:00'; drop_timezone_output -> value:'2024-01-02T03:04:05'; target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_bool_operator_flip,ast_numeric_plus_one,ast_numeric_minus_one,ast_string_empty_boundary -> value:'2024-01-02T03:04:05+00:00'; ast_compare_boundary_flip -> value:None
- Likely failure modes: underspecified edge-case semantics

```python
from date_utils import parse_date

result = parse_date(*['2024-01-02T03:04:05', True], **{})
assert repr(result) == "'2024-01-02T03:04:05+00:00'"
```

### Add regression for parse_date timezone handling
- Confidence: likely ambiguity (0.6)
- Why it matters: timezone handling produced different plausible outputs, which is exactly where regressions and review confusion tend to hide.
- Trigger: args=['2024-01-02T03:04:05+0000', True], kwargs={} split candidates: casefold_string_inputs -> value:'2024-01-02T00:00:00+00:00'; drop_timezone_output -> value:'2024-01-02T03:04:05'; target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_bool_operator_flip,ast_numeric_plus_one,ast_numeric_minus_one,ast_string_empty_boundary -> value:'2024-01-02T03:04:05+00:00'; ast_compare_boundary_flip -> value:None
- Likely failure modes: naive vs timezone-aware values

```python
from date_utils import parse_date

result = parse_date(*['2024-01-02T03:04:05+0000', True], **{})
assert repr(result) == "'2024-01-02T03:04:05+00:00'"
```

### Add regression for parse_date None/null handling
- Confidence: likely ambiguity (0.6)
- Why it matters: None/null handling produced different plausible outputs, which is exactly where regressions and review confusion tend to hide.
- Trigger: args=[None, True], kwargs={} split candidates: ast_compare_boundary_flip -> error:AttributeError; none_is_invalid -> error:TypeError; target_implementation,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,drop_timezone_output,ast_bool_operator_flip,ast_numeric_plus_one,ast_numeric_minus_one,ast_string_empty_boundary -> value:None
- Likely failure modes: silent None coercion vs explicit rejection, exception type drift

```python
from date_utils import parse_date

result = parse_date(*[None, True], **{})
assert repr(result) == 'None'
```


## Minimal Counterexamples
- `args=['2024-01-02'], kwargs={}` -> value:'2024-01-02T00:00:00'=drop_timezone_output; value:'2024-01-02T00:00:00+00:00'=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_bool_operator_flip,ast_string_empty_boundary; value:'2024-01-02T01:01:01+00:00'=ast_numeric_plus_one; value:None=ast_compare_boundary_flip,ast_numeric_minus_one [candidate rejected by provided tests]
- `args=['2024-01-02T03:04:05Z'], kwargs={}` -> value:'2024-01-02T03:04:05'=drop_timezone_output; value:'2024-01-02T03:04:05+00:00'=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_bool_operator_flip,ast_string_empty_boundary; value:None=casefold_string_inputs,ast_compare_boundary_flip,ast_numeric_plus_one,ast_numeric_minus_one [candidate rejected by provided tests]
- `args=['2024-01-02', True], kwargs={}` -> value:'2024-01-02T00:00:00'=drop_timezone_output; value:'2024-01-02T00:00:00+00:00'=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_bool_operator_flip,ast_string_empty_boundary; value:'2024-01-02T01:01:01+00:00'=ast_numeric_plus_one; value:None=ast_compare_boundary_flip,ast_numeric_minus_one [likely ambiguity]
- `args=['2024-02-29', True], kwargs={}` -> value:'2024-02-29T00:00:00'=drop_timezone_output; value:'2024-02-29T00:00:00+00:00'=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_bool_operator_flip,ast_string_empty_boundary; value:'2024-02-29T01:01:01+00:00'=ast_numeric_plus_one; value:None=ast_compare_boundary_flip,ast_numeric_minus_one [likely ambiguity]
- `args=['2024-01-02T03:04:05', True], kwargs={}` -> value:'2024-01-02T00:00:00+00:00'=casefold_string_inputs; value:'2024-01-02T03:04:05'=drop_timezone_output; value:'2024-01-02T03:04:05+00:00'=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_bool_operator_flip,ast_numeric_plus_one,ast_numeric_minus_one,ast_string_empty_boundary; value:None=ast_compare_boundary_flip [likely ambiguity]
- `args=['2024-01-02T03:04:05+0000', True], kwargs={}` -> value:'2024-01-02T00:00:00+00:00'=casefold_string_inputs; value:'2024-01-02T03:04:05'=drop_timezone_output; value:'2024-01-02T03:04:05+00:00'=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_bool_operator_flip,ast_numeric_plus_one,ast_numeric_minus_one,ast_string_empty_boundary; value:None=ast_compare_boundary_flip [likely ambiguity]
- `args=[None, True], kwargs={}` -> error:AttributeError=ast_compare_boundary_flip; error:TypeError=none_is_invalid; value:None=target_implementation,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,drop_timezone_output,ast_bool_operator_flip,ast_numeric_plus_one,ast_numeric_minus_one,ast_string_empty_boundary [likely ambiguity]

## Candidate Signal
- `ast_compare_boundary_flip` (boundary_condition_change): 2 expected mismatch(es), 7 minority output(s), 1 error(s)
- `drop_timezone_output` (timezone_handling_change): 2 expected mismatch(es), 6 minority output(s), 0 error(s)
- `ast_numeric_plus_one` (off_by_one_change): 2 expected mismatch(es), 4 minority output(s), 0 error(s)
- `ast_numeric_minus_one` (off_by_one_change): 2 expected mismatch(es), 4 minority output(s), 0 error(s)
- `casefold_string_inputs` (unicode_case_change): 1 expected mismatch(es), 3 minority output(s), 0 error(s)
- `none_is_invalid` (none_handling_change): 0 expected mismatch(es), 1 minority output(s), 1 error(s)
- `target_implementation` (real_implementation): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `none_as_empty_string` (none_handling_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `strip_string_inputs` (whitespace_normalization_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `ascii_fold_string_output` (unicode_normalization_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `sort_collection_output` (ordering_instability_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `dedupe_sequence_output` (deduplication_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `round_float_output` (float_precision_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `ast_bool_operator_flip` (boolean_logic_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `ast_string_empty_boundary` (edge_case_handling_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
