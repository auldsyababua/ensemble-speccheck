# SpecCheck Report: parse_url

## Summary
- Mode: `spec_plus_implementation`
- Target: `parse_url(url: 'str') -> 'dict[str, object]'`
- Cases: 15 checked, 14 disagreement(s), 0 expected-result violation(s)
- Confidence: exploratory (0 high-confidence finding(s))

## Ambiguity Analysis
- **repeated or platform separators** (4): Behavior around repeated slashes or platform separators appears underspecified. Example: `args=['HTTP://Example.COM:80/A'], kwargs={}`
- **baseline behavior** (4): Behavior around baseline behavior appears underspecified. Example: `args=['example.com/a'], kwargs={}`
- **trailing separator semantics** (2): Behavior around trailing separator semantics appears underspecified. Example: `args=['/'], kwargs={}`
- **dot segment semantics** (2): Behavior around dot segment semantics appears underspecified. Example: `args=['a/./b'], kwargs={}`
- **URL parsing semantics** (1): URL normalization choices such as scheme, host casing, and missing schemes need clarification. Example: `args=['HTTP://Example.COM:80/A'], kwargs={}`
- **Unicode handling** (1): Behavior around Unicode handling appears underspecified. Example: `args=['ümlaut/ß'], kwargs={}`
- **None/null handling** (1): None/null handling is not pinned down by tests or spec text. Example: `args=[None], kwargs={}`
- **exception behavior** (1): Behavior around exception behavior appears underspecified. Example: `args=[None], kwargs={}`
- **empty value handling** (1): Behavior around empty value handling appears underspecified. Example: `args=[''], kwargs={}`

## Suggested Tests
### Add regression for parse_url Unicode handling
- Confidence: likely ambiguity (0.6)
- Why it matters: Unicode handling produced different plausible outputs, which is exactly where regressions and review confusion tend to hide.
- Trigger: args=['ümlaut/ß'], kwargs={} split candidates: ast_compare_boundary_flip -> error:TypeError; ast_bool_operator_flip -> value:{'host': '', 'path': '/', 'port': None, 'query': '', 'scheme': 'https'}; ascii_fold_string_output -> value:{'host': 'umlaut', 'path': '/', 'port': None, 'query': '', 'scheme': 'https'}; casefold_string_inputs -> value:{'host': 'ümlaut', 'path': '/ss', 'port': None, 'query': '', 'scheme': 'https'}; target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,sort_collection_output,dedupe_sequence_output,round_float_output,ast_string_empty_boundary -> value:{'host': 'ümlaut', 'path': '/ß', 'port': None, 'query': '', 'scheme': 'https'}
- Likely failure modes: ASCII-only assumptions

```python
from url_utils import parse_url

result = parse_url(*['ümlaut/ß'], **{})
assert repr(result) == "{'host': 'ümlaut', 'path': '/ß', 'port': None, 'query': '', 'scheme': 'https'}"
```

### Add regression for parse_url None/null handling
- Confidence: likely ambiguity (0.6)
- Why it matters: None/null handling produced different plausible outputs, which is exactly where regressions and review confusion tend to hide.
- Trigger: args=[None], kwargs={} split candidates: ast_compare_boundary_flip -> error:AttributeError; target_implementation,none_is_invalid,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_bool_operator_flip,ast_string_empty_boundary -> error:TypeError; none_as_empty_string -> value:{'host': '', 'path': '', 'port': None, 'query': '', 'scheme': ''}
- Likely failure modes: silent None coercion vs explicit rejection, exception type drift

```python
from url_utils import parse_url

result = parse_url(*[None], **{})
assert repr(result) == '# raises TypeError'
```


