from freqtrade.strategy import IStrategy
class Sma200Trend(IStrategy):
    """Long BTC while the daily close is above its 200-day average; cash otherwise. Not tuned."""
    INTERFACE_VERSION=3; timeframe='1d'; startup_candle_count=200; can_short=False
    minimal_roi={"0":100}; stoploss=-0.99; process_only_new_candles=True
    def populate_indicators(self,df,metadata): df['sma']=df['close'].rolling(200).mean(); return df
    def populate_entry_trend(self,df,metadata): df.loc[df.close>df.sma,'enter_long']=1; return df
    def populate_exit_trend(self,df,metadata): df.loc[df.close<df.sma,'exit_long']=1; return df
