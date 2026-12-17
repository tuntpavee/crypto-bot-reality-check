"""Unit tests for the risk limits in strat/Sma200TrendLive.py, with a fake exchange, wallet and trade list.

Run: ./dock.sh bash -c ". .venv/bin/activate && python tests/test_sma200_live.py"
Covers what a daily-candle backtest cannot: the 2% daily limit and the 10-minute stale-price rule, which
need the bot's once-a-minute loop. Also re-checks stake sizing, the 1%-per-trade exit and the 15% shutdown,
including that the shutdown survives a restart.
"""
import os, sys, tempfile, types
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'strat'))
import Sma200TrendLive as m  # noqa: E402

T0 = datetime(2027, 1, 5, 0, 30, tzinfo=timezone.utc)


class FakeTrade:
    all = []

    def __init__(self, pair, open_rate, amount, is_open=True, close_profit_abs=None):
        self.pair, self.open_rate, self.amount = pair, open_rate, amount
        self.is_open, self.close_profit_abs = is_open, close_profit_abs

    def calc_profit(self, rate):
        return self.amount * (rate - self.open_rate)

    @classmethod
    def get_trades_proxy(cls, is_open=None, **kw):
        return [t for t in cls.all if is_open is None or t.is_open == is_open]


class FakeDP:
    def __init__(self):
        self.runmode = types.SimpleNamespace(value='dry_run')
        self.price, self.ts = 100.0, T0

    def ticker(self, pair):
        return {'last': self.price, 'timestamp': int(self.ts.timestamp() * 1000)}

    def current_whitelist(self):
        return ['BTC/USDT']


def bot(tmp, start=150.0):
    m.Trade = FakeTrade
    s = object.__new__(m.Sma200TrendLive)
    s.config = {'user_data_dir': tmp}
    s.dp = FakeDP()
    s.wallets = types.SimpleNamespace(get_starting_balance=lambda: start)
    s.bot_start()
    return s


def entry(s, t):
    return s.confirm_trade_entry('BTC/USDT', 'market', 1, 100, 'GTC', t, None, 'long')


def main():
    ok = 0
    with tempfile.TemporaryDirectory() as tmp:
        FakeTrade.all = []
        s = bot(tmp)
        # 10% of the account per trade, and skip if below the exchange minimum
        assert abs(s.custom_stake_amount('BTC/USDT', T0, 100, 999, 5, 999, 1, None, 'long') - 15.0) < 1e-9
        assert s.custom_stake_amount('BTC/USDT', T0, 100, 999, 20, 999, 1, None, 'long') == 0
        ok += 1
        # stale price: no fresh ticker yet -> refuse; fresh -> allow; 11 minutes without a fresh one -> refuse
        assert entry(s, T0) is False
        s.bot_loop_start(T0); assert entry(s, T0) is True
        later = T0 + timedelta(minutes=11)
        s.bot_loop_start(later)  # ticker timestamp still T0, so not fresh
        assert entry(s, later) is False
        s.dp.ts = later; s.bot_loop_start(later); assert entry(s, later) is True
        ok += 1
        # 1% loss per trade: a 15 USDT position losing 1.6 USDT (> 1% of ~150) is closed
        tr = FakeTrade('BTC/USDT', 100.0, 0.15); FakeTrade.all = [tr]
        assert s.custom_exit('BTC/USDT', tr, later, 90.5, -0.095) is None      # -1.43 USDT (<1%): not yet
        assert s.custom_exit('BTC/USDT', tr, later, 89.0, -0.11) == 'max_loss_1pct'
        ok += 1
        # 2% daily loss: the day opens at 150; the open trade falls 20% -> equity 147 -> entries blocked today
        s2 = bot(tmp); FakeTrade.all = [FakeTrade('BTC/USDT', 100.0, 0.15)]
        s2.dp.price = 100.0; s2.bot_loop_start(T0)
        s2.dp.price = 80.0; s2.dp.ts = T0 + timedelta(hours=3); s2.bot_loop_start(T0 + timedelta(hours=3))
        assert entry(s2, T0 + timedelta(hours=3)) is False
        nd = T0 + timedelta(days=1); s2.dp.ts = nd; s2.bot_loop_start(nd)
        assert entry(s2, nd) is True  # a new UTC day lifts the block
        ok += 1
        # 15% total loss: closed losses of 23 USDT on 150 -> equity 127 (<= 127.5) -> shutdown
        assert not os.path.exists(os.path.join(tmp, 'RISK_SHUTDOWN'))
        s3 = bot(tmp); op = FakeTrade('BTC/USDT', 100.0, 0.15)
        FakeTrade.all = [FakeTrade('BTC/USDT', 100, 1, is_open=False, close_profit_abs=-23.0), op]
        s3.dp.ts = T0; s3.bot_loop_start(T0)
        assert s3._shutdown and os.path.exists(os.path.join(tmp, 'RISK_SHUTDOWN'))
        assert entry(s3, T0) is False
        assert s3.custom_exit('BTC/USDT', op, T0, 100.0, 0.0) == 'risk_shutdown'
        s4 = bot(tmp); FakeTrade.all = []
        s4.bot_loop_start(T0)
        assert entry(s4, T0) is False  # a restart stays shut down until a person deletes the file
        ok += 1
        # 14.9% loss does not trip it
        os.remove(os.path.join(tmp, 'RISK_SHUTDOWN'))
        s5 = bot(tmp); FakeTrade.all = [FakeTrade('BTC/USDT', 100, 1, is_open=False, close_profit_abs=-22.0)]
        s5.bot_loop_start(T0); assert not s5._shutdown
        ok += 1
    print(f'ALL {ok} RISK TESTS PASSED')


if __name__ == '__main__':
    main()
