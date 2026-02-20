"""
Multi-Asset Allocation Backtest Simulator

Dynamic portfolio allocation across multiple asset classes.

Universe:
- SPY (S&P 500)
- QQQ (Nasdaq 100)
- TLT (Long-term Treasuries)
- GLD (Gold)

Strategy:
- Rank assets by momentum/trend/volatility scores
- Allocate 70% to top asset, 30% to second asset
- Apply macro regime leverage (0.7x to 1.3x)
- Daily rebalancing
- Long-only, leverage allowed
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
import yfinance as yf

from .asset_scoring import AssetScorer
from .macro_factors import MacroRegimeDetector


@dataclass
class MultiAssetBacktestResult:
    """Results from multi-asset allocation backtest."""
    
    # Basic metrics
    total_return: float
    cagr: float
    volatility: float
    sharpe_ratio: float
    max_drawdown: float
    calmar_ratio: float
    
    # Allocation metrics
    avg_concentration: float  # Average max weight
    avg_num_positions: float  # Average number of positions > 1%
    total_rebalances: int
    
    # Time series
    dates: list
    portfolio_values: list
    weights_df: pd.DataFrame  # Weights over time
    
    def __str__(self):
        """Format results for display."""
        return f"""
╔══════════════════════════════════════════════════════════════╗
║            MULTI-ASSET ALLOCATION BACKTEST                   ║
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
║ Allocation Metrics                                           ║
║   Avg Concentration:   {self.avg_concentration:>8.1f}%                           ║
║   Avg Num Positions:   {self.avg_num_positions:>8.1f}                             ║
║   Total Rebalances:    {self.total_rebalances:>8d}                             ║
║                                                              ║
║ Universe: SPY, QQQ, TLT, GLD                                ║
║ Strategy: Top-2 ranking with macro regime leverage          ║
╚══════════════════════════════════════════════════════════════╝
"""


class MultiAssetSimulator:
    """
    Multi-asset allocation backtest simulator.
    
    Implements dynamic allocation across asset classes
    based on momentum, trend, and volatility signals.
    """
    
    # Asset universe
    ASSETS = ['SPY', 'QQQ', 'TLT', 'GLD']
    
    # Macro ETFs for regime detection
    MACRO_ETFS = ['SHY', 'HYG', 'IEF']  # TLT already in ASSETS
    
    def __init__(self):
        """
        Initialize simulator.
        
        Uses top-2 allocation with macro regime-based leverage.
        """
        self.scorer = AssetScorer()
        self.macro_detector = MacroRegimeDetector()
    
    def run_backtest(self, years: int = 10) -> MultiAssetBacktestResult:
        """
        Run multi-asset allocation backtest.
        
        Args:
            years: Number of years to backtest
            
        Returns:
            MultiAssetBacktestResult with all metrics
        """
        print(f"\n🔄 Fetching data for {years}-year multi-asset backtest...")
        
        # Fetch data
        end_date = datetime.now()
        start_date = end_date - timedelta(days=years * 365 + 30)
        
        # Download all assets
        prices = {}
        for asset in self.ASSETS:
            print(f"  Downloading {asset}...")
            data = yf.download(asset, start=start_date, end=end_date, progress=False)
            
            if data.empty:
                print(f"❌ Failed to download {asset}")
                return None
            
            # Extract Close prices
            if isinstance(data.columns, pd.MultiIndex):
                close = data['Close'].iloc[:, 0]
            else:
                close = data['Close']
            
            prices[asset] = close
        
        # Download macro ETFs for regime detection
        macro_prices = {}
        for etf in self.MACRO_ETFS:
            print(f"  Downloading {etf} (macro)...")
            data = yf.download(etf, start=start_date, end=end_date, progress=False)
            
            if data.empty:
                print(f"❌ Failed to download {etf}")
                return None
            
            # Extract Close prices
            if isinstance(data.columns, pd.MultiIndex):
                close = data['Close'].iloc[:, 0]
            else:
                close = data['Close']
            
            macro_prices[etf] = close
        
        # Align all price series (common dates)
        prices_df = pd.DataFrame(prices).dropna()
        
        # Align macro prices
        macro_df = pd.DataFrame(macro_prices).dropna()
        
        # Align main prices with macro data (need common dates)
        common_dates = prices_df.index.intersection(macro_df.index)
        prices_df = prices_df.loc[common_dates]
        macro_df = macro_df.loc[common_dates]
        
        print(f"✓ Downloaded {len(prices_df)} trading days")
        print(f"✓ Assets: {', '.join(self.ASSETS)}")
        print(f"✓ Macro ETFs: {', '.join(self.MACRO_ETFS)}")
        
        # Compute scores for all assets
        print("🔄 Computing asset scores...")
        scores_df = self.scorer.compute_multi_asset_scores({
            asset: prices_df[asset] for asset in self.ASSETS
        })
        
        # Compute macro regime scores
        print("🔄 Computing macro regime scores...")
        regime_scores = self.macro_detector.compute_regime_score(
            tlt=prices_df['TLT'],  # TLT is in asset universe
            shy=macro_df['SHY'],
            hyg=macro_df['HYG'],
            ief=macro_df['IEF']
        )
        
        # Compute weights using top-2 ranking + macro leverage
        print("🔄 Computing portfolio weights (top-2 + leverage)...")
        weights_df = self._compute_top2_weights_with_leverage(scores_df, regime_scores)
        
        # Calculate daily returns for each asset
        returns_df = prices_df.pct_change()
        
        # Calculate portfolio returns (weighted sum)
        print("🔄 Calculating portfolio returns...")
        portfolio_returns = (weights_df.shift(1) * returns_df).sum(axis=1)
        
        # Remove first row (NaN from shift)
        portfolio_returns = portfolio_returns.dropna()
        
        # Calculate cumulative portfolio value
        portfolio_values = (1 + portfolio_returns).cumprod()
        
        # Calculate metrics
        final_value = portfolio_values.iloc[-1]
        total_return = (final_value - 1) * 100
        
        # CAGR
        n_years = len(portfolio_values) / 252.0
        cagr = (pow(final_value, 1 / n_years) - 1) * 100
        
        # Volatility (annualized)
        volatility = portfolio_returns.std() * np.sqrt(252) * 100
        
        # Sharpe ratio
        avg_return = portfolio_returns.mean()
        std_return = portfolio_returns.std()
        sharpe = (avg_return / std_return) * np.sqrt(252) if std_return > 0 else 0
        
        # Maximum drawdown
        cumulative = portfolio_values
        running_max = cumulative.cummax()
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = drawdown.min() * 100
        
        # Calmar ratio
        calmar = cagr / abs(max_drawdown) if max_drawdown != 0 else 0
        
        # Allocation metrics
        avg_concentration = weights_df.max(axis=1).mean() * 100
        avg_num_positions = (weights_df > 0.01).sum(axis=1).mean()
        total_rebalances = len(weights_df) - 1  # Daily rebalancing
        
        print("✓ Metrics calculated")
        
        result = MultiAssetBacktestResult(
            total_return=total_return,
            cagr=cagr,
            volatility=volatility,
            sharpe_ratio=sharpe,
            max_drawdown=max_drawdown,
            calmar_ratio=calmar,
            avg_concentration=avg_concentration,
            avg_num_positions=avg_num_positions,
            total_rebalances=total_rebalances,
            dates=portfolio_values.index.tolist(),
            portfolio_values=portfolio_values.tolist(),
            weights_df=weights_df
        )
        
        return result
    
    def _compute_top2_weights_with_leverage(
        self,
        scores_df: pd.DataFrame,
        regime_scores: pd.Series
    ) -> pd.DataFrame:
        """
        Compute portfolio weights using top-2 ranking with macro regime leverage.
        
        Allocation:
        - Top asset: 70%
        - Second asset: 30%
        - Others: 0%
        
        Leverage based on regime score:
        - regime > 0.5: 1.3x (strong risk on)
        - regime < -0.5: 0.7x (strong risk off)
        - else: 1.0x (neutral)
        
        Args:
            scores_df: DataFrame with asset scores (rows=dates, cols=assets)
            regime_scores: Series with macro regime scores
            
        Returns:
            DataFrame with weights (rows=dates, cols=assets)
            Note: Weights may sum to > 1.0 due to leverage
        """
        weights_list = []
        
        # Align regime scores with score dates
        regime_aligned = regime_scores.reindex(scores_df.index, fill_value=0)
        
        for date in scores_df.index:
            scores = scores_df.loc[date]
            regime = regime_aligned.loc[date]
            
            # Rank assets by score (descending)
            ranked = scores.sort_values(ascending=False)
            
            # Initialize weights at zero
            weights = pd.Series(0.0, index=scores.index)
            
            # Assign base weights: 70% top, 30% second
            if len(ranked) >= 2:
                weights[ranked.index[0]] = 0.7
                weights[ranked.index[1]] = 0.3
            elif len(ranked) == 1:
                weights[ranked.index[0]] = 1.0
            
            # Apply macro regime leverage
            if regime > 0.5:
                leverage = 1.3  # Strong risk on
            elif regime < -0.5:
                leverage = 0.7  # Strong risk off
            else:
                leverage = 1.0  # Neutral
            
            # Multiply weights by leverage
            weights = weights * leverage
            
            weights_list.append(weights)
        
        # Combine into DataFrame
        weights_df = pd.DataFrame(weights_list, index=scores_df.index)
        
        return weights_df
    
    def compare_with_spy(self, result: MultiAssetBacktestResult) -> str:
        """
        Compare multi-asset strategy with SPY buy-and-hold.
        
        Args:
            result: Backtest result
            
        Returns:
            Comparison string
        """
        # Get SPY metrics from weights_df
        first_date = result.dates[0]
        last_date = result.dates[-1]
        
        # Download SPY for benchmark
        spy_data = yf.download('SPY', start=first_date, end=last_date, progress=False)
        
        if isinstance(spy_data.columns, pd.MultiIndex):
            spy_close = spy_data['Close'].iloc[:, 0]
        else:
            spy_close = spy_data['Close']
        
        spy_returns = spy_close.pct_change().dropna()
        
        spy_value = spy_close.iloc[-1] / spy_close.iloc[0]
        spy_return = (spy_value - 1) * 100
        
        n_years = len(spy_returns) / 252.0
        spy_cagr = (pow(spy_value, 1 / n_years) - 1) * 100
        
        spy_volatility = spy_returns.std() * np.sqrt(252) * 100
        spy_sharpe = (spy_returns.mean() / spy_returns.std()) * np.sqrt(252)
        
        spy_cumulative = (1 + spy_returns).cumprod()
        spy_running_max = spy_cumulative.cummax()
        spy_drawdown = (spy_cumulative - spy_running_max) / spy_running_max
        spy_max_dd = spy_drawdown.min() * 100
        
        spy_calmar = spy_cagr / abs(spy_max_dd) if spy_max_dd != 0 else 0
        
        return f"""
