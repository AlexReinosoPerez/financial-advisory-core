"""
Jarvis Financial Advisor - Main Orchestrator

Clean architecture implementation:
1. Agents analyze independently
2. Conditioning adjusts for context
3. Synthesis combines insights
4. Decision engine produces proposal
5. State persistence (Phase 3)
6. Messaging publishes to Telegram

PHASE 4: Real market data integration (minimal)
PHASE 5: Lightweight metrics module
"""

import argparse
from datetime import datetime
from src.core.models import AgentInput, Benchmark
from src.agents import RegimeAgent, VolatilityAgent, RiskAgent
from src.conditioning import RegimeConditioner
from src.synthesis import StrategySynthesizer
from src.decision import DecisionEngine
from src.messaging import TelegramPublisher
from src.persistence import StateManager
from src.data import MarketDataProvider, MarketSnapshot
from src.metrics import MetricsEngine, SystemMetrics
from src.backtest import StressSimulator, BacktestResult
from src.backtest.regime_adaptive_simulator import RegimeAdaptiveSimulator, RegimeBacktestResult
from src.backtest.probabilistic_engine import ProbabilisticSimulator, ProbabilisticBacktestResult
from src.backtest.probabilistic_engine.robustness_tests import run_robustness_validation
from src.backtest.multi_asset import MultiAssetSimulator, MultiAssetBacktestResult


def convert_snapshot_to_agent_input(
    snapshot: MarketSnapshot, 
    benchmark: Benchmark
) -> AgentInput:
    """
    Convert MarketSnapshot to AgentInput format.
    
    Maps real market data to agent-consumable format.
    """
    # Regime data (simplified mapping based on price action)
    regime_data = {
        "trend_strength": 0.65,  # Default neutral
        "volatility_percentile": min(100, int(snapshot.rolling_volatility * 100)),
        "volume_trend": "stable"
    }
    
    # Volatility data
    volatility_data = {
        "current_volatility": snapshot.rolling_volatility * 100,  # Convert to percentage
        "historical_average": 15.0,  # Long-term average
        "volatility_of_volatility": 4.2,  # Default
        "volatility_trend": "increasing" if snapshot.rolling_volatility > 0.20 else "stable"
    }
    
    # Risk data (includes VIX for Phase 4)
    risk_data = {
        "correlation_risk": "high" if snapshot.vix_level > 25 else "medium" if snapshot.vix_level > 20 else "low",
        "liquidity_score": 80 if snapshot.vix_level < 20 else 60 if snapshot.vix_level < 30 else 40,
        "tail_risk": min(1.0, snapshot.vix_level / 100),
        "structural_concerns": [],
        "vix_level": snapshot.vix_level  # Phase 4: Real VIX data
    }
    
    return AgentInput(
        regime_data=regime_data,
        volatility_data=volatility_data,
        risk_data=risk_data,
        benchmark=benchmark,
        timestamp=snapshot.timestamp
    )


