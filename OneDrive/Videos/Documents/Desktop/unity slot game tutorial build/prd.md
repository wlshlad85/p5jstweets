# Product Requirements Document (PRD) — Slot Machine Game Part 1 (Unity)

## Delivery checklist
- Extract constraints and layout from the source tutorial.
- Define scope for Part 1 UI and assets.
- Specify functional and non-functional requirements.
- Set milestones and acceptance gates.
- Package success criteria for verification.

## Overview
Build Part 1 of a 2D slot machine in Unity: a visible **5×3** board of slots plus **four colored circle icon** prefabs, ready for later spin and scoring logic. Use a **2D Unity project**, an empty **GameBoard** parent, and set the **Main Camera background to black**.

## Goals
- Replicate the Part 1 layout and assets exactly.
- Produce editor-repeatable board generation and naming.
- Prepare prefabs for future code to spawn icons per slot.
- Keep the scene minimal and readable for teaching.

## User Stories
- As a player, I see a clean 5×3 grid of slots so I understand the game board at a glance.
- As a developer, I can reuse icon prefabs to spawn symbols quickly.
- As a designer, I can swap colors/art without code changes.
- As QA, I can verify slot naming and spacing deterministically.

## Requirements

### Functional Requirements
| ID | Requirement | Acceptance Test | Notes |
|---|---|---|---|
| FR1 | Scene uses Unity 2D template | Project opens with 2D renderer; orthographic camera | Basic 2D Unity project |
| FR2 | Create empty parent GameBoard | GameBoard exists at scene root | Named in tutorial |
| FR3 | 5 columns × 3 rows of slots | Exactly 15 slot objects visible | 5 across, 3 down |
| FR4 | Each slot is a Sprite/Square colored gray | All 15 slots use the same square appearance | Square, gray, **scale ≈ 1.5** |
| FR5 | Slot naming "row col" with zero-indexed arrays | Names: `0 0` .. `2 4` | Zero indexing noted |
| FR6 | **2 units** spacing between slots | Distance between adjacent slot centers is 2 units | Spacing guidance |
| FR7 | Create four icon prefabs: **Blue, Red, Green, Yellow** | Prefabs exist in Assets/ and can be instantiated | Circle sprites, **scale ≈ 1.2** |
| FR8 | Camera background **black** | Game view shows black background | Set on Main Camera |

### Non-Functional Requirements
| ID | Requirement | Target | Notes |
|---|---|---|---|
| NFR1 | Editor determinism | Rebuilding yields identical positions and names | Use constants for rows, cols, spacing |
| NFR2 | Scene simplicity | ≤ 1 scene, ≤ 4 prefabs, ≤ 3 scripts | Part 1 scope only |
| NFR3 | Performance | ≥ 60 FPS in editor on mid-range laptop | 15 sprites only |
| NFR4 | Readability | Public fields named clearly; no magic numbers | Rows, Cols, Spacing exposed |

## Milestones
- **M1. Project Setup (0.5 day):** 2D project, camera background, repo initialized.
- **M2. Board Layout (0.5 day):** GameBoard, squares, 5×3 grid, spacing, naming.
- **M3. Icon Prefabs (0.5 day):** Blue/Red/Green/Yellow circle prefabs.
- **M4. Script Scaffolding (0.5 day):** Optional board builder and icon spawner stubs.
- **M5. QA & Handoff (0.5 day):** Checklist pass, screenshot, commit tag `part1`.

## Success Criteria
- Scene renders a **5×3** grid with correct **2-unit** spacing, naming, and gray squares.
- Four colored icon prefabs exist and instantiate without errors.
- Camera background is black; no console errors on Play.
- Repo includes scene, prefabs, and scripts with a clear README.