## Minimal Counterexamples
- `args=['HTTP://Example.COM:80/A'], kwargs={}` -> error:TypeError=ast_compare_boundary_flip; value:{'host': '', 'path': '/', 'port': None, 'query': '', 'scheme': 'https'}=ast_bool_operator_flip; value:{'host': 'example.com', 'path': '/A', 'port': 80, 'query': '', 'scheme': 'http'}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_string_empty_boundary; value:{'host': 'example.com', 'path': '/a', 'port': 80, 'query': '', 'scheme': 'http'}=casefold_string_inputs [candidate rejected by provided tests]
- `args=['ümlaut/ß'], kwargs={}` -> error:TypeError=ast_compare_boundary_flip; value:{'host': '', 'path': '/', 'port': None, 'query': '', 'scheme': 'https'}=ast_bool_operator_flip; value:{'host': 'umlaut', 'path': '/', 'port': None, 'query': '', 'scheme': 'https'}=ascii_fold_string_output; value:{'host': 'ümlaut', 'path': '/ss', 'port': None, 'query': '', 'scheme': 'https'}=casefold_string_inputs; value:{'host': 'ümlaut', 'path': '/ß', 'port': None, 'query': '', 'scheme': 'https'}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,sort_collection_output,dedupe_sequence_output,round_float_output,ast_string_empty_boundary [likely ambiguity]
- `args=[None], kwargs={}` -> error:AttributeError=ast_compare_boundary_flip; error:TypeError=target_implementation,none_is_invalid,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_bool_operator_flip,ast_string_empty_boundary; value:{'host': '', 'path': '', 'port': None, 'query': '', 'scheme': ''}=none_as_empty_string [likely ambiguity]
- `args=['example.com/a'], kwargs={}` -> error:TypeError=ast_compare_boundary_flip; value:{'host': '', 'path': '/', 'port': None, 'query': '', 'scheme': 'https'}=ast_bool_operator_flip; value:{'host': 'example.com', 'path': '/a', 'port': None, 'query': '', 'scheme': 'https'}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_string_empty_boundary [candidate rejected by provided tests]
- `args=[''], kwargs={}` -> error:AttributeError=ast_string_empty_boundary; error:TypeError=ast_compare_boundary_flip; value:{'host': '', 'path': '', 'port': None, 'query': '', 'scheme': ''}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_bool_operator_flip [candidate rejected by provided tests]
- `args=['/'], kwargs={}` -> error:AttributeError=ast_bool_operator_flip,ast_string_empty_boundary; error:TypeError=ast_compare_boundary_flip; value:{'host': '', 'path': '/', 'port': None, 'query': '', 'scheme': 'https'}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output [weak disagreement]
- `args=['.'], kwargs={}` -> error:TypeError=ast_compare_boundary_flip; value:{'host': '', 'path': '', 'port': None, 'query': '', 'scheme': 'https'}=ast_bool_operator_flip; value:{'host': '.', 'path': '', 'port': None, 'query': '', 'scheme': 'https'}=ast_string_empty_boundary; value:{'host': '.', 'path': '/', 'port': None, 'query': '', 'scheme': 'https'}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output [weak disagreement]
- `args=['./a'], kwargs={}` -> error:TypeError=ast_compare_boundary_flip; value:{'host': '', 'path': '/', 'port': None, 'query': '', 'scheme': 'https'}=ast_bool_operator_flip; value:{'host': '.', 'path': '/a', 'port': None, 'query': '', 'scheme': 'https'}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_string_empty_boundary [weak disagreement]
- `args=['a/b'], kwargs={}` -> error:TypeError=ast_compare_boundary_flip; value:{'host': '', 'path': '/', 'port': None, 'query': '', 'scheme': 'https'}=ast_bool_operator_flip; value:{'host': 'a', 'path': '/b', 'port': None, 'query': '', 'scheme': 'https'}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_string_empty_boundary [weak disagreement]
- `args=['a//b'], kwargs={}` -> error:TypeError=ast_compare_boundary_flip; value:{'host': '', 'path': '/', 'port': None, 'query': '', 'scheme': 'https'}=ast_bool_operator_flip; value:{'host': 'a', 'path': '//b', 'port': None, 'query': '', 'scheme': 'https'}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output,ast_string_empty_boundary [weak disagreement]
- `args=['/a//b/'], kwargs={}` -> error:AttributeError=ast_bool_operator_flip,ast_string_empty_boundary; error:TypeError=ast_compare_boundary_flip; value:{'host': '', 'path': '/a//b/', 'port': None, 'query': '', 'scheme': 'https'}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output [weak disagreement]
- `args=['a\\b'], kwargs={}` -> error:TypeError=ast_compare_boundary_flip; value:{'host': '', 'path': '', 'port': None, 'query': '', 'scheme': 'https'}=ast_bool_operator_flip; value:{'host': 'a\\b', 'path': '', 'port': None, 'query': '', 'scheme': 'https'}=ast_string_empty_boundary; value:{'host': 'a\\b', 'path': '/', 'port': None, 'query': '', 'scheme': 'https'}=target_implementation,none_is_invalid,none_as_empty_string,strip_string_inputs,casefold_string_inputs,ascii_fold_string_output,sort_collection_output,dedupe_sequence_output,round_float_output [weak disagreement]

## Candidate Signal
- `ast_compare_boundary_flip` (boundary_condition_change): 3 expected mismatch(es), 14 minority output(s), 14 error(s)
- `ast_bool_operator_flip` (boolean_logic_change): 2 expected mismatch(es), 12 minority output(s), 3 error(s)
- `ast_string_empty_boundary` (edge_case_handling_change): 1 expected mismatch(es), 5 minority output(s), 4 error(s)
- `casefold_string_inputs` (unicode_case_change): 1 expected mismatch(es), 2 minority output(s), 1 error(s)
- `ascii_fold_string_output` (unicode_normalization_change): 0 expected mismatch(es), 1 minority output(s), 1 error(s)
- `none_as_empty_string` (none_handling_change): 0 expected mismatch(es), 1 minority output(s), 0 error(s)
- `target_implementation` (real_implementation): 0 expected mismatch(es), 0 minority output(s), 1 error(s)
- `none_is_invalid` (none_handling_change): 0 expected mismatch(es), 0 minority output(s), 1 error(s)
- `strip_string_inputs` (whitespace_normalization_change): 0 expected mismatch(es), 0 minority output(s), 1 error(s)
- `sort_collection_output` (ordering_instability_change): 0 expected mismatch(es), 0 minority output(s), 1 error(s)
- `dedupe_sequence_output` (deduplication_change): 0 expected mismatch(es), 0 minority output(s), 1 error(s)
- `round_float_output` (float_precision_change): 0 expected mismatch(es), 0 minority output(s), 1 error(s)