def run_pipeline(data_dir: str = "data", verbose: bool = True) -> dict:
    """
    Execute full Jarvis advisory pipeline.
    
    Args:
        data_dir: Base directory for data storage (default: "data")
        verbose: Print progress messages (default: True)
    
    Returns:
        Dictionary with:
            - benchmark: Benchmark object
            - market_snapshot: MarketSnapshot object
            - assessment: StrategyAssessment object
            - proposal: TradingProposal object or None
            - success: bool indicating successful execution
    
    Raises:
        None - handles errors gracefully
    """
    
    # Step 0: Define benchmark
    if verbose:
        print("\n[0/8] Defining benchmark reference...")
    
    benchmark = Benchmark(
        name="60/40 Portfolio",
        description="60% equities, 40% bonds - traditional balanced allocation",
        default_exposure=1.0
    )
    
    if verbose:
        print(f"   ✓ Benchmark: {benchmark.name}")
        print(f"   ✓ Default exposure: {benchmark.default_exposure}")
    
    # Step 1: Fetch real market data
    if verbose:
        print("\n[1/8] Fetching real market data...")
    
    market_provider = MarketDataProvider()
    market_snapshot = market_provider.get_market_snapshot()
    
    if market_snapshot is None:
        if verbose:
            print("   ✗ Failed to fetch market data - exiting silently")
        return {
            "benchmark": benchmark,
            "market_snapshot": None,
            "assessment": None,
            "proposal": None,
            "success": False
        }
    
    if verbose:
        print(f"   ✓ S&P 500: {market_snapshot.index_price:.2f}")
        print(f"   ✓ VIX: {market_snapshot.vix_level:.2f}")
        print(f"   ✓ Rolling Volatility: {market_snapshot.rolling_volatility:.2%}")
    
    # Convert to agent input format
    agent_input = convert_snapshot_to_agent_input(market_snapshot, benchmark)
    
    if verbose:
        print(f"   ✓ Input prepared: {agent_input.timestamp}")
    
    # Step 2: Run agent analysis
    if verbose:
        print("\n[2/8] Running agent analysis...")
    
    regime_agent = RegimeAgent()
    volatility_agent = VolatilityAgent()
    risk_agent = RiskAgent()
    
    regime_insight = regime_agent.analyze(agent_input)
    if verbose:
        print(f"   ✓ RegimeAgent: {regime_insight.answer[:50]}...")
    
    volatility_insight = volatility_agent.analyze(agent_input)
    if verbose:
        print(f"   ✓ VolatilityAgent: {volatility_insight.answer[:50]}...")
    
    risk_insight = risk_agent.analyze(agent_input)
    if verbose:
        print(f"   ✓ RiskAgent: {risk_insight.answer[:50]}...")
    
    all_insights = [regime_insight, volatility_insight, risk_insight]
    
    # Step 3: Apply conditioning
    if verbose:
        print("\n[3/8] Applying regime-based conditioning...")
    
    conditioner = RegimeConditioner()
    conditioned_insights = conditioner.condition(all_insights, regime_insight)
    
    if verbose:
        print(f"   ✓ Conditioning applied to {len(conditioned_insights)} insights")
    
    # Step 4: Synthesize strategic assessment
    if verbose:
        print("\n[4/8] Synthesizing strategic assessment...")
    
    synthesizer = StrategySynthesizer()
    assessment = synthesizer.synthesize(conditioned_insights)
    
    if verbose:
        print(f"   ✓ Assessment: {assessment.assessment_type.value}")
        print(f"   ✓ Confidence: {assessment.confidence:.2f}")
        print(f"   ✓ Benchmark alignment: {assessment.benchmark_alignment}")
        print(f"   ✓ Risk warnings: {len(assessment.risk_warnings)}")
        if assessment.conflicts_detected:
            print(f"   ✓ Conflicts: {len(assessment.conflicts_detected)}")
    
    # Step 5: Generate decision
    if verbose:
        print("\n[5/8] Generating trading proposal...")
    
    decision_engine = DecisionEngine()
    proposal = decision_engine.decide(assessment)
    
    if verbose:
        if proposal:
            print(f"   ✓ Proposal generated: {proposal.recommendation.value}")
            print(f"   ✓ Final confidence: {proposal.confidence:.2f}")
        else:
            print(f"   ✗ No proposal generated - SILENT MAINTAIN (benchmark tracking)")
    
    # Step 6: Persist state
    if verbose:
        print("\n[6/8] Persisting run state...")
    
    state_manager = StateManager(base_path=data_dir)
    state_manager.save_run(benchmark, assessment, proposal)
    
    if verbose:
        print(f"   ✓ State saved to disk")
    
    # Step 7: Publish to Telegram (stub)
    if verbose:
        print("\n[7/8] Publishing advisory message...")
    
    publisher = TelegramPublisher()
    success = publisher.publish(proposal, benchmark)
    
    if verbose:
        if success:
            print(f"   ✓ Message published successfully")
        else:
            print(f"   ✗ Failed to publish message")
    
    return {
        "benchmark": benchmark,
        "market_snapshot": market_snapshot,
        "assessment": assessment,
        "proposal": proposal,
        "success": True
    }


def display_metrics(metrics: SystemMetrics) -> None:
    """
    Display formatted metrics summary.
    
    Args:
        metrics: SystemMetrics to display
    """
    print("\n📊 Jarvis System Metrics")
    print("="*60)
    
    print(f"\n📈 Overall Statistics:")
    print(f"   Total Runs: {metrics.total_runs}")
    print(f"   Proposal Rate: {metrics.proposal_rate:.1%}")
    print(f"   Stress Rate: {metrics.stress_rate:.1%}")
    print(f"   Mean Confidence: {metrics.mean_confidence:.2f}")
    print(f"   Max Consecutive Stress: {metrics.max_consecutive_stress}")
    
    if metrics.assessment_distribution:
        print(f"\n🎯 Assessment Distribution:")
        # Sort by count (descending)
        sorted_assessments = sorted(
            metrics.assessment_distribution.items(),
            key=lambda x: x[1],
            reverse=True
        )
        for assessment_type, count in sorted_assessments:
            percentage = (count / metrics.total_runs * 100) if metrics.total_runs > 0 else 0
            print(f"   {assessment_type:20s}: {count:3d} ({percentage:5.1f}%)")
    
    print("\n" + "="*60 + "\n")


