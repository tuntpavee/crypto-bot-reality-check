import os; B=os.environ.get('BENCH',os.getcwd())
import sys,json,time,logging,traceback,warnings
warnings.filterwarnings('ignore')
from pathlib import Path
from freqtrade.exchange import Exchange
M={'id':'BTCUSDT','symbol':'BTC/USDT','base':'BTC','quote':'USDT','settle':None,'baseId':'BTC','quoteId':'USDT','settleId':None,'type':'spot','spot':True,'margin':False,'swap':False,'future':False,'option':False,'active':True,'contract':False,'linear':None,'inverse':None,'contractSize':None,'taker':.001,'maker':.001,'precision':{'amount':1e-5,'price':.01},'limits':{'amount':{'min':1e-5,'max':9000},'price':{'min':.01,'max':1e7},'cost':{'min':5,'max':None},'leverage':{'min':None,'max':None}},'info':{}}
def lam(self,reload=False): self._api_async.set_markets([M]); 
Exchange._load_async_markets=lam
from freqtrade.configuration import Configuration
from freqtrade.optimize.backtesting import Backtesting
import pandas as pd
def cfg(name,path,fee,tr):
    c={'strategy':name,'strategy_path':path,'exchange':{'name':'binance','key':'','secret':'','pair_whitelist':['BTC/USDT'],'pair_blacklist':[],'enable_ws':False},'stake_currency':'USDT','stake_amount':'unlimited','tradable_balance_ratio':.99,'max_open_trades':1,'dry_run':True,'dry_run_wallet':1000,'pairlists':[{'method':'StaticPairList'}],'entry_pricing':{'price_side':'same','use_order_book':False},'exit_pricing':{'price_side':'same','use_order_book':False},**({'timeframe':'5m'} if name=='FixedRiskRewardLoss' else {}),'trading_mode':'spot','margin_mode':'','fee':fee,'timerange':tr,'export':'none','user_data_dir':B+'/ud','datadir':B+'/ud/data/binance'}
    p=f'/tmp/c_{name}_{fee}.json'; json.dump({k:v for k,v in c.items() if k not in('timerange','datadir','user_data_dir','strategy_path','strategy','fee','export')},open(p,'w'))
    from freqtrade.enums import RunMode
    a={'config':[p],'strategy':name,'strategy_path':path,'fee':fee,'timerange':tr,'user_data_dir':B+'/ud','datadir':B+'/ud/data/binance','export':'none','backtest_cache':'none'}
    return Configuration(a,RunMode.BACKTEST).get_config()
if __name__=='__main__':
    path,name,fee,tr=sys.argv[1],sys.argv[2],float(sys.argv[3]),sys.argv[4]
    out={'name':name,'fee':fee,'tr':tr}; t=time.time()
    try:
        import os
        b=Backtesting(cfg(name,path,fee,tr)); b.start()
        r=b.results['strategy'][name]
        for k in ['total_trades','profit_total','max_drawdown_account','market_change','winning_days','draw_days','losing_days','backtest_days','timeframe','wins','losses','sharpe','profit_factor','backtest_start','backtest_end']: out[k]=r.get(k)
        out['daily']=r.get('daily_profit')
    except BaseException as e: out['err']=repr(e)[:300]; traceback.print_exc()
    import resource; out['rss_gb']=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6,2)
    out['sec']=round(time.time()-t); open('res.jsonl','a').write(json.dumps(out,default=str)+'\n'); print({k:v for k,v in out.items() if k!='daily'})
