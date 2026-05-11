# SpecCheck Report: parse_querystring

## Summary
- Mode: `spec_plus_implementation`
- Target: `parse_querystring(query: 'str | None', keep_blank: 'bool' = False) -> 'dict[str, object]'`
- Cases: 16 checked, 13 disagreement(s), 0 expected-result violation(s)
- Confidence: exploratory (0 high-confidence finding(s))

## Ambiguity Analysis
- **querystring parsing semantics** (11): Repeated keys, blank values, and percent-decoding need explicit querystring semantics. Example: `args=['a=1&a=2'], kwargs={}`
- **None/null handling** (2): None/null handling is not pinned down by tests or spec text. Example: `args=[None], kwargs={}`
- **exception behavior** (2): Behavior around exception behavior appears underspecified. Example: `args=[None], kwargs={}`
- **deduplication behavior** (1): Ordering and duplicate preservation differ across plausible outputs. Example: `args=['a=1&a=1'], kwargs={}`

## Suggested Tests
### Add regression for parse_querystring querystring parsing semantics
- Confidence: likely ambiguity (0.6)
- Why it matters: querystring parsing semantics produced different plausible outputs, which is exactly where regressions and review confusion tend to hide.
- Trigger: args=['a=1&a=2', False], kwargs={} split candidates: first_value_for_lists_output -> value:{'a': '1'}; target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_numeric_plus_one,ast_numeric_minus_one -> value:{'a': ['1', '2']}; ast_compare_boundary_flip -> value:{}
- Likely failure modes: first-value vs multi-value parsing

```python
from querystring_utils import parse_querystring

result = parse_querystring(*['a=1&a=2', False], **{})
assert repr(result) == "{'a': ['1', '2']}"
```

### Add regression for parse_querystring querystring parsing semantics
- Confidence: likely ambiguity (0.6)
- Why it matters: querystring parsing semantics produced different plausible outputs, which is exactly where regressions and review confusion tend to hide.
- Trigger: args=['weird=%ZZ', False], kwargs={} split candidates: target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,first_value_for_lists_output,ast_numeric_plus_one,ast_numeric_minus_one -> value:{'weird': '%ZZ'}; casefold_string_inputs -> value:{'weird': '%zz'}; ast_compare_boundary_flip -> value:{}
- Likely failure modes: first-value vs multi-value parsing

```python
from querystring_utils import parse_querystring

result = parse_querystring(*['weird=%ZZ', False], **{})
assert repr(result) == "{'weird': '%ZZ'}"
```

### Add regression for parse_querystring None/null handling
- Confidence: likely ambiguity (0.6)
- Why it matters: None/null handling produced different plausible outputs, which is exactly where regressions and review confusion tend to hide.
- Trigger: args=[None, False], kwargs={} split candidates: ast_compare_boundary_flip -> error:AttributeError; none_is_invalid -> error:TypeError; target_implementation,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,first_value_for_lists_output,ast_numeric_plus_one,ast_numeric_minus_one -> value:{}
- Likely failure modes: silent None coercion vs explicit rejection, exception type drift

```python
from querystring_utils import parse_querystring

result = parse_querystring(*[None, False], **{})
assert repr(result) == '{}'
```

### Add regression for parse_querystring querystring parsing semantics
- Confidence: likely ambiguity (0.6)
- Why it matters: querystring parsing semantics produced different plausible outputs, which is exactly where regressions and review confusion tend to hide.
- Trigger: args=['a=1&a=2', True], kwargs={} split candidates: first_value_for_lists_output -> value:{'a': '1'}; target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_numeric_plus_one,ast_numeric_minus_one -> value:{'a': ['1', '2']}; ast_compare_boundary_flip -> value:{}
- Likely failure modes: first-value vs multi-value parsing

```python
from querystring_utils import parse_querystring

result = parse_querystring(*['a=1&a=2', True], **{})
assert repr(result) == "{'a': ['1', '2']}"
```


