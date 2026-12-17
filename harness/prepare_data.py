import os; B=os.environ.get('BENCH',os.getcwd())
import pandas as pd, os
b=B+'/dl/bitstamp-btcusd-minute-data/data/'
a=pd.concat([pd.read_csv(b+'historical/btcusd_bitstamp_1min_2012-2025.csv.gz'),pd.read_csv(b+'updates/btcusd_bitstamp_1min_latest.csv')])
a.columns=[c.lower() for c in a.columns]
a=a.drop_duplicates('timestamp').sort_values('timestamp'); a['date']=pd.to_datetime(a.timestamp,unit='s',utc=True).astype('datetime64[ms, UTC]')
a=a[a.date>='2020-06-01'].set_index('date')[['open','high','low','close','volume']].astype(float)
print(len(a),a.index[0],a.index[-1], 'gaps',(a.index.to_series().diff().dropna()!=pd.Timedelta('1min')).sum(),'nan',a.isna().sum().sum())
d=B+'/ud/data/binance/'; os.makedirs(d,exist_ok=True)
for tf,r in {'1m':'1min','5m':'5min','15m':'15min','30m':'30min','1h':'1h','4h':'4h','12h':'12h','1d':'1D'}.items():
    x=a if tf=='1m' else a.resample(r).agg({'open':'first','high':'max','low':'min','close':'last','volume':'sum'}).dropna()
    x=x.iloc[:-1].reset_index(); x['date']=x.date.astype('datetime64[ms, UTC]')
    x.to_feather(d+f'BTC_USDT-{tf}.feather'); print(tf,len(x),x.date.iloc[-1],x.close.iloc[-1])
