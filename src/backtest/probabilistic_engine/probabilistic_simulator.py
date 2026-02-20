"""
Probabilistic Multi-Agent Backtest Simulator

Core engine for probabilistic backtesting using continuous exposure.

Key Features:
- Continuous exposure between 0.4 and 1.15
- Three probabilistic agents (Trend, Momentum, Volatility)
- Weighted signal synthesis
- No lookahead bias (exposure(t) uses data from t-1)
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
import yfinance as yf

from .agents import evaluate_all_agents
from .synthesizer import SignalSynthesizer
from .exposure_model import ContinuousExposureModel
from .breadth_agent import BreadthAgent
from .risk_on_off_agent import RiskOnOffAgent


@dataclass
class ProbabilisticBacktestResult:
    """Results from probabilistic backtest."""
    
    # Basic metrics
    total_return: float
    cagr: float
    volatility: float
    sharpe_ratio: float
    max_drawdown: float
    calmar_ratio: float
    
    # Exposure metrics
    avg_exposure: float
    exposure_std: float
    min_exposure: float
    max_exposure: float
    
    # Trading metrics
    avg_daily_turnover: float  # Average daily change in exposure
    
    # Time series
    dates: list
    prices: list
    strategy_values: list
    exposures: list
    
    # Agent scores (for analysis)
    trend_scores: list
    momentum_scores: list
    volatility_scores: list
    composite_scores: list
    
    def __str__(self):
        """Format results for display."""
        return f"""
