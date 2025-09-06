# Task Checklist and Breakdown

> **Primary Objective:** Build Part 1 of a 2D Unity slot machine per PRD with a 5x3 grid, 2-unit spacing, gray squares at 1.5 scale, four circle icon prefabs at ~1.2 scale (Blue, Red, Green, Yellow), black background, deterministic naming, clean repo.

## Phase 0 - Framing
- [ ] Record problem statement and success metrics from PRD.
- [ ] Confirm in and out of scope.
- [ ] Approve review cadence and risks.

## Phase 1 - Environment Bootstrap
- [ ] Create repo: `Assets/Scenes`, `Assets/Prefabs`, `Assets/Scripts`, `docs`, `tests`, `runs`.
- [ ] Add `docs/prd_slot_part1.md` (PRD text).
- [ ] Initialize lock files and pre-commit hooks.
- [ ] Pin orchestration SDK versions. <!-- Insert model pins here -->

## Phase 2 - Security and Compliance
- [ ] Define data classification and retention (none beyond repo assets).
- [ ] Configure secrets rotation if any automation used.
- [ ] Enable audit logging. <!-- Insert frameworks here -->

## Phase 3 - Agent Definitions
- [ ] `configs/agents.yaml` with roles and allow-lists.
- [ ] `policies/manager.md` routing and gate rules.
- [ ] Prompt templates.
- [ ] Stop conditions and escalation thresholds tied to PRD.

## Phase 4 - Orchestration Layer
- [ ] Router maps PRD items to agents.
- [ ] Message envelope, memory strategy, budgets.
- [ ] Tool adapters and schema validation.

## Phase 5 - Unity Build Tasks
- [ ] Create 2D Unity project and scene.
- [ ] Add GameBoard at root.
- [ ] Add Square sprite, gray, scale 1.5.
- [ ] Create 15 slots as 3 rows of 5, 2-unit spacing.
- [ ] Name slots `row col` from `0 0` to `2 4`.
- [ ] Set Main Camera background to black and verify in Game tab.
- [ ] Create Circle named Blue, pos (0,0), scale 1.2, color blue, make Prefab.
- [ ] Duplicate Blue to make Red, Green, Yellow; recolor and rename; keep as prefabs.
- [ ] Optional scripts: `BoardBuilder.cs`, `IconLibrary.cs`, `Slot.cs`.

## Phase 6 - Evaluation
- [ ] Map tests to FR1-FR8.
- [ ] Golden outputs and thresholds.
- [ ] CI automation and regression tracking.

### Acceptance Tests
- [ ] FR1 Unity 2D template detected.
- [ ] FR2 GameBoard exists at scene root.
- [ ] FR3 15 slot objects visible.
- [ ] FR4 Slots are gray Square sprites, scale ~1.5.
- [ ] FR5 Names `0 0` to `2 4` zero-indexed.
- [ ] FR6 Center-to-center spacing 2.0 units.
- [ ] FR7 Prefabs Blue, Red, Green, Yellow exist and instantiate; Blue originally at (0,0).
- [ ] FR8 Camera background black.

## Phase 7 - Observability
- [ ] Log prompts, tool calls, latencies, tokens, costs.
- [ ] Tracing with span IDs.
- [ ] Dashboard key SLOs.

## Phase 8 - Documentation and Onboarding
- [ ] README quickstart.
- [ ] Screenshot of finished grid in `docs/screenshot_grid.png`.
- [ ] Decision log and glossary.

## Phase 9 - Release
- [ ] Staging dry run.
- [ ] Safety review sign-off.
- [ ] Tag `part1` and publish artifacts.

## Phase 10 - Operations
- [ ] On-call rotation and escalation. <!-- Insert schedule here -->
- [ ] Periodic eval re-runs and drift checks.
- [ ] Changelog and deprecation policy.

## Deliverables
| Artifact | Location | Owner | Done |
|---|---|---|---|
| PRD | docs/prd_slot_part1.md | Product | [ ] |
| Unity scene | Assets/Scenes/Main.unity | Unity Build | [ ] |
| Prefabs | Assets/Prefabs/{Slot,Blue,Red,Green,Yellow}.prefab | Unity Build | [ ] |
| Scripts | Assets/Scripts/{BoardBuilder,IconLibrary,Slot}.cs | Gameplay | [ ] |
| Screenshot | docs/screenshot_grid.png | QA | [ ] |
| README | README.md | Docs | [ ] |
| CI evals | tests/ | QA | [ ] |
| Release tag | part1 | Manager | [ ] |

## Definition of Done
- [ ] FR1-FR8 pass.
- [ ] Success criteria met.
- [ ] Zero console errors on Play.
- [ ] Reproducible build with pinned versions.
- [ ] Docs current.

## Placeholders
<!-- Insert risk mitigations here -->
<!-- Insert migration plan here -->
<!-- Insert dataset list here if any -->
<!-- Insert traceability matrix link here -->
