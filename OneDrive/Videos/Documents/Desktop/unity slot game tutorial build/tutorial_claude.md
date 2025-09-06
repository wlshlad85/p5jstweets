# Tutorial: Build Expert Agents and Orchestrate the Unity Slot Machine Part 1 with Claude

## Overview
Define agents, wire a manager-led router, add tools, and deliver the Unity Part 1 build per PRD. Claude or a comparable model handles planning and routing.

## Prerequisites
- Git, Python 3.10+, Make
- Unity Hub and Unity 2021 LTS or later
- LLM provider account and API key

## Project Setup
```bash
mkdir agentic && cd agentic
mkdir -p configs agents policies tools tests docs runs
python -m venv .venv && source .venv/bin/activate
pip install --upgrade pip
pip install anthropic pydantic==2.* rich tenacity

# Save the PRD as the single source of truth
cat > docs/prd_slot_part1.md <<'EOF'
# Delivery checklist
- Extract constraints and layout from the source tutorial.
- Define scope for Part 1 UI and assets.
- Specify functional and non-functional requirements.
- Set milestones and acceptance gates.
- Package success criteria for verification.

# Product Requirements Document (PRD)

## Overview
Build Part 1 of a 2D slot machine in Unity: a visible 5x3 board of slots plus four colored icon prefabs, ready for later spin and scoring logic. Use a 2D Unity project, an empty GameBoard parent, and set the camera background to black.

## Goals
- Replicate the Part 1 layout and assets exactly.
- Produce editor-repeatable board generation and naming.
- Prepare prefabs for future code to spawn icons per slot.
- Keep scene minimal and readable for teaching.

## User Stories
- As a player, I see a clean 5x3 grid of slots so I understand the game board at a glance.
- As a developer, I can reuse icon prefabs to spawn symbols quickly.
- As a designer, I can swap colors and art without code changes.
- As QA, I can verify slot naming and spacing deterministically.

## Requirements

### Functional Requirements
| ID | Requirement | Acceptance Test | Notes |
|---|---|---|---|
| FR1 | Scene uses Unity 2D template | Project opens with 2D renderer; orthographic camera | Basic 2D Unity project |
| FR2 | Create empty parent GameBoard | GameBoard exists at scene root | Named in tutorial |
| FR3 | 5 columns x 3 rows of slots | Exactly 15 slot objects visible | 5 across, 3 down |
| FR4 | Each slot is a Sprite/Square colored gray | All 15 slots use the same square appearance | Square, gray, scale ~1.5 |
| FR5 | Slot naming "row col" with zero-indexed arrays | Names: 0 0 .. 2 4 | Zero indexing noted |
| FR6 | 2 units spacing between slots | Distance between adjacent slot centers is 2 units | Spacing guidance |
| FR7 | Create four icon prefabs: Blue, Red, Green, Yellow | Prefabs exist in Assets/ and can be instantiated | Circle sprites, scale ~1.2 |
| FR8 | Camera background black | Game view shows black background | Set on Main Camera |

### Non-Functional Requirements
| ID | Requirement | Target | Notes |
|---|---|---|---|
| NFR1 | Editor determinism | Rebuilding yields identical positions and names | Use constants for rows, cols, spacing |
| NFR2 | Scene simplicity | <= 1 scene, <= 4 prefabs, <= 3 scripts | Part 1 scope only |
| NFR3 | Performance | >= 60 FPS in editor on mid-range laptop | 15 sprites only |
| NFR4 | Readability | Public fields named clearly; no magic numbers | Rows, Cols, Spacing exposed |

## Milestones
- M1. Project Setup (0.5 day): 2D project, camera background, repo initialized.
- M2. Board Layout (0.5 day): GameBoard, squares, 5x3 grid, spacing, naming.
- M3. Icon Prefabs (0.5 day): Blue, Red, Green, Yellow circle prefabs.
- M4. Script Scaffolding (0.5 day): Optional board builder and icon spawner stubs.
- M5. QA and Handoff (0.5 day): Checklist pass, screenshot, commit tag part1.

## Success Criteria
- Scene renders a 5x3 grid with correct spacing, naming, and gray squares.
- Four colored icon prefabs exist and instantiate without errors.
- Camera background is black; no console errors on Play.
- Repo includes scene, prefabs, and scripts with clear README.
EOF

# Version pins
pip freeze > requirements.lock
```
<!-- Replace packages if using another provider -->

## Define Agents (`configs/agents.yaml`)
```yaml
manager:
  role: Manager Orchestrator
  model: <!-- Insert Claude model name here -->
  tools_allow: [unity, git, search, exec, fs_read, fs_write]
  policies: [policies/manager.md]

agents:
  - name: UnityBuild
    role: Unity Build Agent
    model: <!-- Insert model -->
    tools_allow: [unity, fs_write]
    goals: ["Create scene, grid, camera", "Create prefabs per PRD"]

  - name: Gameplay
    role: C# Gameplay Agent
    model: <!-- Insert model -->
    tools_allow: [fs_write]
    goals: ["Implement BoardBuilder, IconLibrary, Slot scaffolding"]

  - name: QA
    role: QA and Evaluation Agent
    model: <!-- Insert model -->
    tools_allow: [exec, fs_read]
    goals: ["Write and run FR1-FR8 checks"]

  - name: Docs
    role: Documentation Agent
    model: <!-- Insert model -->
    tools_allow: [fs_write]
    goals: ["README and screenshot capture"]
```

