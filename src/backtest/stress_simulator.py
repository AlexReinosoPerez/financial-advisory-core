"""
Historical Stress Simulation for Jarvis Financial Advisor.

Isolated backtest module - does NOT integrate with live pipeline.
Compares pure benchmark exposure vs stress-aware exposure reduction.

Simple rule:
- VIX > 35 → reduce exposure to 0.5
- VIX <= 35 → maintain full exposure (1.0)

No optimization. No ML. Pure historical analysis.
"""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

import yfinance as yf

logger = logging.getLogger(__name__)


@dataclass
class BacktestResult:
    """
    Results from historical stress simulation.
    
    Attributes:
        total_return_benchmark: Total return for pure benchmark (1.0 exposure always)
        total_return_system: Total return for system (variable exposure based on VIX)
        annual_vol_benchmark: Annualized volatility for benchmark
        annual_vol_system: Annualized volatility for system
        max_drawdown_benchmark: Maximum drawdown for benchmark
        max_drawdown_system: Maximum drawdown for system
        stress_days: Number of days with VIX > 35
        reduction_days: Number of days system reduced exposure
        start_date: Backtest start date
        end_date: Backtest end date
        total_days: Total trading days in backtest
    """
    total_return_benchmark: float
    total_return_system: float
    annual_vol_benchmark: float
    annual_vol_system: float
    max_drawdown_benchmark: float
    max_drawdown_system: float
    stress_days: int
    reduction_days: int
    start_date: str
    end_date: str
    total_days: int


