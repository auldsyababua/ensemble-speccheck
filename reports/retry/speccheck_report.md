# SpecCheck Report: compute_backoff_delays

## Summary
- Mode: `spec_plus_implementation`
- Target: `compute_backoff_delays(max_attempts: 'int', base_delay: 'float' = 0.1, factor: 'float' = 2.0, max_delay: 'float' = 5.0) -> 'list[float]'`
- Cases: 75 checked, 20 disagreement(s), 0 expected-result violation(s)
- Confidence: exploratory (0 high-confidence finding(s))

## Ambiguity Analysis
- **numeric boundary condition** (14): Boundary conditions around zero, one, or negative values need direct tests. Example: `args=[5, 1.0, 3.0, 2.0], kwargs={}`
- **deduplication behavior** (4): Ordering and duplicate preservation differ across plausible outputs. Example: `args=[5, 1.0, 3.0, 2.0], kwargs={}`
- **baseline behavior** (4): Behavior around baseline behavior appears underspecified. Example: `args=[2, 1.2345, 2.0, 5.0], kwargs={}`
- **exception behavior** (4): Behavior around exception behavior appears underspecified. Example: `args=[3, 0], kwargs={}`

## Suggested Tests
### Add regression for compute_backoff_delays deduplication behavior
- Confidence: likely ambiguity (0.6)
- Why it matters: deduplication behavior produced different plausible outputs, which is exactly where regressions and review confusion tend to hide.
- Trigger: args=[10, 0.1, 2.0, 5.0], kwargs={} split candidates: ast_numeric_plus_one -> error:ValueError; ast_numeric_minus_one -> value:[0.1, 0.2, 0.4, 0.8, 1.6, 3.2, 5.0, 5.0, 5.0, 5.0]; target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,round_float_output,ast_compare_boundary_flip,ast_bool_operator_flip -> value:[0.1, 0.2, 0.4, 0.8, 1.6, 3.2, 5.0, 5.0, 5.0]; dedupe_sequence_output -> value:[0.1, 0.2, 0.4, 0.8, 1.6, 3.2, 5.0]
- Likely failure modes: underspecified edge-case semantics

```python
from retry import compute_backoff_delays

result = compute_backoff_delays(*[10, 0.1, 2.0, 5.0], **{})
assert repr(result) == '[0.1, 0.2, 0.4, 0.8, 1.6, 3.2, 5.0, 5.0, 5.0]'
```

### Add regression for compute_backoff_delays baseline behavior
- Confidence: likely ambiguity (0.6)
- Why it matters: baseline behavior produced different plausible outputs, which is exactly where regressions and review confusion tend to hide.
- Trigger: args=[2, 1.2345, 2.0, 5.0], kwargs={} split candidates: ast_numeric_minus_one -> value:[1.2345, 2.469]; target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,ast_compare_boundary_flip,ast_bool_operator_flip -> value:[1.2345]; round_float_output -> value:[1.23]; ast_numeric_plus_one -> value:[]
- Likely failure modes: underspecified edge-case semantics

```python
from retry import compute_backoff_delays

result = compute_backoff_delays(*[2, 1.2345, 2.0, 5.0], **{})
assert repr(result) == '[1.2345]'
```


