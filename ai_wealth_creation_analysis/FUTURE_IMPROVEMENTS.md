# Future Improvements

This file captures ideas and enhancements deferred in favor of current simplicity.

**Purpose**: Prevent scope creep while preserving good ideas for when they're justified.

## Format

```markdown
## [Category] - [Improvement Name]

**Description**: [What the improvement would do]

**Why Deferred**: [Why not doing it now - usually "YAGNI" or "v0 first"]

**Trigger for Reconsideration**: [What evidence/situation would justify this]

**Estimated Effort**: [Rough size - hours/days/weeks]

**Proposed By**: [Person/source of idea]

**Date Added**: [When this was logged]
```

---

## Infrastructure - Multi-Agent Orchestration

**Description**: LangGraph or CrewAI-based multi-agent system for strategy generation with specialized agents (data analysis, signal generation, risk management, backtesting)

**Why Deferred**: v0 needs single LLM call + script first to validate basic loop. Orchestration adds complexity before proving core concept.

**Trigger for Reconsideration**:
- After 20+ strategies successfully generated with simple approach
- When agent specialization demonstrably improves Sharpe ratios
- When manual coordination becomes bottleneck (>1hr/strategy)

**Estimated Effort**: 2-3 weeks

**Proposed By**: 7-Day Action Plan (noted as distraction from v0)

**Date Added**: 2025-11-17

---

## Infrastructure - TimescaleDB for Time-Series Data

**Description**: Replace Parquet files with TimescaleDB for better time-series query performance

**Why Deferred**: Parquet + pandas sufficient for initial universe (BTC + 5 alts). Database adds deployment complexity.

**Trigger for Reconsideration**:
- Dataset exceeds 50GB
- Query times exceed 2 minutes for common operations
- Need for concurrent multi-user access
- Real-time data ingestion requirements

**Estimated Effort**: 1 week (setup, migration, query refactor)

**Proposed By**: Infrastructure brainstorming

**Date Added**: 2025-11-17

---

## Research - Automated Parameter Optimization

**Description**: Grid search / Bayesian optimization for strategy parameter tuning

**Why Deferred**: Manual parameter selection + 2 backtest limit forces strategic thinking. Optimization risks overfitting before understanding signal.

**Trigger for Reconsideration**:
- After 10+ strategies with clear edge identified manually
- When parameter sensitivity analysis shows stable regions
- When computational budget allows walk-forward optimization

**Estimated Effort**: 3-5 days

**Proposed By**: Quantitative research best practices

**Date Added**: 2025-11-17

---

## Quality - Continuous Integration Pipeline

**Description**: GitHub Actions for automated testing, linting, and deployment

**Why Deferred**: Single developer, local testing sufficient. CI/CD overhead before codebase stabilizes.

**Trigger for Reconsideration**:
- Team grows to 2+ developers
- Breaking changes occur more than once/week
- Deployment becomes manual bottleneck

**Estimated Effort**: 2-3 days

**Proposed By**: DevOps best practices

**Date Added**: 2025-11-17

---

*Keep this file updated as ideas arise. Review quarterly to archive outdated items.*