## Manager Policy (`policies/manager.md`)
```md
- Enforce build rules and constraints.
- Route tasks and approve tool use.
- Require rationale and citations for decisions.
- Halt on policy violation or confidence < <!-- Insert threshold -->.
- Verify success against PRD acceptance tests FR1-FR8.
```

## Orchestrator (`orchestrator.py`)
```python
import os, json, time, uuid
from typing import Dict, Any, List
from tenacity import retry, stop_after_attempt, wait_exponential_jitter
from anthropic import Anthropic

MODEL = os.getenv("CLAUDE_MODEL", "<!-- Insert default model here -->")
API_KEY = os.environ["ANTHROPIC_API_KEY"]
client = Anthropic(api_key=API_KEY)

def system_prompt()->str:
    return open("policies/manager.md").read()

def msg(role:str, content:str, **kw)->Dict[str,Any]:
    o = {"role": role, "content": content}
    o.update(kw)
    return o

@retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(1, 4))
def call_llm(messages:List[Dict[str,Any]], system:str)->str:
    resp = client.messages.create(
        model=MODEL,
        system=system,
        max_tokens=1500,
        messages=messages
    )
    parts = []
    for b in resp.content:
        if b.type == "text":
            parts.append(b.text)
    return "\n".join(parts)

def load_prd()->str:
    return open("docs/prd_slot_part1.md").read()

def route(task:str)->str:
    envelope = {
        "id": str(uuid.uuid4()),
        "timestamp": time.time(),
        "sender": "Manager",
        "intent": "plan",
        "content": task,
        "constraints": {"time_sec": 180, "token_budget": 25000}
    }
    messages = [
        msg("user", f"PRD:\n{load_prd()}\n\nTask:\n{json.dumps(envelope, indent=2)}\nReturn a plan, assignments, and checks against FR1-FR8.")
    ]
    return call_llm(messages, system_prompt())

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    args = ap.parse_args()
    print(route(args.task))
```

## Tool Stubs (`tools/`)
`tools/unity.py`
```python
def create_scene(spec:dict)->dict:
    # Placeholder. Integrate with Unity Editor automation if available.
    return {"ok": False, "note": "<!-- Insert Unity automation approach here -->"}
```

`tools/exec.py`
```python
def run(cmd:str)->dict:
    # Placeholder. Use a sandboxed shell.
    return {"ok": False, "stdout": "", "stderr": "<!-- Insert sandbox here -->"}
```

## Message Envelope
```json
{
  "role": "AgentName",
  "intent": "analysis|plan|draft|review",
  "inputs": {},
  "output": {},
  "confidence": 0.0
}
```
<!-- Insert serialization and validation here -->

## Unity Implementation Notes (from visuals)
- Verify black background in Game view after changing camera color.
- Keep Square at 1.5 scale for slots; Circle at ~1.2 for icons.
- Use Ctrl+D to duplicate prefabs and rename and recolor.
- Keep slot spacing at 2 units for a clean layout.

## Running a Demo
```bash
export ANTHROPIC_API_KEY="..."
export CLAUDE_MODEL="<!-- Insert Claude model name here -->"
python orchestrator.py --task "Deliver Unity Part 1 build per PRD and propose FR1-FR8 checks"
```
<!-- Insert run log persistence here -->

## Evaluations
- FR1 Unity 2D template present.
- FR2 GameBoard at root.
- FR3 15 slot objects.
- FR4 Gray Square sprites scale ~1.5.
- FR5 Names `0 0` to `2 4`.
- FR6 2.0-unit spacing.
- FR7 Prefabs Blue, Red, Green, Yellow exist and instantiate (Blue originated at (0,0)).
- FR8 Camera background black.
<!-- Insert test harness details here -->

## Safety and Compliance
- Redact secrets in logs.
- Enforce tool allow-lists.
- Require human approval for destructive actions.
<!-- Insert approval workflow here -->

## Troubleshooting
| Symptom | Likely cause | Fix |
|---|---|---|
| 401 from API | Missing or wrong key | Set ANTHROPIC_API_KEY |
| Model not found | Wrong model name | Set CLAUDE_MODEL |
| High token use | Missing budgets | Configure constraints |
| Tool call fails | No sandbox | Implement sandbox or mock |
| Non-determinism | Unpinned versions | Pin SDK and model |

## Placeholders
<!-- Insert model names and versions here -->
<!-- Insert provider SDK initialization here -->
<!-- Insert tool security policy here -->
<!-- Insert CI pipeline here -->
