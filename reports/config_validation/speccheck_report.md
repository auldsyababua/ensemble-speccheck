# SpecCheck Report: validate_config

## Summary
- Mode: `spec_plus_implementation`
- Target: `validate_config(config: 'dict[str, object] | None') -> 'dict[str, object]'`
- Cases: 10 checked, 10 disagreement(s), 0 expected-result violation(s)
- Confidence: exploratory (0 high-confidence finding(s))

## Ambiguity Analysis
- **baseline behavior** (7): Behavior around baseline behavior appears underspecified. Example: `args=[{'host': ' api.local '}], kwargs={}`
- **None/null handling** (2): None/null handling is not pinned down by tests or spec text. Example: `args=[{'timeout': None}], kwargs={}`
- **exception behavior** (2): Behavior around exception behavior appears underspecified. Example: `args=[{'timeout': None}], kwargs={}`
- **empty value handling** (1): Behavior around empty value handling appears underspecified. Example: `args=[{'host': '', 'port': 0}], kwargs={}`

## Suggested Tests
### Add regression for validate_config None/null handling
- Confidence: likely ambiguity (0.6)
- Why it matters: None/null handling produced different plausible outputs, which is exactly where regressions and review confusion tend to hide.
- Trigger: args=[{'timeout': None}], kwargs={} split candidates: ast_bool_operator_flip -> error:AttributeError; none_is_invalid -> error:TypeError; ast_compare_boundary_flip -> value:{'errors': ['config required'], 'normalized': {}, 'ok': False}; ast_numeric_minus_one -> value:{'errors': ['host required', 'timeout must be positive'], 'normalized': {'debug': False, 'port': 79}, 'ok': False}; target_implementation,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,drop_timezone_output -> value:{'errors': ['host required', 'timeout must be positive'], 'normalized': {'debug': False, 'port': 80}, 'ok': False}; ast_numeric_plus_one -> value:{'errors': ['host required', 'timeout must be positive'], 'normalized': {'debug': False, 'port': 81}, 'ok': False}
- Likely failure modes: silent None coercion vs explicit rejection, exception type drift

```python
from config_validation import validate_config

result = validate_config(*[{'timeout': None}], **{})
assert repr(result) == "{'errors': ['host required', 'timeout must be positive'], 'normalized': {'debug': False, 'port': 80}, 'ok': False}"
```

### Add regression for validate_config None/null handling
- Confidence: likely ambiguity (0.6)
- Why it matters: None/null handling produced different plausible outputs, which is exactly where regressions and review confusion tend to hide.
- Trigger: args=[None], kwargs={} split candidates: none_as_empty_string,ast_compare_boundary_flip -> error:AttributeError; none_is_invalid -> error:TypeError; target_implementation,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,drop_timezone_output,ast_bool_operator_flip,ast_numeric_plus_one,ast_numeric_minus_one -> value:{'errors': ['config required'], 'normalized': {}, 'ok': False}
- Likely failure modes: silent None coercion vs explicit rejection, exception type drift

```python
from config_validation import validate_config

result = validate_config(*[None], **{})
assert repr(result) == "{'errors': ['config required'], 'normalized': {}, 'ok': False}"
```


