# Immunefi Acceptability Review Checklist

Use this checklist before drafting or submitting a report.

## Scope

- The affected contract, chain, version, and function are in scope.
- The finding does not rely on privileged roles unless privilege misuse is explicitly in scope.
- The behavior is not already documented as a known issue or limitation.

## Impact

- The report maps to a concrete in-scope impact category.
- The impact is attributable to the protocol behavior, not only to user error.
- The loss, lock, manipulation, or integrity failure can be explained quantitatively.

## Attack Path

- The attacker path is realistic and executable.
- Required capital, timing, oracle conditions, and chain state are stated.
- The exploit does not depend on impossible ordering or unavailable permissions.

## Reproduction

- The PoC or reasoning reproduces the vulnerable transition.
- The test distinguishes exploit success from normal successful execution.
- The test checks before/after balances, state, permissions, or accounting deltas.

## Non-Submission Filters

Do not submit when the result is only:

- A revert, high gas path, or missing input validation without concrete loss
- A documented design tradeoff
- A known issue, out-of-scope behavior, or duplicate
- A theoretical concern without a credible attack path

## Decision

- `SUBMIT_READY`: all sections are clear and evidence-backed.
- `NEEDS_MORE_PROOF`: impact may exist, but the proof is incomplete.
- `DO_NOT_SUBMIT`: out of scope, duplicate, known, or not materially exploitable.
