"""
Robustness Validation for Probabilistic Engine

Tests strategy stability using rolling subperiod backtests.

Key Metrics:
- Sharpe consistency across periods
- Maximum drawdown stability
- Return consistency
- Exposure behavior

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
class SubperiodResult:
    """Results from a single subperiod backtest."""
    start_date: str
    end_date: str
    duration_days: int
    total_return: float
    cagr: float
    sharpe_ratio: float
    max_drawdown: float
    calmar_ratio: float
    avg_exposure: float
    volatility: float
    

@dataclass
class RobustnessReport:
    """Comprehensive robustness analysis."""
    subperiod_results: list  # List of SubperiodResult
    
    # Sharpe statistics
    mean_sharpe: float
    std_sharpe: float
    min_sharpe: float
    max_sharpe: float
    
    # Return statistics
    mean_return: float
    std_return: float
    
    # Drawdown statistics
    mean_max_dd: float
    worst_max_dd: float
    
    # Exposure statistics
    mean_exposure: float
    std_exposure: float
    
    # Stability score (0-100)
    stability_score: float
    
    def __str__(self):
        """Format robustness report."""
        table_rows = []
        for i, result in enumerate(self.subperiod_results, 1):
            row = (
                f"║ Window {i:2d} │ {result.start_date} - {result.end_date} │ "
                f"{result.sharpe_ratio:6.2f} │ {result.max_drawdown:7.1f}% │ "
                f"{result.total_return:8.1f}% │ {result.avg_exposure:6.1f}% ║"
            )
            table_rows.append(row)
        
        return f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║              PROBABILISTIC ENGINE ROBUSTNESS VALIDATION                      ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Rolling Subperiod Analysis                                                   ║
╠═════════════╦═════════════════════════╦════════╦═════════╦══════════╦════════╣
║   Period    │      Date Range         │ Sharpe │  Max DD │  Return  │ Exp %  ║
╠═════════════╪═════════════════════════╪════════╪═════════╪══════════╪════════╣
{''.join(chr(10).join(table_rows))}
╠══════════════════════════════════════════════════════════════════════════════╣
║ Stability Metrics                                                            ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Sharpe Ratio                                                                 ║
║   Mean:              {self.mean_sharpe:>6.2f}                                                 ║
║   Std Dev:           {self.std_sharpe:>6.2f}                                                 ║
║   Range:             [{self.min_sharpe:.2f}, {self.max_sharpe:.2f}]                                          ║
║                                                                              ║
║ Maximum Drawdown                                                             ║
║   Mean:              {self.mean_max_dd:>6.1f}%                                                ║
║   Worst:             {self.worst_max_dd:>6.1f}%                                                ║
║                                                                              ║
║ Total Return                                                                 ║
║   Mean:              {self.mean_return:>6.1f}%                                                ║
║   Std Dev:           {self.std_return:>6.1f}%                                                ║
║                                                                              ║
║ Exposure                                                                     ║
║   Mean:              {self.mean_exposure:>6.1f}%                                                ║
║   Consistency:       {self.std_exposure:>6.1f}% (std)                                         ║
║                                                                              ║
║ STABILITY SCORE:     {self.stability_score:>6.1f} / 100.0                                         ║
║   (Higher = more consistent across periods)                                 ║
╚══════════════════════════════════════════════════════════════════════════════╝

Interpretation:
- Stability Score > 70: Highly robust strategy
- Stability Score 50-70: Moderately robust
- Stability Score < 50: Period-dependent performance
"""


