"""Test only: Sma200TrendLive staking the whole account, so the 1%-per-trade, 2%-daily and 15%-total
limits are forced to trigger in a backtest. Never used for the dry run."""
import sys
sys.path.insert(0, '/bench/strat')
from Sma200TrendLive import Sma200TrendLive


class Sma200TrendLiveFull(Sma200TrendLive):
    stake_share = 0.99