╔══════════════════════════════════════════════════════════════╗
║            MULTI-ASSET vs SPY COMPARISON                     ║
╠══════════════════════════════════════════════════════════════╣
║                    Multi-Asset     SPY      Difference       ║
║ Total Return   {result.total_return:>12.1f}%   {spy_return:>9.1f}%   {result.total_return - spy_return:>+9.1f}%      ║
║ CAGR           {result.cagr:>12.1f}%   {spy_cagr:>9.1f}%   {result.cagr - spy_cagr:>+9.1f}%      ║
║ Volatility     {result.volatility:>12.1f}%   {spy_volatility:>9.1f}%   {result.volatility - spy_volatility:>+9.1f}%      ║
║ Sharpe         {result.sharpe_ratio:>12.2f}    {spy_sharpe:>9.2f}    {result.sharpe_ratio - spy_sharpe:>+9.2f}       ║
║ Max DD         {result.max_drawdown:>12.1f}%   {spy_max_dd:>9.1f}%   {result.max_drawdown - spy_max_dd:>+9.1f}%      ║
║ Calmar         {result.calmar_ratio:>12.2f}    {spy_calmar:>9.2f}    {result.calmar_ratio - spy_calmar:>+9.2f}       ║
╚══════════════════════════════════════════════════════════════╝

Benchmark: SPY buy-and-hold (100% equity)
"""


def run_multi_asset_backtest(years: int = 10) -> MultiAssetBacktestResult:
    """
    Convenience function to run multi-asset backtest.
    
    Args:
        years: Number of years to backtest
        
    Returns:
        MultiAssetBacktestResult
    """
    simulator = MultiAssetSimulator()
    result = simulator.run_backtest(years=years)
    
    if result:
        print(result)
        print(simulator.compare_with_spy(result))
    
    return result
