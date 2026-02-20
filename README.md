# Jarvis Financial Advisor (Phase 6 - Historical Stress Simulation)

**Conservative by design. Informational by mandate. Silent by default. Stateful for continuity. Data-driven with real markets. Observable through metrics. Validated with historical backtests.**

A multi-agent financial advisory system that produces abstract strategic recommendations with **zero trading language**, **defaults to benchmark tracking**, **persists minimal state**, **uses real market data**, **provides lightweight system metrics**, and **includes historical stress simulation for validation**.

---

## 🎯 Core Philosophy

Jarvis is NOT a trading bot. It does NOT execute trades, suggest positions, or provide price targets.

**What Jarvis DOES:**
- Analyzes market regime, volatility, and risk conditions
- Produces abstract strategic assessments
- **Defaults to silent benchmark tracking** (no advisory unless systemic stress)
- **Only issues recommendations during RISK_DOMINANT conditions** (systemic stress)
- Explains reasoning transparently when recommendation issued
- Publishes informational messages to Telegram (console stub in MVP)

**What Jarvis NEVER DOES:**
- Uses trading language (buy/sell/long/short/entry/exit)
- Recommends position sizes or price levels
- Executes or facilitates trading
- Provides interactive commands

---

## 🏗️ Architecture

```
                    ┌─────────────┐
                    │ AgentInput  │
                    │ (Market Data)│
                    └──────┬──────┘
                           │
           ┌───────────────┼───────────────┐
           │               │               │
      ┌────▼────┐   ┌──────▼──────┐  ┌────▼────┐
      │ Regime  │   │ Volatility  │  │  Risk   │
      │ Agent   │   │   Agent     │  │ Agent   │
      └────┬────┘   └──────┬──────┘  └────┬────┘
           │               │               │
           └───────────────┼───────────────┘
                           │
                    ┌──────▼──────┐
                    │ Conditioning│
                    │    Layer    │
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │  Synthesis  │
                    │    Layer    │
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │  Decision   │
                    │   Engine    │
                    └──────┬──────┘
                           │
                  ┌────────┴────────┐
                  │                 │
           ┌──────▼──────┐   ┌──────▼──────┐
           │ Persistence │   │  Telegram   │
           │   Layer     │   │  Publisher  │
           └─────────────┘   └─────────────┘
```

### Clean Architecture Layers

1. **Agent Layer** (3 independent agents)
   - `RegimeAgent`: Identifies market regime
   - `VolatilityAgent`: Assesses volatility conditions
   - `RiskAgent`: Monitors risk factors (has VETO power)

2. **Conditioning Layer**
   - `RegimeConditioner`: Adjusts agent confidence based on regime context
   - NEVER increases confidence, only attenuates

3. **Synthesis Layer**
   - `StrategySynthesizer`: Combines agent insights
   - Detects conflicts, penalizes confidence
   - Maps to `AssessmentType`: FAVORABLE, NEUTRAL, RISK_DOMINANT, HIGH_UNCERTAINTY, CONFLICTED

4. **Decision Layer** (⭐ PHASE 2 - BENCHMARK ANCHORED)
   - `DecisionEngine`: Converts assessment to recommendation
   - **Default state: Silent maintain** (returns None)
   - **Proposals ONLY during systemic stress** (RISK_DOMINANT assessment)
   - Enforces confidence threshold (0.55)
   - Respects risk veto
   - Never suggests increase above benchmark
   - Maps to `ActionRecommendation`: reduce_exposure_gradually (only during stress)

5. **Persistence Layer** (⭐ PHASE 3 - NEW)
   - `StateManager`: Saves minimal state after each run
   - Creates `data/state/last_run.json` (latest)
   - Creates `data/history/YYYY-MM-DD_HH-MM-SS.json` (timestamped)
   - Graceful error handling (never crashes)
   - No trading language, no price data

6. **Messaging Layer**
   - `TelegramPublisher`: Formats and sends advisory messages
   - MVP: Console stub (no real Telegram integration yet)

---

## 🔒 Mandatory Constraints

### Language Safety

**ZERO TOLERANCE** for trading language. Forbidden terms:
- buy, sell, long, short
- entry, exit, stop loss, take profit
- leverage, position size, target price, price level
- $, USD, BTC, execute

All text fields validated in `__post_init__` methods.

### Confidence Rules

- Agent confidence: [0.0, 1.0]
- Conditioning: can ONLY reduce confidence
- Synthesis: aggregated confidence ≤ min(agent confidences)
- Decision threshold: 0.55
- If confidence < 0.55 OR assessment_type in {RISK_DOMINANT, HIGH_UNCERTAINTY}: reject or conservative only

### Risk Veto

If `RiskAgent` detects multiple elevated risk factors:
- `risk_veto = True`
- Decision engine forces conservative stance
- Blocks optimistic recommendations