class RobustnessValidator:
    """
    Validates probabilistic engine robustness using rolling windows.
    """
    
    def __init__(self):
        self.synthesizer = SignalSynthesizer()
        self.exposure_model = ContinuousExposureModel()
        self.breadth_agent = BreadthAgent(window=20)
        self.risk_agent = RiskOnOffAgent(window=20)
    
    def run_rolling_subperiods(self, years: int = 10, window: int = 5) -> RobustnessReport:
        """
        Run rolling subperiod backtests to validate robustness.
        
        Args:
            years: Total historical period
            window: Window size in years
            
        Returns:
            RobustnessReport with comprehensive stability metrics
        """
        print(f"\n🔬 ROBUSTNESS VALIDATION: {window}-year rolling windows over {years}-year period")
        print(f"🔄 Fetching {years} years of historical data...")
        
        # Download full dataset once
        end_date = datetime.now()
        start_date = end_date - timedelta(days=years * 365 + 30)
        
        sp500 = yf.download("^GSPC", start=start_date, end=end_date, progress=False)
        vix = yf.download("^VIX", start=start_date, end=end_date, progress=False)
        tlt = yf.download("TLT", start=start_date, end=end_date, progress=False)
        
        # Handle MultiIndex columns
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
        
        # Create full dataframe
        df_full = pd.DataFrame({
            'price': sp500_close,
            'vix': vix_close,
            'tlt': tlt_close
        }).dropna()
        
        # Calculate indicators on full dataset
        df_full['sma200'] = df_full['price'].rolling(window=200).mean()
        df_full['momentum_20'] = df_full['price'].pct_change(20)
        df_full['momentum_126'] = df_full['price'].pct_change(126)
        df_full['returns'] = df_full['price'].pct_change()
        df_full = df_full.dropna()
        
        # Compute market breadth scores on full dataset
        df_full['breadth_score'] = self.breadth_agent.compute_score(df_full['price'])
        
        # Compute risk on/off signal on full dataset
        df_full['risk_signal'] = self.risk_agent.compute_signal(df_full['price'], df_full['tlt'])
        
        print(f"✓ Downloaded {len(df_full)} valid trading days")
        
        # Calculate number of rolling windows
        trading_days_per_year = 252
        window_days = window * trading_days_per_year
        step_days = trading_days_per_year  # Roll forward 1 year at a time
        
        num_windows = (len(df_full) - window_days) // step_days + 1
        
        if num_windows < 2:
            print(f"⚠️  Insufficient data for rolling windows (need at least {window_days} days)")
            print(f"   Available: {len(df_full)} days")
            return None
        
        print(f"🔄 Running {num_windows} rolling {window}-year windows...")
        print()
        
        subperiod_results = []
        
        # Run backtest on each window
        for i in range(num_windows):
            start_idx = i * step_days
            end_idx = start_idx + window_days
            
            if end_idx > len(df_full):
                break
            
            # Extract window
            df_window = df_full.iloc[start_idx:end_idx].copy()
            
            window_start = df_window.index[0].strftime('%Y-%m-%d')
            window_end = df_window.index[-1].strftime('%Y-%m-%d')
            
            print(f"  Window {i+1}/{num_windows}: {window_start} to {window_end} ({len(df_window)} days)")
            
            # Run probabilistic strategy on this window
            result = self._backtest_window(df_window)
            
            if result:
                result.start_date = window_start
                result.end_date = window_end
                subperiod_results.append(result)
        
        print(f"\n✓ Completed {len(subperiod_results)} subperiod backtests")
        print("🔄 Computing robustness metrics...")
        
        # Compute aggregate statistics
        sharpe_values = [r.sharpe_ratio for r in subperiod_results]
        return_values = [r.total_return for r in subperiod_results]
        dd_values = [r.max_drawdown for r in subperiod_results]
        exposure_values = [r.avg_exposure for r in subperiod_results]
        
        mean_sharpe = np.mean(sharpe_values)
        std_sharpe = np.std(sharpe_values)
        min_sharpe = np.min(sharpe_values)
        max_sharpe = np.max(sharpe_values)
        
        mean_return = np.mean(return_values)
        std_return = np.std(return_values)
        
        mean_max_dd = np.mean(dd_values)
        worst_max_dd = np.min(dd_values)  # Most negative
        
        mean_exposure = np.mean(exposure_values)
        std_exposure = np.std(exposure_values)
        
        # Calculate stability score (0-100)
        # Based on:
        # - Low Sharpe std (30%)
        # - High min Sharpe (30%)
        # - Consistent returns (20%)
        # - Consistent exposure (20%)
        
        sharpe_consistency = max(0, 100 - std_sharpe * 50)  # Lower std = better
        sharpe_floor = min(100, max(0, min_sharpe * 50))     # Higher min = better
        return_consistency = max(0, 100 - std_return * 0.5)  # Lower std = better
        exposure_consistency = max(0, 100 - std_exposure * 2) # Lower std = better
        
        stability_score = (
            0.30 * sharpe_consistency +
            0.30 * sharpe_floor +
            0.20 * return_consistency +
            0.20 * exposure_consistency
        )
        
        report = RobustnessReport(
            subperiod_results=subperiod_results,
            mean_sharpe=mean_sharpe,
            std_sharpe=std_sharpe,
            min_sharpe=min_sharpe,
            max_sharpe=max_sharpe,
            mean_return=mean_return,
            std_return=std_return,
            mean_max_dd=mean_max_dd,
            worst_max_dd=worst_max_dd,
            mean_exposure=mean_exposure,
            std_exposure=std_exposure,
            stability_score=stability_score
        )
        
        return report
    
    def _backtest_window(self, df: pd.DataFrame) -> SubperiodResult:
        """
        Run probabilistic backtest on a data window.
        
        Args:
            df: DataFrame with price, vix, indicators, returns
            
        Returns:
            SubperiodResult
        """
        # Calculate exposures
        exposures = []
        
        for i in range(len(df)):
            if i == 0:
                exposures.append(1.0)  # Neutral start
                continue
            
            # Use previous day's data (no lookahead bias)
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
            
            # Synthesize and calculate exposure
            composite = self.synthesizer.synthesize(agent_scores)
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
        
        # Calculate strategy returns
        df = df.copy()
        df['exposure'] = exposures
        df['strategy_return'] = df['returns'] * df['exposure']
        df['strategy_value'] = (1 + df['strategy_return']).cumprod()
        
        # Metrics
        final_value = df['strategy_value'].iloc[-1]
        total_return = (final_value - 1) * 100
        
        n_years = len(df) / 252.0
        cagr = (pow(final_value, 1 / n_years) - 1) * 100
        
        volatility = df['strategy_return'].std() * np.sqrt(252) * 100
        
        avg_return = df['strategy_return'].mean()
        std_return = df['strategy_return'].std()
        sharpe = (avg_return / std_return) * np.sqrt(252) if std_return > 0 else 0
        
        cumulative = df['strategy_value']
        running_max = cumulative.cummax()
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = drawdown.min() * 100
        
        calmar = cagr / abs(max_drawdown) if max_drawdown != 0 else 0
        
        avg_exposure = np.mean(exposures) * 100
        
        return SubperiodResult(
            start_date="",  # Set by caller
            end_date="",    # Set by caller
            duration_days=len(df),
            total_return=total_return,
            cagr=cagr,
            sharpe_ratio=sharpe,
            max_drawdown=max_drawdown,
            calmar_ratio=calmar,
            avg_exposure=avg_exposure,
            volatility=volatility
        )


def run_robustness_validation(years: int = 10, window: int = 5) -> RobustnessReport:
    """
    Convenience function to run robustness validation.
    
    Args:
        years: Total historical period
        window: Window size in years
        
    Returns:
        RobustnessReport
    """
    validator = RobustnessValidator()
    report = validator.run_rolling_subperiods(years=years, window=window)
    
    if report:
        print(report)
    
    return report
