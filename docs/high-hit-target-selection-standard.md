# High-Hit Target Selection Standard

This public version keeps the scoring method and removes private run history.

## Goal

Prioritize bounty targets where new, material findings are more likely:

- Recent meaningful code changes
- New modules, deployments, integrations, or chains
- Audit coverage gaps for the changed scope
- Complex state transitions, accounting, permissions, or cross-chain flows
- Clear in-scope financial impact if a guarantee is broken

## Hard Exclusions

Skip or downgrade candidates when most of these are true:

- No meaningful code changes in the recent review window
- Mature codebase with strong and recent audit coverage
- Primary risks are already known, documented, or explicitly out of scope
- Impact path is likely informational only
- Required reproduction depends on privileged roles or unrealistic assumptions

## 100-Point Model

| Dimension | Points |
|---|---:|
| Code freshness | 25 |
| Audit gap | 20 |
| Attack surface complexity | 20 |
| Impact clarity | 20 |
| Research efficiency | 15 |

Recommended interpretation:

- `80+`: full P0 review
- `60-79`: targeted review
- `40-59`: light scan or watchlist
- `<40`: skip unless there is a special signal

## Output

Write candidates to `projects/selection-result.md` with:

- `project_id`
- `recommended_mode`
- `max_hours`
- `max_hypotheses`
- strong signals
- downgrade risks
- next action
