# Constitution Amendments

This file tracks proposed and implemented amendments to the project constitution.

**Purpose**: Maintain governance transparency and enable evidence-based evolution of project principles.

## Amendment Process

1. **Propose**: Add entry below with rationale and impact analysis
2. **Trial**: Implement for 30 days (or custom period)
3. **Measure**: Track impact vs. stated goals
4. **Decide**: Accept (update constitution), reject (revert), or iterate (extend trial)

---

## Format

```markdown
## [STATUS] Amendment [NUMBER] - [Brief Title]

**Proposed**: [DATE]
**Status**: [PROPOSED / IN TRIAL / ACCEPTED / REJECTED]
**Trial Period**: [Start date - End date]
**Version Impact**: [MAJOR / MINOR / PATCH]

### Proposal

**Current Principle**: [Which principle(s) this affects]

**Proposed Change**: [What would change]

**Rationale**: [Why this change is needed - include evidence]

### Impact Analysis

**Benefits**: [Expected positive outcomes]

**Risks**: [Potential negative outcomes]

**Affected Artifacts**: [Which templates, processes, tools need updates]

### Trial Results (if applicable)

**Metrics Tracked**: [What was measured]

**Observed Impact**: [What actually happened]

**Team Feedback**: [Subjective experience]

### Decision

**Outcome**: [ACCEPTED / REJECTED / EXTENDED]
**Date**: [Decision date]
**Next Steps**: [If accepted, link to constitution update; if rejected, document why]
```

---

## TEMPLATE - Amendment 001 - Example Amendment

**Proposed**: 2025-11-17
**Status**: PROPOSED
**Trial Period**: N/A
**Version Impact**: MINOR

### Proposal

**Current Principle**: IV. Measurable Outcomes - "Strategy research success: ≥2 strategies per week, Sharpe >0.5"

**Proposed Change**: Lower Sharpe threshold to 0.3 for further investigation

**Rationale**:
- After 4 weeks, 0 strategies reached 0.5 Sharpe in initial backtest
- 3 strategies showed 0.3-0.4 Sharpe with promising characteristics
- Current threshold may be eliminating viable ideas too early

### Impact Analysis

**Benefits**:
- More strategies progress to detailed analysis
- Better understanding of realistic performance expectations
- Faster learning cycle

**Risks**:
- Time spent on marginal strategies
- Lower quality signal investigation
- Potential loss of disciplined filtering

**Affected Artifacts**:
- Constitution (Principle IV)
- Strategy evaluation scripts
- Reporting templates

### Trial Results

*[To be filled after 30-day trial]*

### Decision

**Outcome**: *[Pending trial]*
**Date**: *[Pending]*
**Next Steps**: *[Pending]*

---

*No amendments proposed yet - constitution freshly ratified!*