### Default Bias (⭐ PHASE 2)

**Silent benchmark tracking** — the system defaults to silent maintain (no advisory) unless RISK_DOMINANT assessment detected. This ensures:
- Conservative default behavior
- Benchmark remains the reference point
- Only deviates from benchmark under justified systemic stress
- Never recommends increase above benchmark

---

## 📦 Installation

```bash
cd finantial-ai-system
pip install -r requirements.txt
```

---

## 🚀 Usage

### Run Main Flow (Phase 6 - With Historical Backtest)

```bash
# Normal execution with real market data
python -m src.main

# Display system metrics from history
python -m src.main --metrics

# Run historical stress simulation (10 years default)
python -m src.main --backtest

# Run backtest for custom period
python -m src.main --backtest --backtest-years 5
```

Normal execution runs the full pipeline with **real market data from yfinance** and prints the advisory message to console.

Metrics mode skips normal flow, computes statistics from history files, displays formatted summary, and exits.

Backtest mode runs isolated historical simulation comparing pure benchmark (1.0 exposure always) vs stress-aware system (0.5 exposure when VIX > 35).

**Expected**: System shows "PHASE 4 - Real Market Data" (normal), "📊 Jarvis System Metrics" (metrics), or "📈 Historical Stress Simulation" (backtest)

**Requirements**: 
- Internet connection for yfinance API (normal and backtest modes)
- Historical data fetch may take 10-30 seconds for backtest

**State Files Created:**
- `data/state/last_run.json` - Latest run state
- `data/history/YYYY-MM-DD_HH-MM-SS.json` - Timestamped history

### Run Tests

```bash
# All relevant phase tests
PYTHONPATH=$PWD pytest tests/test_benchmark_integration.py tests/test_state_manager.py tests/test_market_data_provider.py tests/test_metrics_engine.py tests/test_end_to_end.py -v

# Phase 2 benchmark integration tests
PYTHONPATH=$PWD pytest tests/test_benchmark_integration.py -v

# Phase 3 persistence tests
PYTHONPATH=$PWD pytest tests/test_state_manager.py -v

# Phase 4 market data tests
PYTHONPATH=$PWD pytest tests/test_market_data_provider.py -v

# Phase 5 metrics tests
PYTHONPATH=$PWD pytest tests/test_metrics_engine.py -v

# E2E integration tests
PYTHONPATH=$PWD pytest tests/test_end_to_end.py -v
```

Test coverage:
- `test_models.py`: Core data models, language safety
- `test_agents.py`: Agent logic
- `test_synthesis_decision.py`: Synthesis and decision layers
- `test_integration.py`: Full end-to-end flow
- `test_benchmark_integration.py`: ⭐ Phase 2 benchmark logic (9 tests)
- `test_state_manager.py`: ⭐ Phase 3 persistence (13 tests)
- `test_market_data_provider.py`: ⭐ Phase 4 real market data (13 tests)
- `test_metrics_engine.py`: ⭐ Phase 5 metrics module (17 tests)
- `test_end_to_end.py`: ⭐ E2E integration (4 tests)

---

## 📊 Data Models

### Benchmark (⭐ PHASE 2)
```python
@dataclass(frozen=True)
class Benchmark:
    name: str  # e.g., "60/40 Portfolio"
    description: str
    default_exposure: float  # Typically 1.0 (100% benchmark exposure)
    # Validated: 0.0 <= default_exposure <= 1.0
```

### AgentInput (⭐ Updated in Phase 2)
```python
@dataclass(frozen=True)
class AgentInput:
    regime_data: Dict[str, Any]
    volatility_data: Dict[str, Any]
    risk_data: Dict[str, Any]
    timestamp: datetime
    benchmark: Benchmark  # Added in Phase 2
```

### AgentInsight
```python
@dataclass(frozen=True)
class AgentInsight:
    agent_name: str
    question: str
    answer: str
    confidence: float  # [0.0, 1.0]
    rationale: str
    invalidated_if: str
    risk_if_wrong: str
    timestamp: datetime
```

### ActionRecommendation
```python
class ActionRecommendation(Enum):
    MAINTAIN_EXPOSURE = "maintain_exposure"
    AVOID_INCREASING_RISK = "avoid_increasing_risk"
    NO_ACTION_RECOMMENDED = "no_action_recommended"
    REDUCE_EXPOSURE_GRADUALLY = "reduce_exposure_gradually"
```

---

## ⚙️ Configuration

### Phase 6 (Current)
- Data Source: Real market data via yfinance (S&P 500, VIX)
- Volatility: 20-day rolling (annualized)
- VIX Thresholds: >25 elevated risk, >35 systemic stress
- Benchmark: 60/40 Portfolio (default_exposure = 1.0)
- Silent maintain by default
- Persistence: JSON files in data/ directory
- Metrics: Lightweight system metrics from history
- Backtest: Isolated historical stress simulation (VIX > 35 → 0.5 exposure)
- CLI: --metrics for metrics display, --backtest for historical simulation
- No real Telegram integration (console stub)
- No strategy optimization

