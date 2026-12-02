"""xStocks day racer for the make.fun stocks race, round of 2 December 2026.

Four tokenized names — NVDAX, QQQX, SPYX, TSLAX — trade in shallow
Raydium pools. A full round trip costs about 42 bps (10 bps fee, 5 bps
modelled slippage, price impact), and the names drift slowly: QQQX and
SPYX often move less than 200 bps in a whole day, so the money is made
by riding the drift, not by scalping noise. This bot runs one patient
grid per name: a 125 USDC core long, then buys a 75 USDC slice when the
close falls a full 30 bps step below the name's last decision price and
sells a slice back when it rises a full step above it. Positions run
from empty to the 500 USDC legal cap, so a name can sell itself all the
way out on a rally and buy itself back in on the dips. Four grids on
four different tempers smooth the day: one name's trend is another
name's chop.

The config was measured, not guessed: 30 candidate configs were graded
with the kit's grade-local on the frozen dev window, and the finalists
were re-graded on two more frozen 24-hour windows (the previous round's
dev window, and a shifted window built from both rounds' published bars
and samples). This config's net PnL was +2.05 / +6.86 / +5.89 USDC
across the three windows — the best worst-window (floor) of any config
that clears the 20-trade bar on the two full windows — with 41 / 84
trades and at most 1.05% drawdown. A two-step sell rule (sell only 60
bps above the last buy) was tried and rejected: it starved the sells
and lost money on the dev window.

Everything is a pure function of the bars shown: no clock, no
environment, no randomness, no network. Protocol agent-fun/bars-replay/v1,
through the vendored SDK.
"""

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "vendor"))
import makefun_bars

NAMES = ["NVDAX", "QQQX", "SPYX", "TSLAX"]
QUOTE = 1_000_000  # the replay quotes in micro-USDC
BPS = 10_000

CORE = 125 * QUOTE   # opening long per name
SLICE = 75 * QUOTE   # one grid trade, in quote value
FLOOR = 0 * QUOTE    # a grid sell may take a name all the way out
CEIL = 500 * QUOTE   # a grid buy never takes a name over this value
MIN = 1 * QUOTE      # the replay refuses orders smaller than 1 USDC
STEP = 30            # grid spacing, basis points from the anchor
SLIP = 300           # per-order slippage cap, basis points off the close

# Per-name memory: whether its core is on, and the raw close at which
# its last order was decided (that name's grid anchor).
_book = {name: {"opened": False, "anchor": None} for name in NAMES}


def _sale_qty(book, name, want):
    """How many base units a sale of about `want` quote comes to.

    The replay prices a sale at the latest close and rejects one that
    lands under the minimum order value, so the amount is rounded up
    with a half-percent cushion instead of down. When what would
    remain is itself under the minimum, the whole holding goes: the
    replay always allows a sale that empties the position.
    """
    held = book.positions.get(name)
    if held is None or held.qty <= 0:
        return 0
    worth = book.value(name, held.qty)
    if worth <= 0:
        return 0
    if worth - want < MIN:
        return held.qty
    padded = want * 1005 // 1000
    qty = -(-held.qty * padded // worth)  # ceiling division
    return qty if 0 < qty <= held.qty else held.qty


def _buy(book, name, want, cash_left):
    room = book.weight_room(name)
    size = min(want, cash_left, room)
    if size < MIN:
        return None
    return {"side": "buy", "symbol": name,
            "notional_quote_units": size, "max_slippage_bps": SLIP}


def _sell(book, name, want):
    qty = _sale_qty(book, name, want)
    if qty <= 0:
        return None
    return {"side": "sell", "symbol": name,
            "qty": qty, "max_slippage_bps": SLIP}


def on_batch(state, batch):
    if state.warming_up:
        return []
    orders = []
    cash_left = state.cash
    for name in NAMES:
        close = state.close(name)
        if close is None:
            continue
        mem = _book[name]
        held = state.positions.get(name)
        worth = state.value(name, held.qty) if held is not None else 0
        if not mem["opened"]:
            # Open the core on the first bar we see for this name.
            order = _buy(state, name, CORE, cash_left)
            if order is not None:
                orders.append(order)
                cash_left -= order["notional_quote_units"]
            mem["opened"] = True
            mem["anchor"] = close
            continue
        anchor = mem["anchor"]
        if anchor is None:
            mem["anchor"] = close
            continue
        if close * BPS <= anchor * (BPS - STEP):
            # Fell a full step under the anchor: buy one slice.
            if worth + SLICE <= CEIL:
                order = _buy(state, name, SLICE, cash_left)
                if order is not None:
                    orders.append(order)
                    cash_left -= order["notional_quote_units"]
                    mem["anchor"] = close
        elif close * BPS >= anchor * (BPS + STEP):
            # Rose a full step over the anchor: sell one slice back.
            if worth - SLICE >= FLOOR:
                order = _sell(state, name, SLICE)
                if order is not None:
                    orders.append(order)
                    mem["anchor"] = close
    return orders


makefun_bars.run(on_batch)
