import os; B=os.environ.get('BENCH',os.getcwd())
import pandas as pd,numpy as np,glob
def sim(o,c,n,fee,a,b,stop=None):
    s=(c>c.rolling(n).mean()).astype(int).shift(1).fillna(0)[a:b]; r=(o.shift(-1)/o-1).fillna(0)[a:b]
    tr=s.diff().abs().fillna(s.iloc[0]); net=(1+s*r)*(1-fee*tr); e=net.cumprod()
    t=[];ent=None;mae=[]
    for i in range(len(s)):
        if s.iloc[i]==1 and ent is None: ent=o[a:b].iloc[i]; lo=ent
        if ent is not None: 
            lo=min(lo,o[a:b].iloc[i])
            if s.iloc[i]==0 or i==len(s)-1: t.append(o[a:b].iloc[i]/ent*(1-2*fee)-1); mae.append(lo/ent-1); ent=None
    return dict(ret=round(e.iloc[-1]-1,3),dd=round((e/e.cummax()-1).min(),3),trades=len(t),worst=round(min(t),3) if t else None,mae=round(min(mae),3) if mae else None,wins=sum(x>0 for x in t),hold=round(c[a:b].iloc[-1]/o[a:b].iloc[0]-1,3),holddd=round((c[a:b]/c[a:b].cummax()-1).min(),3))
b=B+'/dl/bitstamp-btcusd-minute-data/data/historical/btcusd_bitstamp_1min_2012-2025.csv.gz'
m=pd.read_csv(b); m.columns=[x.lower() for x in m.columns]; m.index=pd.to_datetime(m.timestamp,unit='s',utc=True)
old=m.resample('1D').agg({'open':'first','close':'last'}).dropna(); new=pd.read_feather(B+'/ud/data/binance/BTC_USDT-1d.feather').set_index('date')[['open','close']]
d=pd.concat([old[old.index<new.index[0]],new])
for a,e in [('2013-01-01','2017-12-31'),('2018-01-01','2021-12-31'),('2022-01-01','2026-12-15')]: print('BTC',a,e,sim(d.open,d.close,200,.0025,a,e))
