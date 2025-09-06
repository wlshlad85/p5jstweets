# Agent Team and Communication Plan

## Roles
- **Manager Orchestrator** - routing, approvals, budgets, final sign-off.
- **Product Strategist** - maintains PRD and success metrics.
- **Unity Build Agent** - scene, GameBoard, grid, camera.
- **C# Gameplay Agent** - BoardBuilder, IconLibrary, Slot scaffolding.
- **Asset Pipeline Agent** - sprites, colors, scales, prefab hygiene, sorting layers.
- **QA and Evaluation Agent** - FR1-FR8 tests, screenshot capture.
- **DevOps Agent** - CI, version pins, logs, release.
- **Documentation Agent** - README, runbooks, decision log.

## RACI
| Task | Manager | Product | Unity | C# | Assets | QA | DevOps | Docs |
|---|---|---|---|---|---|---|---|---|
| Maintain PRD | I | A | I | I | I | I | I | C |
| Scene and grid | C | I | R | C | C | I | I | I |
| Prefabs | C | I | R | C | R | I | I | I |
| Scripts | C | I | C | R | I | I | I | I |
| Acceptance tests | C | I | I | I | I | R | C | I |
| CI and release | A | I | I | I | I | C | R | I |
| README and screenshot | C | I | I | I | I | C | I | R |

Legend: R=Responsible, A=Accountable, C=Consulted, I=Informed.

## Communication Plan
- Channels: #planning, #build, #review, #alerts <!-- Insert actual channel URIs here -->
- Cadence: daily standup; async updates per subtask; weekly review.
- Turn policy: single active worker per subtask; Manager grants and revokes turns.
- Escalation: Worker -> Manager -> Human approver.
- Approval gates: tool use, external I/O, release tagging.

### Message Envelope
```json
{
  "id": "uuid",
  "timestamp": "ISO-8601",
  "sender": "AgentName",
  "recipient": "AgentName|Manager",
  "intent": "task|analysis|decision|tool_request|report",
  "content": "string",
  "artifacts": ["uri-or-hash"],
  "constraints": {"time_sec": 60, "token_budget": 20000},
  "confidence": 0.0,
  "citations": []
}
```

### Tool Request Protocol
```json
{
  "type": "tool_request",
  "tool": "unity|git|search|exec",
  "purpose": "why the tool is needed",
  "inputs": {"args": []},
  "risk": "low|medium|high",
  "expected_output": "shape or schema"
}
```

### Safety Overlay
- Classify inputs and outputs.
- Redact secrets in logs.
- Check PRD compliance before delivery. <!-- Insert detailed policy link here -->

## Placeholders
<!-- Insert on-call schedule and time zones here -->
<!-- Insert vendor list and model tiers here -->
<!-- Insert incident severity matrix here -->