## Minimal Counterexamples
- `args=['a=1&a=2'], kwargs={}` -> value:{'a': '1'}=first_value_for_lists_output; value:{'a': ['1', '2']}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_numeric_plus_one,ast_numeric_minus_one; value:{}=ast_compare_boundary_flip [candidate rejected by provided tests]
- `args=['a=1&a=1'], kwargs={}` -> value:{'a': '1'}=first_value_for_lists_output; value:{'a': ['1', '1']}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,round_float_output,ast_numeric_plus_one,ast_numeric_minus_one; value:{'a': ['1']}=dedupe_sequence_output; value:{}=ast_compare_boundary_flip [candidate rejected by provided tests]
- `args=[None], kwargs={}` -> error:AttributeError=ast_compare_boundary_flip; error:TypeError=none_is_invalid; value:{}=target_implementation,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,first_value_for_lists_output,ast_numeric_plus_one,ast_numeric_minus_one [candidate rejected by provided tests]
- `args=['a=1&a=2', False], kwargs={}` -> value:{'a': '1'}=first_value_for_lists_output; value:{'a': ['1', '2']}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_numeric_plus_one,ast_numeric_minus_one; value:{}=ast_compare_boundary_flip [likely ambiguity]
- `args=['weird=%ZZ', False], kwargs={}` -> value:{'weird': '%ZZ'}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,first_value_for_lists_output,ast_numeric_plus_one,ast_numeric_minus_one; value:{'weird': '%zz'}=casefold_string_inputs; value:{}=ast_compare_boundary_flip [likely ambiguity]
- `args=[None, False], kwargs={}` -> error:AttributeError=ast_compare_boundary_flip; error:TypeError=none_is_invalid; value:{}=target_implementation,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,first_value_for_lists_output,ast_numeric_plus_one,ast_numeric_minus_one [likely ambiguity]
- `args=['a=1&a=2', True], kwargs={}` -> value:{'a': '1'}=first_value_for_lists_output; value:{'a': ['1', '2']}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_numeric_plus_one,ast_numeric_minus_one; value:{}=ast_compare_boundary_flip [likely ambiguity]
- `args=['a=1&b=2'], kwargs={}` -> value:{'a': '1', 'b': '2'}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,first_value_for_lists_output,ast_numeric_plus_one,ast_numeric_minus_one; value:{}=ast_compare_boundary_flip [candidate rejected by provided tests]
- `args=['empty=&flag', True], kwargs={}` -> value:{'empty': '', 'flag': ''}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,first_value_for_lists_output,ast_numeric_plus_one,ast_numeric_minus_one; value:{}=ast_compare_boundary_flip [candidate rejected by provided tests]
- `args=['a=1&b=2', False], kwargs={}` -> value:{'a': '1', 'b': '2'}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,first_value_for_lists_output,ast_numeric_plus_one,ast_numeric_minus_one; value:{}=ast_compare_boundary_flip [weak disagreement]
- `args=['q=a+b', False], kwargs={}` -> value:{'q': 'a b'}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,first_value_for_lists_output,ast_numeric_plus_one,ast_numeric_minus_one; value:{}=ast_compare_boundary_flip [weak disagreement]
- `args=['q=a%20b', False], kwargs={}` -> value:{'q': 'a b'}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,first_value_for_lists_output,ast_numeric_plus_one,ast_numeric_minus_one; value:{}=ast_compare_boundary_flip [weak disagreement]

## Candidate Signal
- `ast_compare_boundary_flip` (boundary_condition_change): 5 expected mismatch(es), 13 minority output(s), 2 error(s)
- `first_value_for_lists_output` (querystring_semantics_change): 2 expected mismatch(es), 4 minority output(s), 0 error(s)
- `none_is_invalid` (none_handling_change): 1 expected mismatch(es), 2 minority output(s), 2 error(s)
- `dedupe_sequence_output` (deduplication_change): 1 expected mismatch(es), 1 minority output(s), 0 error(s)
- `casefold_string_inputs` (unicode_case_change): 0 expected mismatch(es), 1 minority output(s), 0 error(s)
- `target_implementation` (real_implementation): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `none_as_empty_string` (none_handling_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `strip_string_inputs` (whitespace_normalization_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `ascii_fold_string_output` (unicode_normalization_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `sort_collection_output` (ordering_instability_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `round_float_output` (float_precision_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `ast_numeric_plus_one` (off_by_one_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
- `ast_numeric_minus_one` (off_by_one_change): 0 expected mismatch(es), 0 minority output(s), 0 error(s)
