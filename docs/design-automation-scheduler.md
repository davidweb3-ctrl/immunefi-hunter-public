# Automation Scheduler Design

The scheduler turns a manual AI-assisted security review into a repeatable workflow.

## Goals

- Select candidates from a job queue or bounty queue
- Run the P1/P2 skill sequence consistently
- Save progress in `state.json`
- Resume interrupted work
- Stop when human review is required
- Keep private project records out of the public repository

## Runtime Model

```text
selection-result.md
  -> orchestrator plan
  -> AI skill execution
  -> project state update
  -> next plan
```

## State Files

Generated state lives under `projects/<project-id>/` and is ignored by default in the public repository:

- `state.json`
- `project-intake.md`
- `design-claims.md`
- `hard-guarantees.md`
- `hypothesis-backlog.md`
- `verification-results.md`

## Stop Conditions

- submit-ready finding found
- human review required
- time budget exceeded
- all hypotheses exhausted
- source coverage is insufficient

## Public Boundary

The public repository contains the scheduler code, templates, and skill prompts. It does not contain live project state, raw logs, PoC artifacts, private keys, RPC URLs, or undisclosed finding details.
