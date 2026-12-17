"""Lets Freqtrade run with no network: markets come from a saved snapshot.

save:  python offline_exchange.py save   (needs network; writes user_data/markets_binance_spot.json)
use:   import offline_exchange  (before Freqtrade builds an Exchange)
run:   python offline_exchange.py <any freqtrade command and args>, e.g. lookahead-analysis -c ...
"""
import os, sys, json

B = os.environ.get('BENCH', os.getcwd())
SNAP = B + '/user_data/markets_binance_spot.json'


def save():
    import ccxt
    ex = ccxt.binance({'options': {'defaultType': 'spot'}})
    m = ex.load_markets()
    m = {k: v for k, v in m.items() if v.get('spot')}
    json.dump(m, open(SNAP, 'w'))
    print(len(m), 'spot markets,', sum(1 for v in m.values() if not v.get('active')), 'inactive ->', SNAP)


def patch():
    from freqtrade.exchange import Exchange
    markets = list(json.load(open(SNAP)).values())

    def _load_async_markets(self, reload=False):
        self._api_async.set_markets(markets)
        return self._api_async.markets
    Exchange._load_async_markets = _load_async_markets


if __name__ == '__main__':
    if sys.argv[1:] == ['save']:
        save()
    else:
        patch()
        from freqtrade.main import main
        sys.exit(main(sys.argv[1:]))
else:
    patch()
