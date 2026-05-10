# SpecCheck Report: Regex Matcher Spec

## Confidence Summary
- Confidence: medium (150/160 stable cases, 10 disagreement cases)
- Seed expected-result violations: 3

## 1. Which behaviors appear stable?
- `a` against `a` -> `match:true`
- `.` against `` -> `match:false`
- `` against `` -> `match:true`
- `a+` against `` -> `match:false`
- `^a$` against `a` -> `match:true`
- `a` against `` -> `match:false`
- `a` against `b` -> `match:false`
- `a` against `bbb` -> `match:false`

## 2. Which behaviors appear ambiguous?
- empty pattern: 6 disagreement(s)
- empty input: 2 disagreement(s)
- substring matching: 1 disagreement(s)
- star quantifier: 1 disagreement(s)
- plus quantifier: 1 disagreement(s)
- optional quantifier: 1 disagreement(s)

## 3. What minimal examples caused disagreement?
- Pattern `a`, input `ba`: match:false=python_re_fullmatch,lite_recursive_fullmatch,literal_fullmatch; match:true=python_re_search
- Pattern `a*`, input ``: match:false=literal_fullmatch; match:true=python_re_fullmatch,lite_recursive_fullmatch,python_re_search
- Pattern `a+`, input `aaa`: match:false=literal_fullmatch; match:true=python_re_fullmatch,lite_recursive_fullmatch,python_re_search
- Pattern `?`, input ``: error:PatternError:nothing to repeat at position 0=python_re_fullmatch,python_re_search; match:false=lite_recursive_fullmatch,literal_fullmatch
- Pattern ``, input `a`: match:false=python_re_fullmatch,lite_recursive_fullmatch,literal_fullmatch; match:true=python_re_search
- Pattern ``, input `1`: match:false=python_re_fullmatch,lite_recursive_fullmatch,literal_fullmatch; match:true=python_re_search
- Pattern ``, input `b`: match:false=python_re_fullmatch,lite_recursive_fullmatch,literal_fullmatch; match:true=python_re_search
- Pattern ``, input `.`: match:false=python_re_fullmatch,lite_recursive_fullmatch,literal_fullmatch; match:true=python_re_search
- Pattern ``, input `c`: match:false=python_re_fullmatch,lite_recursive_fullmatch,literal_fullmatch; match:true=python_re_search
- Pattern ``, input `\n`: match:false=python_re_fullmatch,lite_recursive_fullmatch,literal_fullmatch; match:true=python_re_search

## 4. What tests should we add?
- Add `a` against `ba` expecting `False`. At least one candidate disagrees with a seeded expected result.
- Add `a*` against `` expecting `True`. At least one candidate disagrees with a seeded expected result.
- Add `a+` against `aaa` expecting `True`. At least one candidate disagrees with a seeded expected result.
- Add `?` against `` expecting `None`. Candidates disagree despite this behavior being mentioned in the spec.
- Add `` against `a` expecting `False`. Candidate disagreement touches underspecified behavior: empty pattern
- Add `` against `1` expecting `False`. Candidate disagreement touches underspecified behavior: empty pattern
- Add `` against `b` expecting `False`. Candidate disagreement touches underspecified behavior: empty pattern
- Add `` against `.` expecting `False`. Candidate disagreement touches underspecified behavior: empty pattern
- Add `` against `c` expecting `False`. Candidate disagreement touches underspecified behavior: empty pattern
- Add `` against `\n` expecting `False`. Candidate disagreement touches underspecified behavior: empty pattern

## 5. Which parts of the spec appear underspecified?
- empty pattern

## 6. Which implementation classes failed most often?
- literal_interpretation (`literal_fullmatch`): 2 seed mismatch(es), 3 minority output(s), 0 error(s)
- substring_search (`python_re_search`): 1 seed mismatch(es), 7 minority output(s), 1 error(s)
- independent_recursive_engine (`lite_recursive_fullmatch`): 0 seed mismatch(es), 1 minority output(s), 0 error(s)
- stdlib_fullmatch (`python_re_fullmatch`): 0 seed mismatch(es), 0 minority output(s), 1 error(s)