## Minimal Counterexamples
- `args=[{'timeout': None}], kwargs={}` -> error:AttributeError=ast_bool_operator_flip; error:TypeError=none_is_invalid; value:{'errors': ['config required'], 'normalized': {}, 'ok': False}=ast_compare_boundary_flip; value:{'errors': ['host required', 'timeout must be positive'], 'normalized': {'debug': False, 'port': 79}, 'ok': False}=ast_numeric_minus_one; value:{'errors': ['host required', 'timeout must be positive'], 'normalized': {'debug': False, 'port': 80}, 'ok': False}=target_implementation,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,drop_timezone_output; value:{'errors': ['host required', 'timeout must be positive'], 'normalized': {'debug': False, 'port': 81}, 'ok': False}=ast_numeric_plus_one [likely ambiguity]
- `args=[None], kwargs={}` -> error:AttributeError=none_as_empty_string,ast_compare_boundary_flip; error:TypeError=none_is_invalid; value:{'errors': ['config required'], 'normalized': {}, 'ok': False}=target_implementation,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,drop_timezone_output,ast_bool_operator_flip,ast_numeric_plus_one,ast_numeric_minus_one [likely ambiguity]
- `args=[{'host': ' api.local '}], kwargs={}` -> error:AttributeError=ast_bool_operator_flip; value:{'errors': ['config required'], 'normalized': {}, 'ok': False}=ast_compare_boundary_flip; value:{'errors': [], 'normalized': {'debug': False, 'host': 'api.local', 'port': 79, 'timeout': 30.0}, 'ok': True}=ast_numeric_minus_one; value:{'errors': [], 'normalized': {'debug': False, 'host': 'api.local', 'port': 80, 'timeout': 30.0}, 'ok': True}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,drop_timezone_output; value:{'errors': [], 'normalized': {'debug': False, 'host': 'api.local', 'port': 81, 'timeout': 30.0}, 'ok': True}=ast_numeric_plus_one [candidate rejected by provided tests]
- `args=[{'host': 'api.local', 'port': '8080'}], kwargs={}` -> value:{'errors': ['config required'], 'normalized': {}, 'ok': False}=ast_compare_boundary_flip; value:{'errors': [], 'normalized': {'debug': False, 'host': 'api.local', 'port': 8080, 'timeout': 30.0}, 'ok': True}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,drop_timezone_output,ast_bool_operator_flip,ast_numeric_plus_one,ast_numeric_minus_one [candidate rejected by provided tests]
- `args=[{'host': 'api.local', 'port': 0}], kwargs={}` -> error:AttributeError=ast_bool_operator_flip; value:{'errors': ['config required'], 'normalized': {}, 'ok': False}=ast_compare_boundary_flip; value:{'errors': ['port must be 1..65535'], 'normalized': {'debug': False, 'host': 'api.local', 'timeout': 30.0}, 'ok': False}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,drop_timezone_output,ast_numeric_plus_one; value:{'errors': [], 'normalized': {'debug': False, 'host': 'api.local', 'port': 0, 'timeout': 30.0}, 'ok': True}=ast_numeric_minus_one [candidate rejected by provided tests]
- `args=[{}], kwargs={}` -> error:AttributeError=ast_bool_operator_flip; value:{'errors': ['config required'], 'normalized': {}, 'ok': False}=ast_compare_boundary_flip; value:{'errors': ['host required'], 'normalized': {'debug': False, 'port': 79, 'timeout': 30.0}, 'ok': False}=ast_numeric_minus_one; value:{'errors': ['host required'], 'normalized': {'debug': False, 'port': 80, 'timeout': 30.0}, 'ok': False}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,drop_timezone_output; value:{'errors': ['host required'], 'normalized': {'debug': False, 'port': 81, 'timeout': 30.0}, 'ok': False}=ast_numeric_plus_one [weak disagreement]
- `args=[{'host': 'localhost', 'port': 8080, 'debug': False}], kwargs={}` -> error:AttributeError=ast_bool_operator_flip; value:{'errors': ['config required'], 'normalized': {}, 'ok': False}=ast_compare_boundary_flip; value:{'errors': [], 'normalized': {'debug': False, 'host': 'localhost', 'port': 8080, 'timeout': 30.0}, 'ok': True}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,drop_timezone_output,ast_numeric_plus_one,ast_numeric_minus_one [weak disagreement]
- `args=[{'host': '', 'port': 0}], kwargs={}` -> error:AttributeError=ast_bool_operator_flip; value:{'errors': ['config required'], 'normalized': {}, 'ok': False}=ast_compare_boundary_flip; value:{'errors': ['host required', 'port must be 1..65535'], 'normalized': {'debug': False, 'timeout': 30.0}, 'ok': False}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,drop_timezone_output,ast_numeric_plus_one; value:{'errors': ['host required'], 'normalized': {'debug': False, 'port': 0, 'timeout': 30.0}, 'ok': False}=ast_numeric_minus_one [weak disagreement]
- `args=[{'host': 'localhost', 'port': '8080'}], kwargs={}` -> value:{'errors': ['config required'], 'normalized': {}, 'ok': False}=ast_compare_boundary_flip; value:{'errors': [], 'normalized': {'debug': False, 'host': 'localhost', 'port': 8080, 'timeout': 30.0}, 'ok': True}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,drop_timezone_output,ast_bool_operator_flip,ast_numeric_plus_one,ast_numeric_minus_one [weak disagreement]
- `args=[{'host': 'localhost', 'port': 65536}], kwargs={}` -> error:AttributeError=ast_bool_operator_flip; value:{'errors': ['config required'], 'normalized': {}, 'ok': False}=ast_compare_boundary_flip; value:{'errors': ['port must be 1..65535'], 'normalized': {'debug': False, 'host': 'localhost', 'timeout': 30.0}, 'ok': False}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,drop_timezone_output,ast_numeric_minus_one; value:{'errors': [], 'normalized': {'debug': False, 'host': 'localhost', 'port': 65536, 'timeout': 30.0}, 'ok': True}=ast_numeric_plus_one [weak disagreement]

## Candidate Signal
- `ast_compare_boundary_flip` (boundary_condition_change): 3 expected mismatch(es), 10 minority output(s), 1 error(s)
- `ast_bool_operator_flip` (boolean_logic_change): 2 expected mismatch(es), 7 minority output(s), 7 error(s)
- `ast_numeric_minus_one` (off_by_one_change): 2 expected mismatch(es), 5 minority output(s), 0 error(s)
- `ast_numeric_plus_one` (off_by_one_change): 1 expected mismatch(es), 4 minority output(s), 0 error(s)
- `none_is_invalid` (none_handling_change): 0 expected mismatch(es), 2 minority output(s), 2 error(s)
- `none_as_empty_string` (none_handling_change): 0 expected mismatch(es), 1 minority output(s), 1 error(s)
- `target_implementation` (real_implementation): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `strip_string_inputs` (whitespace_normalization_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `casefold_string_inputs` (unicode_case_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `ascii_fold_string_output` (unicode_normalization_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `sort_collection_output` (ordering_instability_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `dedupe_sequence_output` (deduplication_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `round_float_output` (float_precision_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `drop_timezone_output` (timezone_handling_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