### Future Phases
- Phase 7: Real Telegram bot integration
- Phase 8: Additional agents (Momentum, Mean Reversion, Correlation)
- Phase 9: Multi-asset support (bonds, commodities, crypto)
- Phase 10: Advanced backtesting with walk-forward analysis

---

## 🧪 Testing Philosophy

Tests MUST verify:
1. **Language safety**: Forbidden terms throw `ValueError`
2. **Confidence rules**: No confidence increases, threshold enforced
3. **Risk veto**: System respects risk agent's veto power
4. **Agent logic**: Each agent answers its question correctly
5. **End-to-end flow**: Full pipeline produces valid output

---

## 📝 Example Output (Phase 3 - With Persistence)

```
🤖 Starting Jarvis Financial Advisor (PHASE 3 - Persistence Layer)
============================================================

[0/8] Defining benchmark reference...
   ✓ Benchmark: 60/40 Portfolio
   ✓ Default exposure: 1.0

[1/8] Preparing market input data (DUMMY DATA for MVP)...
   Input prepared: 2026-02-20 11:19:05

[2/8] Running agent analysis...
   ✓ RegimeAgent: Transitional or neutral regime
   ✓ VolatilityAgent: Neutral, volatility is moderate - monitor closely
   ✓ RiskAgent: No, risk environment appears favorable

[3/8] Applying regime-based conditioning...
   ✓ Conditioning applied to 3 insights

[4/8] Synthesizing strategic assessment...
   ✓ Assessment: neutral
   ✓ Confidence: 0.55
   ✓ Benchmark alignment: aligned
   ✓ Risk warnings: 0

[5/8] Generating trading proposal...
   ✗ No proposal generated - SILENT MAINTAIN (benchmark tracking)

[6/8] Persisting run state...
   ✓ State saved to disk

[7/8] Publishing advisory message...

============================================================
📊 JARVIS FINANCIAL ADVISOR - ADVISORY MESSAGE
============================================================
📋 Summary: Maintaining benchmark exposure

📊 Maintaining benchmark exposure
Benchmark: 60/40 Portfolio
Current Stance: Aligned with benchmark

Default reference: 60/40 Portfolio exposure

⏰ Timestamp: 2026-02-20 11:19:05
============================================================
[STUB MODE: Message printed to console]
============================================================

✅ Jarvis Financial Advisor execution complete
```

**State files created:**
```json
// data/state/last_run.json
{
  "timestamp": "2026-02-20T11:19:05.212242Z",
  "benchmark": {
    "name": "60/40 Portfolio",
    "description": "60% equities, 40% bonds - traditional balanced allocation",
    "default_exposure": 1.0
  },
  "assessment_type": "neutral",
  "confidence": 0.552,
  "benchmark_alignment": "aligned",
  "proposal_issued": false,
  "proposal_type": null
}
```

---

## 🛡️ Failure Conditions

System is considered FAILED if:
- Trading language appears in any output
- Confidence increases during aggregation
- Risk veto ignored by decision engine
- Decision made with confidence < 0.55 (except reject/conservative)
- Type hints missing from any new code

---

## 🔮 Roadmap

- [x] **Phase 1**: Core architecture, 3 agents, dummy data, console output
- [x] **Phase 2**: Benchmark integration (silent maintain by default)
- [x] **Phase 3**: Persistence layer (minimal state storage)
- [x] **Phase 4**: Real market data integration (yfinance, VIX thresholds)
- [x] **Phase 5**: Lightweight metrics module (pure Python, CLI integration)
- [x] **Phase 6**: Historical stress simulation (isolated backtest, VIX-based exposure)
- [ ] **Phase 7**: Telegram bot integration
- [ ] **Phase 8**: Additional agents
- [ ] **Phase 9**: Multi-asset support
- [ ] **Phase 10**: Advanced backtesting

**📄 See [PHASE_2_COMPLETE.md](PHASE_2_COMPLETE.md), [PHASE_3_COMPLETE.md](PHASE_3_COMPLETE.md), [PHASE_4_COMPLETE.md](PHASE_4_COMPLETE.md), [PHASE_5_COMPLETE.md](PHASE_5_COMPLETE.md), and [PHASE_6_COMPLETE.md](PHASE_6_COMPLETE.md) for full details.**

---

## 📜 License

Internal project - not for public distribution.

---

## 🤝 Contributing

Follow strict rules:
1. NO trading language in any code or comments
2. ALL functions must have type hints
3. ALL confidence adjustments must be reductions or same
4. Language safety tests REQUIRED for any text-generating feature
5. Integration test for any new component

---

## 📧 Contact

For questions or issues, contact the AI System team.