class StressSimulator:
    """
    Historical stress simulation engine.
    
    Backtests simple VIX-based exposure reduction strategy:
    - Fetch historical S&P 500 and VIX data
    - Apply rule: VIX > 35 → 0.5 exposure, else 1.0
    - Compare results vs pure benchmark (1.0 always)
    - Calculate performance metrics
    
    This is isolated from production logic - no agents, no decision engine.
    """
    
    VIX_STRESS_THRESHOLD = 35.0
    STRESS_EXPOSURE = 0.5
    NORMAL_EXPOSURE = 1.0
    TRADING_DAYS_PER_YEAR = 252
    
    def __init__(self):
        """Initialize StressSimulator."""
        pass
    
    def run_backtest(self, years: int = 10) -> Optional[BacktestResult]:
        """
        Run historical stress simulation.
        
        Args:
            years: Number of years to backtest (default: 10)
        
        Returns:
            BacktestResult with performance metrics, or None if data unavailable
        
        Note:
            Fetches real historical data from Yahoo Finance.
            May take several seconds to complete.
        """
        logger.info(f"Starting historical backtest ({years} years)")
        
        # Calculate date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=years * 365)
        
        # Fetch historical data
        try:
            sp500_data = self._fetch_historical_data("^GSPC", start_date, end_date)
            vix_data = self._fetch_historical_data("^VIX", start_date, end_date)
        except Exception as e:
            logger.error(f"Failed to fetch historical data: {e}")
            return None
        
        if sp500_data is None or vix_data is None:
            logger.error("Historical data unavailable")
            return None
        
        # Align dates and calculate returns
        aligned_data = self._align_data(sp500_data, vix_data)
        
        if aligned_data is None or len(aligned_data) < 100:
            logger.error("Insufficient aligned data for backtest")
            return None
        
        # Calculate daily returns
        returns = self._calculate_returns(aligned_data)
        
        # Apply strategies
        benchmark_returns = self._apply_benchmark_strategy(returns)
        system_returns = self._apply_system_strategy(returns, aligned_data)
        
        # Calculate metrics
        result = self._calculate_metrics(
            benchmark_returns,
            system_returns,
            aligned_data,
            start_date,
            end_date
        )
        
        logger.info(f"Backtest complete: {result.total_days} days")
        
        return result
    
    def _fetch_historical_data(
        self,
        ticker: str,
        start_date: datetime,
        end_date: datetime
    ) -> Optional[dict]:
        """
        Fetch historical price data from yfinance.
        
        Args:
            ticker: Ticker symbol (e.g., ^GSPC, ^VIX)
            start_date: Start date
            end_date: End date
        
        Returns:
            Dictionary with date -> close price mapping, or None on failure
        """
        try:
            data = yf.download(
                ticker,
                start=start_date.strftime("%Y-%m-%d"),
                end=end_date.strftime("%Y-%m-%d"),
                progress=False
            )
            
            if data.empty:
                logger.warning(f"No data returned for {ticker}")
                return None
            
            # Handle multi-level columns
            if isinstance(data.columns, type(data.columns)) and hasattr(data.columns, 'levels'):
                # MultiIndex columns
                close_prices = data['Close'].iloc[:, 0] if len(data['Close'].shape) > 1 else data['Close']
            else:
                close_prices = data['Close']
            
            # Convert to simple dict
            result = {}
            for date, price in close_prices.items():
                date_str = date.strftime("%Y-%m-%d")
                result[date_str] = float(price)
            
            return result
            
        except Exception as e:
            logger.error(f"Error fetching {ticker}: {e}")
            return None
    
    def _align_data(
        self,
        sp500_data: dict,
        vix_data: dict
    ) -> Optional[list]:
        """
        Align S&P 500 and VIX data by common dates.
        
        Args:
            sp500_data: S&P 500 price data
            vix_data: VIX price data
        
        Returns:
            List of (date, sp500_price, vix_level) tuples, sorted by date
        """
        common_dates = set(sp500_data.keys()) & set(vix_data.keys())
        
        if not common_dates:
            return None
        
        aligned = []
        for date in sorted(common_dates):
            aligned.append({
                'date': date,
                'sp500': sp500_data[date],
                'vix': vix_data[date]
            })
        
        return aligned
    
    def _calculate_returns(self, aligned_data: list) -> list:
        """
        Calculate daily returns for S&P 500.
        
        Args:
            aligned_data: List of aligned price data
        
        Returns:
            List of daily returns (first return is 0.0)
        """
        returns = [0.0]  # First day has no return
        
        for i in range(1, len(aligned_data)):
            prev_price = aligned_data[i-1]['sp500']
            curr_price = aligned_data[i]['sp500']
            daily_return = (curr_price - prev_price) / prev_price
            returns.append(daily_return)
        
        return returns
    
    def _apply_benchmark_strategy(self, returns: list) -> list:
        """
        Apply pure benchmark strategy (1.0 exposure always).
        
        Args:
            returns: Daily returns
        
        Returns:
            Cumulative returns for benchmark
        """
        cumulative = 1.0
        cumulative_returns = []
        
        for daily_return in returns:
            cumulative *= (1.0 + daily_return * self.NORMAL_EXPOSURE)
            cumulative_returns.append(cumulative)
        
        return cumulative_returns
    
    def _apply_system_strategy(
        self,
        returns: list,
        aligned_data: list
    ) -> list:
        """
        Apply system strategy (0.5 exposure when VIX > 35, else 1.0).
        
        Args:
            returns: Daily returns
            aligned_data: Aligned price data with VIX levels
        
        Returns:
            Cumulative returns for system
        
        Note:
            CRITICAL: exposure(t) is determined by VIX(t-1), NOT VIX(t).
            This prevents lookahead bias. We cannot know today's VIX when
            deciding today's exposure.
        """
        cumulative = 1.0
        cumulative_returns = []
        
        for i, daily_return in enumerate(returns):
            # Use PREVIOUS day's VIX to determine today's exposure
            # This prevents lookahead bias
            if i > 0:
                vix_level = aligned_data[i-1]['vix']
            else:
                # First day: no previous day, use current day
                vix_level = aligned_data[i]['vix']
            
            # Apply exposure rule based on previous day's VIX
            if vix_level > self.VIX_STRESS_THRESHOLD:
                exposure = self.STRESS_EXPOSURE
            else:
                exposure = self.NORMAL_EXPOSURE
            
            cumulative *= (1.0 + daily_return * exposure)
            cumulative_returns.append(cumulative)
        
        return cumulative_returns
    
    def _calculate_metrics(
        self,
        benchmark_returns: list,
        system_returns: list,
        aligned_data: list,
        start_date: datetime,
        end_date: datetime
    ) -> BacktestResult:
        """
        Calculate performance metrics for both strategies.
        
        Args:
            benchmark_returns: Cumulative returns for benchmark
            system_returns: Cumulative returns for system
            aligned_data: Aligned price data
            start_date: Backtest start date
            end_date: Backtest end date
        
        Returns:
            BacktestResult with all metrics
        """
        # Total returns
        total_return_benchmark = benchmark_returns[-1] - 1.0
        total_return_system = system_returns[-1] - 1.0
        
        # Daily returns for volatility calculation
        benchmark_daily_returns = []
        system_daily_returns = []
        
        for i in range(1, len(benchmark_returns)):
            benchmark_daily_returns.append(
                (benchmark_returns[i] - benchmark_returns[i-1]) / benchmark_returns[i-1]
            )
            system_daily_returns.append(
                (system_returns[i] - system_returns[i-1]) / system_returns[i-1]
            )
        
        # Annualized volatility
        import math
        annual_vol_benchmark = self._calculate_volatility(benchmark_daily_returns)
        annual_vol_system = self._calculate_volatility(system_daily_returns)
        
        # Maximum drawdown
        max_drawdown_benchmark = self._calculate_max_drawdown(benchmark_returns)
        max_drawdown_system = self._calculate_max_drawdown(system_returns)
        
        # Count stress days
        stress_days = sum(1 for data in aligned_data if data['vix'] > self.VIX_STRESS_THRESHOLD)
        reduction_days = stress_days  # Same for this simple rule
        
        return BacktestResult(
            total_return_benchmark=total_return_benchmark,
            total_return_system=total_return_system,
            annual_vol_benchmark=annual_vol_benchmark,
            annual_vol_system=annual_vol_system,
            max_drawdown_benchmark=max_drawdown_benchmark,
            max_drawdown_system=max_drawdown_system,
            stress_days=stress_days,
            reduction_days=reduction_days,
            start_date=start_date.strftime("%Y-%m-%d"),
            end_date=end_date.strftime("%Y-%m-%d"),
            total_days=len(aligned_data)
        )
    
    def _calculate_volatility(self, returns: list) -> float:
        """
        Calculate annualized volatility.
        
        Args:
            returns: Daily returns
        
        Returns:
            Annualized volatility
        """
        if not returns:
            return 0.0
        
        # Calculate standard deviation
        mean = sum(returns) / len(returns)
        variance = sum((r - mean) ** 2 for r in returns) / len(returns)
        std_dev = variance ** 0.5
        
        # Annualize
        import math
        annual_vol = std_dev * math.sqrt(self.TRADING_DAYS_PER_YEAR)
        
        return annual_vol
    
    def _calculate_max_drawdown(self, cumulative_returns: list) -> float:
        """
        Calculate maximum drawdown.
        
        Args:
            cumulative_returns: Cumulative return series
        
        Returns:
            Maximum drawdown (positive number representing loss)
        """
        if not cumulative_returns:
            return 0.0
        
        peak = cumulative_returns[0]
        max_dd = 0.0
        
        for value in cumulative_returns:
            if value > peak:
                peak = value
            
            drawdown = (peak - value) / peak
            if drawdown > max_dd:
                max_dd = drawdown
        
        return max_dd