╔══════════════════════════════════════════════════════════════╗
║            PROBABILISTIC MULTI-AGENT BACKTEST                ║
╠══════════════════════════════════════════════════════════════╣
║ Return Metrics                                               ║
║   Total Return:        {self.total_return:>8.1f}%                           ║
║   CAGR:                {self.cagr:>8.1f}%                           ║
║   Volatility (ann):    {self.volatility:>8.1f}%                           ║
║   Sharpe Ratio:        {self.sharpe_ratio:>8.2f}                             ║
║                                                              ║
║ Risk Metrics                                                 ║
║   Max Drawdown:        {self.max_drawdown:>8.1f}%                           ║
║   Calmar Ratio:        {self.calmar_ratio:>8.2f}                             ║
║                                                              ║
║ Exposure Metrics                                             ║
║   Avg Exposure:        {self.avg_exposure:>8.1f}%                           ║
║   Exposure Std:        {self.exposure_std:>8.1f}%                           ║
║   Exposure Range:      [{self.min_exposure:.2f}, {self.max_exposure:.2f}]                      ║
║   Avg Daily Turnover:  {self.avg_daily_turnover:>8.3f}                            ║
║                                                              ║
║ Strategy: Continuous probabilistic exposure                 ║
║ Agents: Trend (40%), Momentum (35%), Volatility (25%)      ║
╚══════════════════════════════════════════════════════════════╝
"""


class ProbabilisticSimulator:
    """
    Runs probabilistic backtest with continuous exposure.
    
    Uses three agents:
    - TrendAgent: Price vs SMA200
    - MomentumAgent: 20-day and 126-day momentum
    - VolatilityAgent: VIX-based risk assessment
    
    Combines signals and maps to continuous exposure [0.4, 1.15].
    """
    
    def __init__(self):
        self.synthesizer = SignalSynthesizer()
        self.exposure_model = ContinuousExposureModel()
        self.breadth_agent = BreadthAgent(window=20)
        self.risk_agent = RiskOnOffAgent(window=20)
    
    def run_backtest(self, years: int = 10) -> ProbabilisticBacktestResult:
        """
        Run probabilistic backtest over specified period.
        
        Args:
            years: Number of years to backtest
            
        Returns:
            ProbabilisticBacktestResult with all metrics
        """
        print(f"\n🔄 Fetching data for {years}-year backtest...")
        
        # Fetch data
        end_date = datetime.now()
        start_date = end_date - timedelta(days=years * 365 + 30)
        
        # Download S&P 500, VIX, and TLT
        sp500 = yf.download("^GSPC", start=start_date, end=end_date, progress=False)
        vix = yf.download("^VIX", start=start_date, end=end_date, progress=False)
        tlt = yf.download("TLT", start=start_date, end=end_date, progress=False)
        
        # Ensure we have data
        if sp500.empty or vix.empty or tlt.empty:
            print("❌ Failed to download data")
            return None
        
        # Extract Close prices (handle MultiIndex columns)
        if isinstance(sp500.columns, pd.MultiIndex):
            sp500_close = sp500['Close'].iloc[:, 0]
        else:
            sp500_close = sp500['Close']
        
        if isinstance(vix.columns, pd.MultiIndex):
            vix_close = vix['Close'].iloc[:, 0]
        else:
            vix_close = vix['Close']
        
        if isinstance(tlt.columns, pd.MultiIndex):
            tlt_close = tlt['Close'].iloc[:, 0]
        else:
            tlt_close = tlt['Close']
        
        # Align data (join on date index)
        df = pd.DataFrame({
            'price': sp500_close,
            'vix': vix_close,
            'tlt': tlt_close
        })
        df = df.dropna()
        
        print(f"✓ Downloaded {len(df)} trading days")
        
        # Calculate indicators
        print("🔄 Calculating indicators...")
        df['sma200'] = df['price'].rolling(window=200).mean()
        df['momentum_20'] = df['price'].pct_change(20)
        df['momentum_126'] = df['price'].pct_change(126)
        df['returns'] = df['price'].pct_change()
        
        # Drop initial rows with NaN (need 200 days for SMA200)
        df = df.dropna()
        print(f"✓ Indicators ready ({len(df)} valid days)")
        
        # Compute market breadth scores
        df['breadth_score'] = self.breadth_agent.compute_score(df['price'])
        
        # Compute risk on/off signal
        df['risk_signal'] = self.risk_agent.compute_signal(df['price'], df['tlt'])
        
        # Initialize storage
        exposures = []
        trend_scores = []
        momentum_scores = []
        volatility_scores = []
        composite_scores = []
        
        print("🔄 Calculating continuous exposures...")
        
        # Calculate exposures for each day
        # CRITICAL: exposure(t) uses data from t-1 to avoid lookahead bias
        for i in range(len(df)):
            if i == 0:
                # First day: use neutral exposure
                exposure = 1.0
                exposures.append(exposure)
                trend_scores.append(0.5)
                momentum_scores.append(0.5)
                volatility_scores.append(0.5)
                composite_scores.append(0.5)
                continue
            
            # Use previous day's data
            prev_idx = df.index[i - 1]
            price = df.loc[prev_idx, 'price']
            sma200 = df.loc[prev_idx, 'sma200']
            mom_20 = df.loc[prev_idx, 'momentum_20']
            mom_126 = df.loc[prev_idx, 'momentum_126']
            vix_level = df.loc[prev_idx, 'vix']
            
            # Evaluate agents
            agent_scores = evaluate_all_agents(
                price=price,
                sma200=sma200,
                momentum_20=mom_20,
                momentum_126=mom_126,
                vix=vix_level
            )
            
            # Store individual scores
            trend_scores.append(agent_scores['trend'])
            momentum_scores.append(agent_scores['momentum'])
            volatility_scores.append(agent_scores['volatility'])
            
            # Synthesize composite score
            composite = self.synthesizer.synthesize(agent_scores)
            composite_scores.append(composite)
            
            # Calculate base exposure from composite score
            base_exposure = self.exposure_model.calculate_exposure(composite)
            
            # Apply market breadth adjustment
            breadth_score = df.loc[prev_idx, 'breadth_score']
            breadth_adjustment = self.breadth_agent.compute_exposure_adjustment(breadth_score)
            
            # Apply risk on/off adjustment
            risk_signal = df.loc[prev_idx, 'risk_signal']
            risk_adjustment = self.risk_agent.compute_exposure_adjustment(risk_signal)
            
            # Final exposure = base + breadth + risk adjustments, clamped to [0.4, 1.15]
            exposure = base_exposure + breadth_adjustment + risk_adjustment
            exposure = max(0.4, min(1.15, exposure))
            
            exposures.append(exposure)
        
        print("✓ Exposures calculated")
        
        # Calculate strategy returns
        print("🔄 Calculating strategy returns...")
        df['exposure'] = exposures
        df['strategy_return'] = df['returns'] * df['exposure']
        
        # Cumulative returns
        df['strategy_value'] = (1 + df['strategy_return']).cumprod()
        df['market_value'] = (1 + df['returns']).cumprod()
        
        # Calculate metrics
        final_value = df['strategy_value'].iloc[-1]
        total_return = (final_value - 1) * 100
        
        # CAGR
        n_years = len(df) / 252.0  # Trading days per year
        cagr = (pow(final_value, 1 / n_years) - 1) * 100
        
        # Volatility (annualized)
        volatility = df['strategy_return'].std() * np.sqrt(252) * 100
        
        # Sharpe ratio (assume 0% risk-free rate)
        avg_return = df['strategy_return'].mean()
        std_return = df['strategy_return'].std()
        sharpe = (avg_return / std_return) * np.sqrt(252) if std_return > 0 else 0
        
        # Maximum drawdown
        cumulative = df['strategy_value']
        running_max = cumulative.cummax()
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = drawdown.min() * 100
        
        # Calmar ratio
        calmar = cagr / abs(max_drawdown) if max_drawdown != 0 else 0
        
        # Exposure statistics
        exposures_array = np.array(exposures)
        avg_exposure = np.mean(exposures_array) * 100
        exposure_std = np.std(exposures_array) * 100
        min_exposure = np.min(exposures_array)
        max_exposure = np.max(exposures_array)
        
        # Daily turnover (average change in exposure)
        exposure_changes = np.abs(np.diff(exposures_array))
        avg_daily_turnover = np.mean(exposure_changes)
        
        print("✓ Metrics calculated")
        
        # Prepare time series for result
        dates = df.index.tolist()
        prices = df['price'].tolist()
        strategy_values = df['strategy_value'].tolist()
        
        result = ProbabilisticBacktestResult(
            total_return=total_return,
            cagr=cagr,
            volatility=volatility,
            sharpe_ratio=sharpe,
            max_drawdown=max_drawdown,
            calmar_ratio=calmar,
            avg_exposure=avg_exposure,
            exposure_std=exposure_std,
            min_exposure=min_exposure,
            max_exposure=max_exposure,
            avg_daily_turnover=avg_daily_turnover,
            dates=dates,
            prices=prices,
            strategy_values=strategy_values,
            exposures=exposures,
            trend_scores=trend_scores,
            momentum_scores=momentum_scores,
            volatility_scores=volatility_scores,
            composite_scores=composite_scores
        )
        
        return result
    
    def compare_with_benchmark(self, result: ProbabilisticBacktestResult) -> str:
        """
        Compare probabilistic strategy with buy-and-hold benchmark.
        
        Args:
            result: Backtest result
            
        Returns:
            Comparison string
        """
        # Calculate benchmark metrics
        prices = np.array(result.prices)
        returns = np.diff(prices) / prices[:-1]
        
        benchmark_value = prices[-1] / prices[0]
        benchmark_return = (benchmark_value - 1) * 100
        
        n_years = len(prices) / 252.0
        benchmark_cagr = (pow(benchmark_value, 1 / n_years) - 1) * 100
        
        benchmark_volatility = np.std(returns) * np.sqrt(252) * 100
        
        benchmark_sharpe = (np.mean(returns) / np.std(returns)) * np.sqrt(252)
        
        cumulative = np.cumprod(1 + returns)
        running_max = np.maximum.accumulate(cumulative)
        drawdown = (cumulative - running_max) / running_max
        benchmark_dd = np.min(drawdown) * 100
        
        benchmark_calmar = benchmark_cagr / abs(benchmark_dd) if benchmark_dd != 0 else 0
        
        return f"""
