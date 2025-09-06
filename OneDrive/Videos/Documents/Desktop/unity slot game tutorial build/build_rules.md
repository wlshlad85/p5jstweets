# Build Rules and Constraints

## Objective
Build Part 1 of a 2D Unity slot machine per PRD. Deliver a visible 5x3 grid of gray slot squares, four colored circle icon prefabs (Blue, Red, Green, Yellow), a black camera background, deterministic naming and 2-unit spacing, plus minimal prefab and script scaffolding for future logic.

## Single Source of Truth
`docs/prd_slot_part1.md` contains the PRD text. All agents must treat it as canonical.

## Scope
Part 1 only: layout, visuals, prefabs, optional scaffolding scripts. Out of scope: spin logic, scoring, FX, audio, economy.

## Tutorial-Confirmed Constraints (from provided visuals)
- Unity 2D Core template.
- Create empty parent GameBoard.
- Set Main Camera background = black and verify in Game tab.
- Add 2D Object -> Sprites -> Square. Set SpriteRenderer color = gray and Scale X=1.5, Y=1.5.
- Create 15 slots arranged as 3 rows of 5, spaced 2 units.
- Name each slot as `row col` with zero-based indices (`0 0` ... `2 4`).
- Create 2D Object -> Sprites -> Circle named Blue, position (0,0), Scale X=1.2, Y=1.2, Sprite color blue, then drag to Assets to make a Prefab.
- Duplicate Blue to make Red, Green, Yellow (rename and recolor). Tip: Ctrl+D duplicates a GameObject.

## Invariants
1. Manager is the only agent that routes tasks and approves tool use.
2. Determinism: idempotent steps, seed where applicable.
3. Atomic commits with rationale.
4. Tool calls must be allow-listed and include intent.
5. Data minimization; no secret logging.
6. Append-only prompt and decision log.
7. Sandbox any code execution.
8. Safety checks before delivery.
9. Version pinning for SDKs and models.
10. Timeboxing with token and time budgets.
11. Rollback paths and feature flags.

## Constraints
- Engine: Unity 2021 LTS or later (2022.x acceptable).
- Template: 2D.
- Deliverables: scene, prefabs, optional scripts, README, screenshot.
- Models for orchestration: <!-- Insert approved model list here -->
- Provider endpoints: <!-- Insert provider endpoints here -->
- Compliance: <!-- Insert compliance frameworks here -->
- Data residency: <!-- Insert residency requirements here -->
- Security tiering: <!-- Insert classification matrix here -->

## Communication Rules
- Schema
```json
{
  "role": "AgentName",
  "intent": "subtask.describe",
  "inputs": {"summary": "", "artifacts": []},
  "output": {"result": "", "artifacts": []},
  "confidence": 0.0,
  "citations": []
}
```
- Channels: #planning, #build, #review, #alerts <!-- Insert actual channel URIs here -->
- Turn-taking: one active worker per subtask; Manager coordinates.

## Tool Usage Policy
Declare purpose, inputs, expected output, and risk. Prefer dry runs. Attach transcripts. Deny tools without tests or mocks.

## Failure Handling
- Retry: exponential backoff with jitter, max 3 tries. <!-- Change if policy differs -->
- Circuit breaker on repeated errors -> notify Manager -> propose fallback.
- Postmortem: one page within 24h.

## Review Gates
Design review -> Build review -> Safety review -> Release. Each gate requires checklist sign-off and artifact links.

## Metrics and SLOs
- FR1-FR8 coverage: 100%
- Zero console errors on Play
- Grid = 5x3; spacing = 2.0 +/- 0.01 units; naming pattern exact
- Prefabs exist and instantiate
- Additional targets: <!-- Insert numeric cost, token, time targets here -->

## Acceptance and Success Criteria (from PRD)
- 5x3 grid with 2-unit spacing and `row col` naming.
- Four colored circle prefabs exist and instantiate.
- Camera background black.
- Repo includes scene, prefabs, scripts, README, screenshot.
- No console errors on Play.

## Placeholders
<!-- Insert risk register here -->
<!-- Insert legal approval checklist here -->
<!-- Insert objective owner and approver here -->
