"""Phase 4: a small FreqAI LightGBM model, spot and long only, with walk-forward retraining.

Based on Freqtrade's FreqaiExampleStrategy (templates/), changed to:
- long only (spot), 1h candles, 10% stop-loss as in the plan
- features relative to price (the example's raw price, raw volume and absolute moving averages are
  dropped because a tree model cannot extrapolate them to new price levels)
- target: mean close over the next 24 hours / close - 1
- enter when the predicted move is above 1% (more than the 0.6% round-trip cost), exit when below 0
Retraining (train 90 days, then predict the next 7, repeat) is set in the config by bt_multi.py.
"""
from functools import reduce

import talib.abstract as ta
from pandas import DataFrame
from technical import qtpylib

from freqtrade.strategy import IStrategy


class FreqaiLgbmSpot(IStrategy):
    timeframe = '1h'
    minimal_roi = {'0': 100}          # no fixed profit target; the model decides exits
    stoploss = -0.10
    use_exit_signal = True
    process_only_new_candles = True
    startup_candle_count: int = 100
    can_short = False

    def feature_engineering_expand_all(self, dataframe: DataFrame, period: int, metadata: dict, **kwargs) -> DataFrame:
        dataframe['%-rsi-period'] = ta.RSI(dataframe, timeperiod=period)
        dataframe['%-mfi-period'] = ta.MFI(dataframe, timeperiod=period)
        dataframe['%-adx-period'] = ta.ADX(dataframe, timeperiod=period)
        dataframe['%-close-sma-period'] = dataframe['close'] / ta.SMA(dataframe, timeperiod=period) - 1
        dataframe['%-close-ema-period'] = dataframe['close'] / ta.EMA(dataframe, timeperiod=period) - 1
        bb = qtpylib.bollinger_bands(qtpylib.typical_price(dataframe), window=period, stds=2.2)
        dataframe['%-bb_width-period'] = (bb['upper'] - bb['lower']) / bb['mid']
        dataframe['%-close-bb_lower-period'] = dataframe['close'] / bb['lower']
        dataframe['%-roc-period'] = ta.ROC(dataframe, timeperiod=period)
        dataframe['%-relative_volume-period'] = dataframe['volume'] / dataframe['volume'].rolling(period).mean()
        return dataframe

    def feature_engineering_expand_basic(self, dataframe: DataFrame, metadata: dict, **kwargs) -> DataFrame:
        dataframe['%-pct-change'] = dataframe['close'].pct_change()
        return dataframe

    def feature_engineering_standard(self, dataframe: DataFrame, metadata: dict, **kwargs) -> DataFrame:
        dataframe['%-day_of_week'] = dataframe['date'].dt.day_of_week
        dataframe['%-hour_of_day'] = dataframe['date'].dt.hour
        return dataframe

    def set_freqai_targets(self, dataframe: DataFrame, metadata: dict, **kwargs) -> DataFrame:
        n = self.freqai_info['feature_parameters']['label_period_candles']
        dataframe['&-s_close'] = dataframe['close'].shift(-n).rolling(n).mean() / dataframe['close'] - 1
        return dataframe

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        return self.freqai.start(dataframe, metadata, self)

    def populate_entry_trend(self, df: DataFrame, metadata: dict) -> DataFrame:
        cond = [df['do_predict'] == 1, df['&-s_close'] > 0.01]
        df.loc[reduce(lambda x, y: x & y, cond), ['enter_long', 'enter_tag']] = (1, 'long')
        return df

    def populate_exit_trend(self, df: DataFrame, metadata: dict) -> DataFrame:
        cond = [df['do_predict'] == 1, df['&-s_close'] < 0]
        df.loc[reduce(lambda x, y: x & y, cond), 'exit_long'] = 1
        return df
