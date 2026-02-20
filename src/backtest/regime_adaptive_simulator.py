"""
Regime Adaptive Backtest Simulator

Compares 3 strategies over historical data:
1) Benchmark: exposure = 1.0 always
2) VIX-only: exposure = 0.5 when VIX > 35, else 1.0
3) Regime Adaptive: combines VIX + SMA200

CRITICAL: All exposure decisions use t-1 data to prevent lookahead bias.

Historical simulation only. Not a trading recommendation.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import pandas as pd
import numpy as np


@dataclass
class RegimeBacktestResult:
    """Results comparing 3 backtest strategies"""
    
    # Total returns
    total_return_benchmark: float
    total_return_vix_only: float
    total_return_regime: float
    
    # CAGR (annualized returns)
    cagr_benchmark: float
    cagr_vix_only: float
    cagr_regime: float
    
    # Volatility (annualized)
    annual_vol_benchmark: float
    annual_vol_vix_only: float
    annual_vol_regime: float
    
    # Sharpe ratio (return / volatility)
    sharpe_benchmark: float
    sharpe_vix_only: float
    sharpe_regime: float
    
    # Max drawdown
    max_drawdown_benchmark: float
    max_drawdown_vix_only: float
    max_drawdown_regime: float
    
    # Calmar ratio (CAGR / abs(max_drawdown))
    calmar_benchmark: float
    calmar_vix_only: float
    calmar_regime: float
    
    # Regime-specific metrics
    regime_switches: int
    invested_ratio: float  # Average exposure for regime strategy
    bearish_confirmed_days: int  # Days with price < SMA200 AND momentum < 0
    bearish_confirmed_5d_days: int  # Days with bearish condition persisting for 5 days
    bearish_confirmed_multiscale_days: int  # Days with dual momentum (20d + 126d) + 5-day persistence
    bull_confirmed_20d_days: int  # Days with confirmed bull (price > SMA200, both momentums > 0, 20-day persistence)
    
    # Metadata
    start_date: str
    end_date: str
    total_days: int


class RegimeAdaptiveSimulator:
    """
    Historical backtest comparing 3 strategies:
    
    1. Benchmark: Always 100% invested
    2. VIX-only: Reduce to 50% when VIX > 35
    3. Regime Adaptive: VIX + SMA200 regime detection
    
    Regime Logic:
    - If VIX(t-1) > 35: exposure = 0.5 (stress mode)
    - Elif Price(t-1) > SMA200(t-1): exposure = 1.0 (bull mode)
    - Else: exposure = 0.7 (bear/neutral mode)
    """
    
    VIX_STRESS_THRESHOLD = 35.0
    STRESS_EXPOSURE = 0.5
    BULL_EXPOSURE = 1.0
    BULL_CONFIRMED_EXPOSURE = 1.1
    BEAR_EXPOSURE = 0.7
    SMA_WINDOW = 200
    MOMENTUM_WINDOW = 20
    MOMENTUM_WINDOW_LONG = 126
    PERSISTENCE_WINDOW = 5
    BULL_PERSISTENCE_WINDOW = 20
    
    def __init__(self):
        self.spy_ticker = "^GSPC"
        self.vix_ticker = "^VIX"
    
    def run_backtest(self, years: int = 10) -> RegimeBacktestResult:
        """
        Run historical backtest comparing 3 strategies.
        
        Args:
            years: Number of years to backtest
            
        Returns:
            RegimeBacktestResult with comprehensive metrics
        """
        print(f"\n{'='*80}")
        print(f"REGIME ADAPTIVE BACKTEST — {years} YEARS")
        print(f"{'='*80}\n")
        
        # Fetch data with SMA200 warmup
        print(f"📊 Fetching {years} years + SMA200 warmup data...")
        spy_data, vix_data = self._fetch_data(years)
        
        # Align dates
        aligned_data = self._align_data(spy_data, vix_data)
        print(f"✅ Aligned data: {len(aligned_data)} trading days\n")
        
        # Calculate SMA200
        print("📈 Computing SMA200...")
        aligned_data = self._compute_sma200(aligned_data)
        
        # Build exposure arrays (with t-1 shift to prevent lookahead)
        print("🎯 Building exposure strategies (no lookahead bias)...")
        aligned_data = self._build_exposures(aligned_data)
        
        # Calculate strategy returns
        print("💰 Computing strategy returns...")
        benchmark_result = self._compute_strategy_returns(
            aligned_data, 'exposure_benchmark', 'returns_benchmark'
        )
        vix_result = self._compute_strategy_returns(
            aligned_data, 'exposure_vix', 'returns_vix'
        )
        regime_result = self._compute_strategy_returns(
            aligned_data, 'exposure_regime', 'returns_regime'
        )
        
        # Calculate regime switches and bearish confirmation days
        regime_switches = self._count_regime_switches(aligned_data)
        invested_ratio = np.mean([d['exposure_regime'] for d in aligned_data])
        bearish_confirmed = self._count_bearish_confirmed_days(aligned_data)
        bearish_confirmed_5d = self._count_bearish_confirmed_5d_days(aligned_data)
        bearish_confirmed_multiscale = self._count_bearish_confirmed_multiscale_days(aligned_data)
        bull_confirmed_20d = self._count_bull_confirmed_20d_days(aligned_data)
        
        # Extract metadata
        start_date = aligned_data[0]['date']
        end_date = aligned_data[-1]['date']
        total_days = len(aligned_data)
        actual_years = (pd.Timestamp(end_date) - pd.Timestamp(start_date)).days / 365.25
        
        # Build result
        result = RegimeBacktestResult(
            # Total returns
            total_return_benchmark=benchmark_result['total_return'],
            total_return_vix_only=vix_result['total_return'],
            total_return_regime=regime_result['total_return'],
            
            # CAGR
            cagr_benchmark=self._calculate_cagr(benchmark_result['total_return'], actual_years),
            cagr_vix_only=self._calculate_cagr(vix_result['total_return'], actual_years),
            cagr_regime=self._calculate_cagr(regime_result['total_return'], actual_years),
            
            # Volatility
            annual_vol_benchmark=benchmark_result['annual_vol'],
            annual_vol_vix_only=vix_result['annual_vol'],
            annual_vol_regime=regime_result['annual_vol'],
            
            # Sharpe
            sharpe_benchmark=benchmark_result['sharpe'],
            sharpe_vix_only=vix_result['sharpe'],
            sharpe_regime=regime_result['sharpe'],
            
            # Max drawdown
            max_drawdown_benchmark=benchmark_result['max_drawdown'],
            max_drawdown_vix_only=vix_result['max_drawdown'],
            max_drawdown_regime=regime_result['max_drawdown'],
            
            # Calmar
            calmar_benchmark=benchmark_result['calmar'],
            calmar_vix_only=vix_result['calmar'],
            calmar_regime=regime_result['calmar'],
            
            # Regime metrics
            regime_switches=regime_switches,
            invested_ratio=invested_ratio,
            bearish_confirmed_days=bearish_confirmed,
            bearish_confirmed_5d_days=bearish_confirmed_5d,
            bearish_confirmed_multiscale_days=bearish_confirmed_multiscale,
            bull_confirmed_20d_days=bull_confirmed_20d,
            
            # Metadata
            start_date=start_date,
            end_date=end_date,
            total_days=total_days
        )
        
        print("✅ Backtest complete\n")
        return result
    
    def _fetch_data(self, years: int) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Fetch SPY and VIX data with extra days for SMA200 warmup.
        
        Need: years * 252 trading days + 250 warmup days
        """
        import yfinance as yf
        
        # Calculate date range (add extra for SMA200 warmup + weekends)
        end_date = datetime.now()
        # Request more calendar days to ensure we get enough trading days
        start_date = end_date - timedelta(days=int(years * 365 + 500))
        
        # Fetch SPY (S&P 500)
        spy = yf.Ticker(self.spy_ticker)
        spy_data = spy.history(start=start_date, end=end_date)
        
        # Fetch VIX
        vix = yf.Ticker(self.vix_ticker)
        vix_data = vix.history(start=start_date, end=end_date)
        
        return spy_data, vix_data
    
    def _align_data(self, spy_data: pd.DataFrame, vix_data: pd.DataFrame) -> List[Dict]:
        """
        Align SPY and VIX data by date.
        Only keep dates where both have data.
        """
        aligned = []
        
        spy_data = spy_data.reset_index()
        vix_data = vix_data.reset_index()
        
        # Create date-indexed lookups
        spy_dict = {pd.Timestamp(row['Date']).date(): row for _, row in spy_data.iterrows()}
        vix_dict = {pd.Timestamp(row['Date']).date(): row for _, row in vix_data.iterrows()}
        
        # Find common dates
        common_dates = sorted(set(spy_dict.keys()) & set(vix_dict.keys()))
        
        for date in common_dates:
            spy_row = spy_dict[date]
            vix_row = vix_dict[date]
            
            aligned.append({
                'date': date.strftime('%Y-%m-%d'),
                'spy_close': float(spy_row['Close']),
                'vix': float(vix_row['Close']),
            })
        
        return aligned
    
    def _compute_sma200(self, aligned_data: List[Dict]) -> List[Dict]:
        """
        Compute 200-day simple moving average of SPY close prices.
        First 199 days will have NaN.
        """
        prices = [d['spy_close'] for d in aligned_data]
        
        sma200_values = []
        for i in range(len(prices)):
            if i < self.SMA_WINDOW - 1:
                sma200_values.append(np.nan)
            else:
                window = prices[i - self.SMA_WINDOW + 1: i + 1]
                sma200_values.append(np.mean(window))
        
        # Add to aligned data
        for i, value in enumerate(sma200_values):
            aligned_data[i]['sma200'] = value
        
        # Remove warmup period (first 199 days)
        aligned_data = [d for d in aligned_data if not np.isnan(d['sma200'])]
        
        return aligned_data
    
    def _build_exposures(self, aligned_data: List[Dict]) -> List[Dict]:
        """
        Build exposure arrays for all 3 strategies.
        
        CRITICAL: Use t-1 data for t decisions to prevent lookahead bias.
        
        For day i:
        - exposure(i) depends on VIX(i-1), Price(i-1), SMA200(i-1), Momentum(i-1)
        - exposure(i) is applied to returns(i)
        - Bearish condition must persist for 5 days before reducing exposure
        - Multi-scale momentum: both 20-day AND 126-day must be negative
        """
        # First pass: Calculate 20-day and 126-day momentum for all days
        for i in range(len(aligned_data)):
            # 20-day momentum
            if i < self.MOMENTUM_WINDOW:
                aligned_data[i]['momentum_20'] = 0.0  # Warmup period
            else:
                price_20_days_ago = aligned_data[i - self.MOMENTUM_WINDOW]['spy_close']
                curr_price = aligned_data[i]['spy_close']
                aligned_data[i]['momentum_20'] = (curr_price - price_20_days_ago) / price_20_days_ago
            
            # 126-day momentum (approximately 6 months)
            if i < self.MOMENTUM_WINDOW_LONG:
                aligned_data[i]['momentum_126'] = 0.0  # Warmup period
            else:
                price_126_days_ago = aligned_data[i - self.MOMENTUM_WINDOW_LONG]['spy_close']
                curr_price = aligned_data[i]['spy_close']
                aligned_data[i]['momentum_126'] = (curr_price - price_126_days_ago) / price_126_days_ago
        
        # Second pass: Calculate raw bearish and bull conditions (multi-scale)
        for i in range(len(aligned_data)):
            price = aligned_data[i]['spy_close']
            sma200 = aligned_data[i]['sma200']
            momentum_20 = aligned_data[i]['momentum_20']
            momentum_126 = aligned_data[i]['momentum_126']
            
            # Raw bearish condition: price < SMA200 AND momentum_20 < 0 AND momentum_126 < 0
            aligned_data[i]['bearish_raw'] = (
                price < sma200 and 
                momentum_20 < 0 and 
                momentum_126 < 0
            )
            
            # Raw bull condition: price > SMA200 AND momentum_20 > 0 AND momentum_126 > 0
            aligned_data[i]['bull_raw'] = (
                price > sma200 and
                momentum_20 > 0 and
                momentum_126 > 0
            )
        
        # Third pass: Calculate 5-day rolling confirmed bearish condition and 10-day bull condition
        for i in range(len(aligned_data)):
            # Bearish 5-day confirmation
            if i < self.PERSISTENCE_WINDOW - 1:
                # Not enough history for 5-day window
                aligned_data[i]['bearish_confirmed_5d'] = False
            else:
                # Check if all 5 previous days were bearish
                window_start = i - self.PERSISTENCE_WINDOW + 1
                all_bearish = all(
                    aligned_data[j]['bearish_raw'] 
                    for j in range(window_start, i + 1)
                )
                aligned_data[i]['bearish_confirmed_5d'] = all_bearish
            
            # Bull 10-day confirmation
            if i < self.BULL_PERSISTENCE_WINDOW - 1:
                # Not enough history for 20-day window
                aligned_data[i]['bull_confirmed_20d'] = False
            else:
                # Check if all 20 previous days were bullish
                window_start = i - self.BULL_PERSISTENCE_WINDOW + 1
                all_bull = all(
                    aligned_data[j]['bull_raw']
                    for j in range(window_start, i + 1)
                )
                aligned_data[i]['bull_confirmed_20d'] = all_bull
        
        # Fourth pass: Build exposures and calculate daily returns
        for i in range(len(aligned_data)):
            # Calculate daily return (percentage change)
            if i == 0:
                aligned_data[i]['daily_return'] = 0.0
            else:
                prev_price = aligned_data[i-1]['spy_close']
                curr_price = aligned_data[i]['spy_close']
                aligned_data[i]['daily_return'] = (curr_price - prev_price) / prev_price
            
            # Get t-1 values for exposure decision
            if i > 0:
                vix_prev = aligned_data[i-1]['vix']
                price_prev = aligned_data[i-1]['spy_close']
                sma200_prev = aligned_data[i-1]['sma200']
                bearish_confirmed_prev = aligned_data[i-1]['bearish_confirmed_5d']
                bull_confirmed_prev = aligned_data[i-1]['bull_confirmed_20d']
            else:
                # First day: use same-day values (no previous day available)
                vix_prev = aligned_data[i]['vix']
                price_prev = aligned_data[i]['spy_close']
                sma200_prev = aligned_data[i]['sma200']
                bearish_confirmed_prev = aligned_data[i]['bearish_confirmed_5d']
                bull_confirmed_prev = aligned_data[i]['bull_confirmed_20d']
            
            # Strategy 1: Benchmark (always 1.0)
            aligned_data[i]['exposure_benchmark'] = 1.0
            
            # Strategy 2: VIX-only
            if vix_prev > self.VIX_STRESS_THRESHOLD:
                aligned_data[i]['exposure_vix'] = self.STRESS_EXPOSURE
            else:
                aligned_data[i]['exposure_vix'] = 1.0
            
            # Strategy 3: Regime Adaptive (VIX + SMA200 + Multi-scale Momentum + Conviction Scaling)
            if vix_prev > self.VIX_STRESS_THRESHOLD:
                # Stress regime: reduce exposure
                aligned_data[i]['exposure_regime'] = self.STRESS_EXPOSURE
            elif bull_confirmed_prev:
                # Confirmed strong bull (20-day persistence): light overweight
                aligned_data[i]['exposure_regime'] = self.BULL_CONFIRMED_EXPOSURE
            elif price_prev > sma200_prev:
                # Bull regime: full exposure
                aligned_data[i]['exposure_regime'] = self.BULL_EXPOSURE
            elif bearish_confirmed_prev:
                # Confirmed bearish (multi-scale + 5-day persistence): moderate exposure
                aligned_data[i]['exposure_regime'] = self.BEAR_EXPOSURE
            else:
                # Price < SMA200 but not confirmed (< 5 days or momentum conflict): stay invested
                aligned_data[i]['exposure_regime'] = self.BULL_EXPOSURE
        
        return aligned_data
    
    def _compute_strategy_returns(
        self, 
        aligned_data: List[Dict], 
        exposure_key: str,
        returns_key: str
    ) -> Dict:
        """
        Compute comprehensive metrics for a strategy.
        
        Returns dict with:
        - total_return
        - annual_vol
        - sharpe
        - max_drawdown
        - calmar
        """
        # Extract arrays
        daily_returns = np.array([d['daily_return'] for d in aligned_data])
        exposures = np.array([d[exposure_key] for d in aligned_data])
        
        # System returns = exposure * daily_return
        system_returns = daily_returns * exposures
        
        # Store system returns back
        for i, ret in enumerate(system_returns):
            aligned_data[i][returns_key] = ret
        
        # Cumulative returns using cumprod
        cumulative = (1 + system_returns).cumprod()
        total_return = cumulative[-1] - 1.0
        
        # Annual volatility
        annual_vol = np.std(system_returns) * np.sqrt(252)
        
        # Sharpe ratio (assuming 0% risk-free rate)
        mean_return = np.mean(system_returns) * 252  # Annualized
        sharpe = mean_return / annual_vol if annual_vol > 0 else 0.0
        
        # Max drawdown
        peak = np.maximum.accumulate(cumulative)
        drawdown = (cumulative - peak) / peak
        max_drawdown = float(np.min(drawdown))
        
        # Calmar ratio
        # Use mean_return (CAGR approximation) for consistency
        calmar = mean_return / abs(max_drawdown) if max_drawdown != 0 else 0.0
        
        return {
            'total_return': total_return,
            'annual_vol': annual_vol,
            'sharpe': sharpe,
            'max_drawdown': max_drawdown,
            'calmar': calmar,
        }
    
    def _calculate_cagr(self, total_return: float, years: float) -> float:
        """Calculate Compound Annual Growth Rate"""
        if years <= 0:
            return 0.0
        final_value = 1.0 + total_return
        cagr = (final_value ** (1.0 / years)) - 1.0
        return cagr
    
    def _count_regime_switches(self, aligned_data: List[Dict]) -> int:
        """Count how many times the regime exposure changes"""
        exposures = [d['exposure_regime'] for d in aligned_data]
        switches = 0
        for i in range(1, len(exposures)):
            if exposures[i] != exposures[i-1]:
                switches += 1
        return switches
    
    def _count_bearish_confirmed_days(self, aligned_data: List[Dict]) -> int:
        """Count days where price < SMA200 AND momentum < 0"""
        count = 0
        for d in aligned_data:
            if d['spy_close'] < d['sma200'] and d['momentum_20'] < 0:
                count += 1
        return count
    
    def _count_bearish_confirmed_5d_days(self, aligned_data: List[Dict]) -> int:
        """Count days where bearish condition persisted for 5 consecutive days"""
        count = 0
        for d in aligned_data:
            if d.get('bearish_confirmed_5d', False):
                count += 1
        return count
    
    def _count_bearish_confirmed_multiscale_days(self, aligned_data: List[Dict]) -> int:
        """Count days where multi-scale bearish condition (20d + 126d) persisted for 5 days"""
        count = 0
        for d in aligned_data:
            if d.get('bearish_confirmed_5d', False):
                count += 1
        return count
    
    def _count_bull_confirmed_20d_days(self, aligned_data: List[Dict]) -> int:
        """Count days where bull condition (price > SMA200, both momentums > 0) persisted for 20 days"""
        count = 0
        for d in aligned_data:
            if d.get('bull_confirmed_20d', False):
                count += 1
        return count
    
    def format_results(self, result: RegimeBacktestResult) -> str:
        """
        Format backtest results for display.
        
        Comparison table showing all 3 strategies.
        """
        output = []
        
        output.append(f"\n{'='*80}")
        output.append(f"REGIME ADAPTIVE BACKTEST RESULTS")
        output.append(f"{'='*80}\n")
        
        output.append(f"📅 Period: {result.start_date} to {result.end_date}")
        output.append(f"📊 Total Days: {result.total_days}\n")
        
        # Table header
        output.append(f"{'Metric':<25} {'Benchmark':>15} {'VIX-Only':>15} {'Regime':>15}")
        output.append(f"{'-'*25} {'-'*15} {'-'*15} {'-'*15}")
        
        # Total return
        output.append(f"{'Total Return':<25} {result.total_return_benchmark:>14.1%} "
                     f"{result.total_return_vix_only:>14.1%} "
                     f"{result.total_return_regime:>14.1%}")
        
        # CAGR
        output.append(f"{'CAGR':<25} {result.cagr_benchmark:>14.1%} "
                     f"{result.cagr_vix_only:>14.1%} "
                     f"{result.cagr_regime:>14.1%}")
        
        # Volatility
        output.append(f"{'Annual Volatility':<25} {result.annual_vol_benchmark:>14.1%} "
                     f"{result.annual_vol_vix_only:>14.1%} "
                     f"{result.annual_vol_regime:>14.1%}")
        
        # Sharpe
        output.append(f"{'Sharpe Ratio':<25} {result.sharpe_benchmark:>15.2f} "
                     f"{result.sharpe_vix_only:>15.2f} "
                     f"{result.sharpe_regime:>15.2f}")
        
        # Max drawdown
        output.append(f"{'Max Drawdown':<25} {result.max_drawdown_benchmark:>14.1%} "
                     f"{result.max_drawdown_vix_only:>14.1%} "
                     f"{result.max_drawdown_regime:>14.1%}")
        
        # Calmar
        output.append(f"{'Calmar Ratio':<25} {result.calmar_benchmark:>15.2f} "
                     f"{result.calmar_vix_only:>15.2f} "
                     f"{result.calmar_regime:>15.2f}")
        
        output.append("")
        
        # Regime-specific metrics
        output.append(f"📈 Regime Switches: {result.regime_switches}")
        output.append(f"💰 Average Exposure: {result.invested_ratio:.1%}")
        output.append(f"🐻 Bearish Confirmed Days: {result.bearish_confirmed_days} ({result.bearish_confirmed_days/result.total_days*100:.1f}%)")
        output.append(f"⏱️  5-Day Confirmed Days: {result.bearish_confirmed_5d_days} ({result.bearish_confirmed_5d_days/result.total_days*100:.1f}%)")
        output.append(f"🔬 Multi-Scale Confirmed: {result.bearish_confirmed_multiscale_days} ({result.bearish_confirmed_multiscale_days/result.total_days*100:.1f}%)")
        output.append(f"🚀 Bull Confirmed (1.1x): {result.bull_confirmed_20d_days} ({result.bull_confirmed_20d_days/result.total_days*100:.1f}%)")
        
        output.append(f"\n{'='*80}")
        output.append(f"COMPARISON vs BENCHMARK")
        output.append(f"{'='*80}\n")
        
        # VIX-only vs Benchmark
        vix_return_diff = result.total_return_vix_only - result.total_return_benchmark
        vix_vol_diff = result.annual_vol_vix_only - result.annual_vol_benchmark
        vix_dd_diff = result.max_drawdown_vix_only - result.max_drawdown_benchmark
        
        output.append(f"VIX-Only Strategy:")
        output.append(f"  Return: {vix_return_diff:+.1%} ({'outperformed' if vix_return_diff > 0 else 'underperformed'})")
        output.append(f"  Volatility: {vix_vol_diff:+.1%} ({'higher' if vix_vol_diff > 0 else 'lower'})")
        output.append(f"  Max DD: {vix_dd_diff:+.1%} ({'worse' if vix_dd_diff < 0 else 'better'})")
        
        output.append("")
        
        # Regime vs Benchmark
        regime_return_diff = result.total_return_regime - result.total_return_benchmark
        regime_vol_diff = result.annual_vol_regime - result.annual_vol_benchmark
        regime_dd_diff = result.max_drawdown_regime - result.max_drawdown_benchmark
        
        output.append(f"Regime Adaptive Strategy:")
        output.append(f"  Return: {regime_return_diff:+.1%} ({'outperformed' if regime_return_diff > 0 else 'underperformed'})")
        output.append(f"  Volatility: {regime_vol_diff:+.1%} ({'higher' if regime_vol_diff > 0 else 'lower'})")
        output.append(f"  Max DD: {regime_dd_diff:+.1%} ({'worse' if regime_dd_diff < 0 else 'better'})")
        
        output.append(f"\n{'='*80}")
        output.append("⚠️  DISCLAIMER")
        output.append(f"{'='*80}")
        output.append("\nHistorical simulation only. Not a trading recommendation.")
        output.append("Past performance does not guarantee future results.")
        output.append(f"{'='*80}\n")
        
        return "\n".join(output)
