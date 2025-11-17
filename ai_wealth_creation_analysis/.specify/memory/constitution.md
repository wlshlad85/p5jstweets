<!--
============================================================================
SYNC IMPACT REPORT
============================================================================
Version Change: INITIAL → 1.0.0
Constitution Type: MAJOR (Initial creation)
Rationale: First constitution establishing core principles for AI trading research factory

Modified Principles:
  - Created: I. Execution First (No Analysis Paralysis)
  - Created: II. Simplicity Mandate (v0 Approach)
  - Created: III. Data-Driven Research Loop
  - Created: IV. Measurable Outcomes
  - Created: V. Timeboxed Decision-Making
  - Created: VI. Incremental Delivery
  - Created: VII. Documentation as Code

Added Sections:
  - Research Workflow Requirements
  - Quality Gates
  - Governance

Template Status:
  ✅ spec-template.md - Aligned with principle-driven user stories and measurable success criteria
  ✅ plan-template.md - Constitution Check section references this document
  ✅ tasks-template.md - Task organization supports incremental delivery principle
  ⚠ Commands - Generic references to constitution present, agent-specific naming avoided

Follow-up TODOs:
  - None - All placeholders filled with concrete values
  - Review after first 7-day execution cycle to validate principle effectiveness

Date Generated: 2025-11-17
============================================================================
-->

# AI Wealth Creation Analysis Constitution

## Core Principles

### I. Execution First (No Analysis Paralysis)

Every feature, experiment, or infrastructure component MUST produce a concrete, working deliverable within its allocated timeframe. Planning documents are guides, not destinations.

**Rules:**
- Decision timebox: Maximum 2 hours for provider/tool comparisons
- "Ship v0 first" mandate: Working system beats perfect design
- If a choice requires >2 hours of research, flip a coin between top 2 options and move forward
- Document decisions in 1 page or less with: choice made, why, limitations, reassessment trigger

**Rationale:** The project exists to build a trading research factory, not to theorize about one. Velocity beats perfection in research iteration.

---

### II. Simplicity Mandate (v0 Approach)

Complexity MUST be justified against simpler alternatives. Default to minimal viable implementation.

**Rules:**
- v0 implementation: One script + one schema + one report
- No databases until Parquet files demonstrably fail
- No microservices until monolith demonstrably fails
- No orchestration frameworks until cron + scripts demonstrably fail
- Complexity additions require entry in `COMPLEXITY_LOG.md` with justification and simpler alternative rejected

**Rationale:** Over-engineering is the enemy of research velocity. Build what's needed now, not what might be needed later.

---

### III. Data-Driven Research Loop

All strategy research MUST follow the standardized pipeline: Spec → LLM → Backtest → Report.

**Rules:**
- Strategy specs in YAML/JSON format (declarative, version-controlled)
- LLM integration required for strategy generation/refinement
- Automated backtesting on historical data (no manual runs)
- Auto-generated reports (text/Markdown) with performance metrics
- Each loop iteration saved with timestamp for reproducibility

**Rationale:** Standardization enables rapid iteration and comparison. LLMs amplify human creativity, not replace systematic validation.

---

### IV. Measurable Outcomes

Every deliverable MUST include concrete success metrics defined upfront.

**Rules:**
- Data pipeline success: <5% missing data, <1hr refresh time
- Strategy research success: ≥2 strategies per week, Sharpe >0.5 for further investigation
- System performance: Results reproducible within 5% variance
- Feature completion: Demonstrated in working system, not documentation claims

**Rationale:** "Done" means measurably working. Vague success criteria lead to endless refinement.

---

### V. Timeboxed Decision-Making

All decisions have explicit deadlines. No decision is final; all are reversible with evidence.

**Rules:**
- Provider selection: 7 days maximum
- Infrastructure choices: 3 days maximum
- Strategy viability: 2 backtests maximum before archive
- Architecture decisions documented with "Reassess when" trigger
- Reassessment allowed anytime with evidence (not opinion)