def display_backtest(result: BacktestResult) -> None:
    """
    Display formatted backtest results.
    
    Args:
        result: BacktestResult to display
    """
    print("\n📈 Jarvis Historical Stress Simulation")
    print("="*60)
    
    print(f"\n📅 Backtest Period:")
    print(f"   Start Date: {result.start_date}")
    print(f"   End Date: {result.end_date}")
    print(f"   Trading Days: {result.total_days:,}")
    print(f"   Stress Days (VIX > 35): {result.stress_days} ({result.stress_days/result.total_days*100:.1f}%)")
    print(f"   Exposure Reduction Days: {result.reduction_days}")
    
    print(f"\n💰 Total Returns:")
    print(f"   Benchmark (1.0 always): {result.total_return_benchmark:>8.1%}")
    print(f"   System (0.5 @ VIX>35):  {result.total_return_system:>8.1%}")
    
    diff = result.total_return_system - result.total_return_benchmark
    if diff > 0:
        print(f"   Difference:             {diff:>8.1%} ✅ System outperformed")
    else:
        print(f"   Difference:             {diff:>8.1%} ⚠️  System underperformed")
    
    print(f"\n📊 Annualized Volatility:")
    print(f"   Benchmark: {result.annual_vol_benchmark:>6.1%}")
    print(f"   System:    {result.annual_vol_system:>6.1%}")
    
    vol_reduction = (result.annual_vol_benchmark - result.annual_vol_system) / result.annual_vol_benchmark
    if vol_reduction > 0:
        print(f"   Reduction: {vol_reduction:>6.1%} ✅ Lower volatility")
    else:
        print(f"   Reduction: {vol_reduction:>6.1%}")
    
    print(f"\n📉 Maximum Drawdown:")
    print(f"   Benchmark: {result.max_drawdown_benchmark:>6.1%}")
    print(f"   System:    {result.max_drawdown_system:>6.1%}")
    
    dd_improvement = result.max_drawdown_benchmark - result.max_drawdown_system
    if dd_improvement > 0:
        print(f"   Improvement: {dd_improvement:>6.1%} ✅ Shallower drawdown")
    else:
        print(f"   Improvement: {dd_improvement:>6.1%}")
    
    print(f"\n🎯 Summary:")
    print(f"   Simple rule: Reduce exposure to 50% when VIX > 35")
    print(f"   Historical analysis - NOT a trading recommendation")
    print(f"   Past performance does not guarantee future results")
    
    print("\n" + "="*60 + "\n")


