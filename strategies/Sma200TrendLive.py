"""Phase 6 dry run: Sma200Trend on BTC with the plan's risk limits enforced in code.

Signal (unchanged from the backtested Sma200Trend): long BTC while the daily close is above its 200-day
average, cash otherwise.

Risk limits (CLAUDE.md):
  - 10% of the account per trade ............ custom_stake_amount
  - 10% stop-loss ........................... stoploss = -0.10
  - 1% loss per trade ....................... 10% stake x 10% stop, plus custom_exit closes a trade whose
                                              loss reaches 1% of account equity (covers gaps past the stop)
  - 2 open trades ........................... max_open_trades = 2 in the config
  - 2% daily loss ........................... no new entries for the rest of the UTC day once equity is 2%
                                              below the day's opening equity
  - 15% total loss, then shut down .......... equity 15% below the starting balance: every trade is closed,
                                              no new entries, and a RISK_SHUTDOWN file keeps it shut down
                                              across restarts until a person deletes the file
  - no leverage ............................. spot trading mode, can_short = False
  - stop buying after 10 minutes without price data: every loop fetches the ticker; entries are refused
                                              when the last fresh price is older than 10 minutes
The day's opening equity lives in memory: after a restart the day starts again from the restart time.
Simulated money only: this file places no real orders; that depends on dry_run in the config.
"""
import logging
import os
from datetime import datetime, timedelta, timezone

from freqtrade.persistence import Trade

from Sma200Trend import Sma200Trend

log = logging.getLogger(__name__)

STAKE_SHARE = 0.10
MAX_TRADE_LOSS = 0.01
MAX_DAILY_LOSS = 0.02
MAX_TOTAL_LOSS = 0.15
STALE_AFTER = timedelta(minutes=10)


class Sma200TrendLive(Sma200Trend):
    stoploss = -0.10
    can_short = False
    stake_share = STAKE_SHARE  # a test subclass may raise this to force the loss limits to trigger

    def bot_start(self, **kwargs):
        self._day = None            # (UTC date, equity at the start of that day)
        self._last_fresh = None     # time of the last ticker younger than 2 minutes
        self._daily_block = None    # UTC date on which entries are blocked by the daily limit
        self._flag = os.path.join(str(self.config['user_data_dir']), 'RISK_SHUTDOWN')
        self._shutdown = os.path.exists(self._flag)
        if self._shutdown:
            log.warning('RISK: RISK_SHUTDOWN file present, entries stay blocked: %s', self._flag)

    # ---- helpers -------------------------------------------------------------------------------------
    def _live(self):
        return self.dp.runmode.value in ('live', 'dry_run')

    def _price(self, pair, current_time):
        if self._live():
            t = self.dp.ticker(pair)
            if t and t.get('last'):
                return float(t['last'])
        df, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        return float(df['close'].iloc[-1]) if len(df) else None

    def _equity(self, current_time):
        start = self.wallets.get_starting_balance()
        closed = sum((t.close_profit_abs or 0.0) for t in Trade.get_trades_proxy(is_open=False))
        unreal = 0.0
        for t in Trade.get_trades_proxy(is_open=True):
            p = self._price(t.pair, current_time)
            if p:
                unreal += t.calc_profit(rate=p)
        return start, start + closed + unreal

    def _trip(self, reason):
        if not self._shutdown:
            self._shutdown = True
            with open(self._flag, 'w') as f:
                f.write(f'{datetime.now(timezone.utc).isoformat()} {reason}\n')
            log.error('RISK SHUTDOWN: %s. Closing every trade; no new entries until %s is deleted.', reason, self._flag)

    # ---- loop ----------------------------------------------------------------------------------------
    def bot_loop_start(self, current_time, **kwargs):
        if self._live():
            for pair in self.dp.current_whitelist():
                try:
                    t = self.dp.ticker(pair)
                    ts = t.get('timestamp') if t else None
                    if ts and current_time - datetime.fromtimestamp(ts / 1000, timezone.utc) < timedelta(minutes=2):
                        self._last_fresh = current_time
                except Exception as e:  # noqa: BLE001  (network trouble = no fresh price)
                    log.warning('RISK: ticker fetch failed for %s: %s', pair, e)
        start, eq = self._equity(current_time)
        day = current_time.date()
        if self._day is None or self._day[0] != day:
            self._day = (day, eq)
            log.info('RISK: day %s opens with equity %.2f (start %.2f)', day, eq, start)
        if eq <= start * (1 - MAX_TOTAL_LOSS):
            self._trip(f'equity {eq:.2f} is {100 * (1 - eq / start):.1f}% below the start {start:.2f}')
        if eq <= self._day[1] * (1 - MAX_DAILY_LOSS) and self._daily_block != day:
            self._daily_block = day
            log.warning('RISK: daily loss limit hit (%.2f -> %.2f); no entries until the next UTC day', self._day[1], eq)

    # ---- sizing and gates ----------------------------------------------------------------------------
    def custom_stake_amount(self, pair, current_time, current_rate, proposed_stake, min_stake, max_stake,
                            leverage, entry_tag, side, **kwargs):
        _, eq = self._equity(current_time)
        stake = min(eq * self.stake_share, max_stake)
        if min_stake and stake < min_stake:
            log.warning('RISK: 10%% stake %.2f is below the exchange minimum %.2f; skipping', stake, min_stake)
            return 0
        return stake

    def confirm_trade_entry(self, pair, order_type, amount, rate, time_in_force, current_time, entry_tag,
                            side, **kwargs):
        if self._shutdown:
            log.warning('RISK: entry %s refused: shut down', pair); return False
        if self._daily_block == current_time.date():
            log.warning('RISK: entry %s refused: daily loss limit', pair); return False
        if self._live() and (self._last_fresh is None or current_time - self._last_fresh > STALE_AFTER):
            log.warning('RISK: entry %s refused: no fresh price since %s', pair, self._last_fresh); return False
        return True

    def custom_exit(self, pair, trade, current_time, current_rate, current_profit, **kwargs):
        if self._shutdown:
            return 'risk_shutdown'
        _, eq = self._equity(current_time)
        if trade.calc_profit(rate=current_rate) <= -MAX_TRADE_LOSS * eq:
            log.warning('RISK: %s loss reached 1%% of equity; closing', pair)
            return 'max_loss_1pct'
        return None
