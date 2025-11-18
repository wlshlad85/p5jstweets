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

## Infrastructure - GPU-Accelerated LLM Research Loop

**Description**: Leverage NVIDIA RTX 5070 (12GB VRAM) for local LLM inference and GPU-accelerated backtesting

**Components**:
1. **LLM Strategy Generation**: llama.cpp or vLLM with CUDA backend
   - Model: Llama 3.1 8B Instruct (Q4 quantization, ~6GB VRAM)
   - Expected speed: 6 strategies/minute vs 0.6/min CPU
   - Zero API costs vs $0.01/strategy for cloud LLMs
   - Privacy: No external API calls with proprietary strategies

2. **GPU Backtesting** (optional): cuDF/CuPy for vectorized operations
   - 100x speedup for batch strategy evaluation
   - Parallel testing of 1000+ strategy variants
   - Real-time technical indicator calculations

**Why Deferred**: Action 2 (Data Pipeline) is network/API-bound, not compute-bound. GPU adds complexity without measurable benefit (<10% theoretical speedup). CPU meets all FR-005 requirements (<5 min/symbol).

**Trigger for Reconsideration**:
- **Action 3 Specification**: When implementing LLM strategy research loop
- **CPU Bottleneck**: If Action 2 benchmarks fail (>5 min/symbol or >1hr/50 symbols)
- **Dataset Growth**: When dataset exceeds 200GB or requires real-time processing
- **Strategy Volume**: When generating >20 strategies/day manually becomes bottleneck

**Expected Benefits** (Action 3):
- 10x faster local LLM inference for strategy generation
- Zero API costs (savings: ~$10/100 strategies)
- Privacy for proprietary trading strategies
- Iterative refinement in research loop (6 iterations/min vs 0.6/min)

**Complexity Added**:
- CUDA toolkit installation and configuration
- GPU memory management (12GB VRAM limit)
- llama.cpp or vLLM setup and model quantization
- CPU fallback path for reproducibility
- Environment: nvidia-docker or native CUDA setup

**Constitution Compliance**:
- **Principle II (Simplicity)**: Justified if >5x measured speedup
- **Principle IV (Measurable)**: Requires CPU vs GPU benchmarks
- **Principle VII (Documentation)**: Entry in COMPLEXITY_LOG.md when implemented

**Implementation Requirements**:
1. Benchmark CPU-only LLM inference (establish baseline)
2. Prototype GPU inference with llama.cpp CUDA backend
3. Document performance comparison in COMPLEXITY_LOG.md
4. Implement with CPU fallback for systems without GPU
5. Define reassessment trigger (e.g., "when GPU VRAM insufficient")

**Estimated Effort**: 3-5 days
- Day 1: CUDA setup, llama.cpp installation
- Day 2-3: Model selection, quantization, inference testing
- Day 4: Integration with research loop, benchmarking
- Day 5: Documentation, CPU fallback, COMPLEXITY_LOG.md entry

**Proposed By**: GPU investigation (RTX 5070 available but unutilized)

**Date Added**: 2025-11-18

**Hardware Available**:
- GPU: NVIDIA RTX 5070 (12GB VRAM, CUDA 12.x capable)
- Documented in: plan.md (Hardware Baseline), CLAUDE.md (GPU Integration Guidelines)

---

*Keep this file updated as ideas arise. Review quarterly to archive outdated items.*