## Minimal Counterexamples
- `args=[5, 1.0, 3.0, 2.0], kwargs={}` -> error:ValueError=ast_numeric_plus_one; value:[1.0, 2.0, 2.0, 2.0, 2.0]=ast_numeric_minus_one; value:[1.0, 2.0, 2.0, 2.0]=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,round_float_output,ast_compare_boundary_flip,ast_bool_operator_flip; value:[1.0, 2.0]=dedupe_sequence_output [candidate rejected by provided tests]
- `args=[10, 0.1, 2.0, 5.0], kwargs={}` -> error:ValueError=ast_numeric_plus_one; value:[0.1, 0.2, 0.4, 0.8, 1.6, 3.2, 5.0, 5.0, 5.0, 5.0]=ast_numeric_minus_one; value:[0.1, 0.2, 0.4, 0.8, 1.6, 3.2, 5.0, 5.0, 5.0]=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,round_float_output,ast_compare_boundary_flip,ast_bool_operator_flip; value:[0.1, 0.2, 0.4, 0.8, 1.6, 3.2, 5.0]=dedupe_sequence_output [likely ambiguity]
- `args=[2, 1.2345, 2.0, 5.0], kwargs={}` -> value:[1.2345, 2.469]=ast_numeric_minus_one; value:[1.2345]=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,ast_compare_boundary_flip,ast_bool_operator_flip; value:[1.23]=round_float_output; value:[]=ast_numeric_plus_one [likely ambiguity]
- `args=[3], kwargs={}` -> error:ValueError=ast_numeric_plus_one; value:[0.1, 0.2, 0.4]=ast_numeric_minus_one; value:[0.1, 0.2]=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_compare_boundary_flip,ast_bool_operator_flip [candidate rejected by provided tests]
- `args=[1], kwargs={}` -> value:[0.1]=ast_numeric_minus_one; value:[]=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_compare_boundary_flip,ast_bool_operator_flip,ast_numeric_plus_one [candidate rejected by provided tests]
- `args=[3, 0], kwargs={}` -> error:ValueError=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_numeric_plus_one; value:[0, 0.0, 0.0]=ast_numeric_minus_one; value:[0, 0.0]=ast_compare_boundary_flip,ast_bool_operator_flip [candidate rejected by provided tests]
- `args=[1, 0.1, 2.0, 5.0], kwargs={}` -> value:[0.1]=ast_numeric_minus_one; value:[]=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_compare_boundary_flip,ast_bool_operator_flip,ast_numeric_plus_one [weak disagreement]
- `args=[2, 0.1, 2.0, 5.0], kwargs={}` -> value:[0.1, 0.2]=ast_numeric_minus_one; value:[0.1]=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_compare_boundary_flip,ast_bool_operator_flip; value:[]=ast_numeric_plus_one [weak disagreement]
- `args=[3, 0.1, 2.0, 5.0], kwargs={}` -> error:ValueError=ast_numeric_plus_one; value:[0.1, 0.2, 0.4]=ast_numeric_minus_one; value:[0.1, 0.2]=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_compare_boundary_flip,ast_bool_operator_flip [weak disagreement]
- `args=[1, 1.0, 2.0, 5.0], kwargs={}` -> value:[1.0]=ast_numeric_minus_one; value:[]=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_compare_boundary_flip,ast_bool_operator_flip,ast_numeric_plus_one [weak disagreement]
- `args=[1, -1.0, 2.0, 5.0], kwargs={}` -> error:ValueError=ast_compare_boundary_flip,ast_numeric_minus_one; value:[]=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_bool_operator_flip,ast_numeric_plus_one [weak disagreement]
- `args=[1, 1.2345, 2.0, 5.0], kwargs={}` -> value:[1.2345]=ast_numeric_minus_one; value:[]=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_compare_boundary_flip,ast_bool_operator_flip,ast_numeric_plus_one [weak disagreement]

## Candidate Signal
- `ast_numeric_minus_one` (off_by_one_change): 4 expected mismatch(es), 18 minority output(s), 4 error(s)
- `ast_numeric_plus_one` (off_by_one_change): 2 expected mismatch(es), 11 minority output(s), 5 error(s)
- `ast_compare_boundary_flip` (boundary_condition_change): 1 expected mismatch(es), 6 minority output(s), 8 error(s)
- `ast_bool_operator_flip` (boolean_logic_change): 1 expected mismatch(es), 4 minority output(s), 0 error(s)
- `dedupe_sequence_output` (deduplication_change): 1 expected mismatch(es), 2 minority output(s), 4 error(s)
- `round_float_output` (float_precision_change): 0 expected mismatch(es), 1 minority output(s), 4 error(s)
- `target_implementation` (real_implementation): 0 expected mismatch(es), 0 minority output(s), 4 error(s)
- `none_is_invalid` (none_handling_change): 0 expected mismatch(es), 0 minority output(s), 4 error(s)
- `none_as_empty_string` (none_handling_change): 0 expected mismatch(es), 0 minority output(s), 4 error(s)
- `strip_string_inputs` (whitespace_normalization_change): 0 expected mismatch(es), 0 minority output(s), 4 error(s)
- `casefold_string_inputs` (unicode_case_change): 0 expected mismatch(es), 0 minority output(s), 4 error(s)
- `ascii_fold_string_output` (unicode_normalization_change): 0 expected mismatch(es), 0 minority output(s), 4 error(s)
- `sort_collection_output` (ordering_instability_change): 0 expected mismatch(es), 0 minority output(s), 4 error(s)