**Rationale:** Perfect information never arrives. Make decisions with available data, measure results, iterate.

---

### VI. Incremental Delivery

Build in testable, deployable increments. Each phase produces a working system.

**Rules:**
- Phase completion = working demo + documentation + metrics
- No "90% done" status allowed (it works or it doesn't)
- Each user story independently testable and valuable
- Integration happens after individual components proven
- Minimum viable increment: Can be demonstrated to stakeholder

**Rationale:** Working software is the measure of progress. Partial implementations create integration risk.

---

### VII. Documentation as Code

All decisions, architectures, and processes documented in plain text, version-controlled.

**Rules:**
- One-page decision documents: choice, why, limitations, reassessment trigger
- README with exact setup and run instructions (testable by new user)
- Inline code comments for "why", not "what"
- `FUTURE_IMPROVEMENTS.md` for deferred complexity
- `COMPLEXITY_LOG.md` for justified deviations from simplicity

**Rationale:** Undocumented systems die when people leave. Text files outlive tools and platforms.

---

## Research Workflow Requirements

These requirements apply to all strategy research and experimentation:

### Data Quality Standards
- Historical data: Minimum 3 years, maximum 5-minute granularity
- Missing data: <5% acceptable, documented and forward-filled
- Corporate actions: Splits/dividends adjusted or explicitly excluded
- Data rights: Confirmed for both research and live trading use

### Strategy Specification Format
- Declarative YAML/JSON structure
- Required fields: name, universe, parameters, entry/exit logic, risk limits
- Optional fields: optimization ranges, benchmark, constraints
- Versioned and stored in `specs/strategies/` directory

### Backtest Requirements
- Walk-forward validation (no look-ahead bias)
- Transaction costs: Minimum 10bps slippage + commission model
- Position sizing: Risk-based, not arbitrary
- Performance metrics: Sharpe, max drawdown, win rate, avg trade duration
- Comparison to buy-and-hold benchmark

### Report Format
- Auto-generated Markdown with embedded charts
- Performance summary table
- Equity curve plot
- Trade distribution analysis
- Risk metrics section
- LLM commentary on results (optional but encouraged)

---

## Quality Gates

All features and experiments must pass these gates before merging/deployment:

### Gate 1: Constitution Compliance
- [ ] No unjustified complexity (check `COMPLEXITY_LOG.md`)
- [ ] Decision timeboxes respected
- [ ] Measurable success criteria defined
- [ ] Documentation present and tested

### Gate 2: Functional Validation
- [ ] Working demo completed
- [ ] Success metrics achieved or deviation documented
- [ ] Independent testing by another person (if team >1)
- [ ] Rollback plan documented

### Gate 3: Integration Safety
- [ ] Existing functionality unchanged (regression test)
- [ ] New dependencies justified and documented
- [ ] Configuration externalized (no hardcoded secrets/paths)
- [ ] Error handling and logging present

---

## Governance

### Amendment Procedure
1. Propose amendment in `AMENDMENTS.md` with rationale and impact analysis
2. Implement amendment in trial period (30 days default)
3. Measure impact against stated goals
4. Accept (update constitution), reject (revert), or iterate (extend trial)

### Versioning Policy
- **MAJOR**: Principle removal/redefinition that invalidates prior work
- **MINOR**: New principle or expanded guidance that changes workflow
- **PATCH**: Clarifications, wording improvements, typo fixes

### Compliance Review
- Constitution reviewed before each feature planning session
- Violations documented with justification in `COMPLEXITY_LOG.md`
- Repeated violations trigger constitution amendment discussion
- No punitive measures for justified violations; improvement culture over blame

### Living Document Status
This constitution evolves with the project. It serves the team, not the reverse. When principles conflict with reality, update principles with evidence, not faith.

Use `CLAUDE.md` (project root) for runtime development guidance and agent-specific instructions.

---

**Version**: 1.0.0 | **Ratified**: 2025-11-17 | **Last Amended**: 2025-11-17
