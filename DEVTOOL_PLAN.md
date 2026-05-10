# ensemble-speccheck Dev-Tool Plan

## 1. What This Tool Does

`ensemble-speccheck` helps developers find missing tests, unclear behavior,
edge cases, disagreement regions, and likely bugs. It reads a plain-English
spec plus optional seed tests, runs multiple independent candidate
implementations, fuzzes inputs, minimizes counterexamples, and produces review
friendly Markdown and JSON reports.

The useful output is not "proof." The useful output is a short list of concrete
examples where a team should add a regression test, clarify a spec, or inspect
an implementation class.

## 2. What This Tool Does NOT Do

This is not formal verification, theorem proving, a proof assistant, or a model
checker. It does not prove a program correct. It does not replace property
tests, handwritten unit tests, or human design review.

It also does not require network access, external services, or non-standard
Python packages in the MVP.

## 3. Why LLM-Era Implementation Ensembles Are Newly Possible

Modern code models make it cheap to produce several plausible implementations
from the same spec. Those implementations will often differ in edge cases:
anchoring, empty inputs, invalid values, escaping, numeric boundaries, ordering,
rounding, or error handling.

This MVP uses deterministic local candidates instead of live model calls, but it
keeps the workflow that matters: compare independently written behavior, mine
disagreement, and turn it into tests and spec edits.

## 4. Why Disagreement Is Information-Rich

When independent implementations agree, that behavior is usually lower risk.
When they disagree, the disagreement often points to one of three things:

- The spec leaves a choice open.
- At least one implementation has a bug.
- The test suite does not cover an important boundary.

That makes disagreement a compact triage signal. It narrows review attention to
specific inputs and outputs instead of asking reviewers to reason over an entire
implementation.

## 5. How This Differs From Fuzzing and Property Testing

Fuzzing is strongest when a crash, exception, sanitizer failure, or known oracle
defines failure. Property testing is strongest when developers can state the
property up front.

`ensemble-speccheck` is useful when the team does not yet know the right oracle
or property. It uses implementation disagreement as a temporary signal, then
asks the team to convert the signal into explicit regression tests or clearer
spec language.

## 6. Best Use Cases

- Parser, matcher, validator, formatter, serializer, and normalization code.
- Small business-rule engines with boundary-heavy behavior.
- Specs that are clear for common cases but vague for edge cases.
- PRs where reviewers want concrete examples before approving behavior.
- Test planning before freezing an API contract.

## 7. Weak Use Cases

- Very large systems where isolated inputs cannot exercise meaningful behavior.
- Behavior that depends heavily on external services or wall-clock timing.
- Domains where no independent candidate implementation can be written cheaply.
- Specs that already have a strong executable oracle.
- Security-critical proof obligations that require formal methods.

## 8. Next Practical Experiments

- Add a generic candidate interface for project-specific implementations.
- Support YAML or JSON task definitions beyond regex examples.
- Add shrinking strategies for structured inputs, not only strings.
- Add report annotations that map each disagreement to spec line numbers.
- Add a `--candidate path:callable` option so teams can compare real local code.
- Add CI mode that exits non-zero when new disagreement count increases.
