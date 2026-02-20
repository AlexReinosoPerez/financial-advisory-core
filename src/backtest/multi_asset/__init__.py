"""
Multi-Asset Allocation Engine

Dynamic portfolio allocation across multiple asset classes
based on momentum, trend, and volatility signals.
"""

from .multi_asset_simulator import MultiAssetSimulator, MultiAssetBacktestResult

__all__ = ['MultiAssetSimulator', 'MultiAssetBacktestResult']