╔══════════════════════════════════════════════════════════════╗
║               STRATEGY vs BENCHMARK COMPARISON               ║
╠══════════════════════════════════════════════════════════════╣
║                    Strategy    Benchmark    Difference       ║
║ Total Return   {result.total_return:>9.1f}%   {benchmark_return:>9.1f}%   {result.total_return - benchmark_return:>+9.1f}%      ║
║ CAGR           {result.cagr:>9.1f}%   {benchmark_cagr:>9.1f}%   {result.cagr - benchmark_cagr:>+9.1f}%      ║
║ Volatility     {result.volatility:>9.1f}%   {benchmark_volatility:>9.1f}%   {result.volatility - benchmark_volatility:>+9.1f}%      ║
║ Sharpe         {result.sharpe_ratio:>9.2f}    {benchmark_sharpe:>9.2f}    {result.sharpe_ratio - benchmark_sharpe:>+9.2f}       ║
║ Max DD         {result.max_drawdown:>9.1f}%   {benchmark_dd:>9.1f}%   {result.max_drawdown - benchmark_dd:>+9.1f}%      ║
║ Calmar         {result.calmar_ratio:>9.2f}    {benchmark_calmar:>9.2f}    {result.calmar_ratio - benchmark_calmar:>+9.2f}       ║
╚══════════════════════════════════════════════════════════════╝

Benchmark: Buy-and-hold S&P 500 (100% exposure)
"""


def run_probabilistic_backtest(years: int = 10) -> ProbabilisticBacktestResult:
    """
    Convenience function to run probabilistic backtest.
    
    Args:
        years: Number of years to backtest
        
    Returns:
        ProbabilisticBacktestResult
    """
    simulator = ProbabilisticSimulator()
    result = simulator.run_backtest(years=years)
    
    # Print results
    print(result)
    print(simulator.compare_with_benchmark(result))
    
    return result
