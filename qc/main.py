# region imports
from AlgorithmImports import *
# endregion

from fees import FeeInit
# QQQ Vacation (MA200 x k) -- QuantConnect LEAN port
# Rule: if previous close >= SMA200 * k -> 100% QQQ, else cash.
# Signal is computed on the daily close; the market order fills at the next open.

PARAMS = {"k": 0.83, "ma": 200, "start": "2000-01-01", "end": "2026-12-09", "cash": 100000}


class QQQVacation(QCAlgorithm):
    def initialize(self):
        p = PARAMS
        self.k = float(self.get_parameter("k", p["k"]))
        ma = int(self.get_parameter("ma", p["ma"]))
        s = datetime.strptime(self.get_parameter("start", p["start"]), "%Y-%m-%d")
        e = datetime.strptime(self.get_parameter("end", p["end"]), "%Y-%m-%d")
        self.set_start_date(s.year, s.month, s.day)
        self.set_end_date(e.year, e.month, e.day)
        self.set_cash(p["cash"])
        self.set_brokerage_model(BrokerageName.INTERACTIVE_BROKERS_BROKERAGE, AccountType.MARGIN)  # margin acct: no T+1 settlement lock; weights stay <= 99%
        self.set_security_initializer(FeeInit(self))
        self.qqq = self.add_equity("QQQ", Resolution.DAILY).symbol
        self.ma = self.sma(self.qqq, ma, Resolution.DAILY)
        self.set_benchmark(self.qqq)
        self.set_warm_up(ma + 5, Resolution.DAILY)
        self.days = 0
        self.days_out = 0

    def on_data(self, data):
        if self.is_warming_up or not self.ma.is_ready or not data.bars.contains_key(self.qqq):
            return
        px = data.bars[self.qqq].close
        want = px >= self.ma.current.value * self.k
        self.days += 1
        if not want:
            self.days_out += 1
        inv = self.portfolio[self.qqq].invested
        if want and not inv:
            self.set_holdings(self.qqq, 0.99)
        elif not want and inv:
            self.liquidate(self.qqq)

    def on_end_of_algorithm(self):
        self.set_runtime_statistic("CashDays%", f"{100*self.days_out/max(self.days,1):.1f}")