def main():
    """
    Main execution flow for Jarvis Financial Advisor
    
    PHASE 4: Real market data integration
    PHASE 5: Lightweight metrics module
    """
    
    # Parse CLI arguments
    parser = argparse.ArgumentParser(description="Jarvis Financial Advisor")
    parser.add_argument(
        "--metrics",
        action="store_true",
        help="Display system metrics from history and exit"
    )
    parser.add_argument(
        "--backtest",
        action="store_true",
        help="Run historical stress simulation and exit"
    )
    parser.add_argument(
        "--backtest-years",
        type=int,
        default=10,
        help="Number of years for backtest (default: 10)"
    )
    parser.add_argument(
        "--regime-backtest",
        action="store_true",
        help="Run regime adaptive backtest (VIX + SMA200) and exit"
    )
    parser.add_argument(
        "--regime-years",
        type=int,
        default=10,
        help="Number of years for regime backtest (default: 10)"
    )
    parser.add_argument(
        "--probabilistic-backtest",
        action="store_true",
        help="Run probabilistic multi-agent backtest (continuous exposure) and exit"
    )
    parser.add_argument(
        "--probabilistic-years",
        type=int,
        default=10,
        help="Number of years for probabilistic backtest (default: 10)"
    )
    parser.add_argument(
        "--probabilistic-robustness",
        action="store_true",
        help="Run robustness validation with rolling subperiods and exit"
    )
    parser.add_argument(
        "--robustness-years",
        type=int,
        default=10,
        help="Total years for robustness test (default: 10)"
    )
    parser.add_argument(
        "--robustness-window",
        type=int,
        default=5,
        help="Window size in years for rolling subperiods (default: 5)"
    )
    parser.add_argument(
        "--multi-asset-backtest",
        action="store_true",
        help="Run multi-asset allocation backtest (SPY, QQQ, TLT, GLD) and exit"
    )
    parser.add_argument(
        "--multi-asset-years",
        type=int,
        default=10,
        help="Number of years for multi-asset backtest (default: 10)"
    )
    args = parser.parse_args()
    
    # If --regime-backtest flag, run regime adaptive simulation and exit
    if args.regime_backtest:
        print("🔬 Starting regime adaptive backtest (VIX + SMA200)...")
        print(f"Fetching {args.regime_years} years of data (this may take 10-30 seconds)")
        print()
        try:
            simulator = RegimeAdaptiveSimulator()
            result = simulator.run_backtest(years=args.regime_years)
            
            if result is None:
                print("❌ Failed to run regime backtest - historical data unavailable")
                return
            
            print(simulator.format_results(result))
            return
        except Exception as e:
            print(f"❌ Unexpected error running regime backtest: {e}")
            import traceback
            traceback.print_exc()
            return
    
    # If --probabilistic-backtest flag, run probabilistic multi-agent simulation and exit
    if args.probabilistic_backtest:
        print("🔬 Starting probabilistic multi-agent backtest (continuous exposure)...")
        print(f"Fetching {args.probabilistic_years} years of data (this may take 10-30 seconds)")
        print()
        try:
            simulator = ProbabilisticSimulator()
            result = simulator.run_backtest(years=args.probabilistic_years)
            
            if result is None:
                print("❌ Failed to run probabilistic backtest - historical data unavailable")
                return
            
            print(result)
            print(simulator.compare_with_benchmark(result))
            return
        except Exception as e:
            print(f"❌ Unexpected error running probabilistic backtest: {e}")
            import traceback
            traceback.print_exc()
            return
    
    # If --probabilistic-robustness flag, run robustness validation and exit
    if args.probabilistic_robustness:
        print("🔬 Starting probabilistic engine robustness validation...")
        print(f"Rolling {args.robustness_window}-year windows over {args.robustness_years}-year period")
        print()
        try:
            report = run_robustness_validation(
                years=args.robustness_years,
                window=args.robustness_window
            )
            
            if report is None:
                print("❌ Failed to run robustness validation - insufficient data")
                return
            
            # Report is already printed by the function
            return
        except Exception as e:
            print(f"❌ Unexpected error running robustness validation: {e}")
            import traceback
            traceback.print_exc()
            return
    
    # If --multi-asset-backtest flag, run multi-asset allocation and exit
    if args.multi_asset_backtest:
        print("🔬 Starting multi-asset allocation backtest (SPY, QQQ, TLT, GLD)...")
        print(f"Fetching {args.multi_asset_years} years of data (this may take 10-30 seconds)")
        print()
        try:
            simulator = MultiAssetSimulator()
            result = simulator.run_backtest(years=args.multi_asset_years)
            
            if result is None:
                print("❌ Failed to run multi-asset backtest - historical data unavailable")
                return
            
            print(result)
            print(simulator.compare_with_spy(result))
            return
        except Exception as e:
            print(f"❌ Unexpected error running multi-asset backtest: {e}")
            import traceback
            traceback.print_exc()
            return
    
    # If --backtest flag, run historical simulation and exit
    if args.backtest:
        print("🔬 Starting historical stress simulation...")
        print(f"Fetching {args.backtest_years} years of data (this may take 10-30 seconds)")
        print()
        try:
            simulator = StressSimulator()
            result = simulator.run_backtest(years=args.backtest_years)
            
            if result is None:
                print("❌ Failed to run backtest - historical data unavailable")
                return
            
            display_backtest(result)
            return
        except Exception as e:
            print(f"❌ Unexpected error running backtest: {e}")
            import traceback
            traceback.print_exc()
            return
    
    # If --metrics flag, compute and display metrics, then exit
    if args.metrics:
        try:
            engine = MetricsEngine()
            metrics = engine.compute_metrics()
            display_metrics(metrics)
            return
        except ValueError as e:
            print(f"❌ Error: {e}")
            return
        except Exception as e:
            print(f"❌ Unexpected error computing metrics: {e}")
            return
    
    # Run normal advisory pipeline
    print("🤖 Starting Jarvis Financial Advisor (PHASE 4 - Real Market Data)")
    print("="*60)
    
    result = run_pipeline(verbose=True)
    
    if not result["success"]:
        print("\n" + "="*60)
        print("⚠️  Jarvis execution aborted - market data unavailable")
        print("="*60 + "\n")
        return
    
    print("\n" + "="*60)
    print("✅ Jarvis Financial Advisor execution complete")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
