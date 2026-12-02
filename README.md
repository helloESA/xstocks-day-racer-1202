# xStocks Day Racer: four-stock grid

[![make.fun bounty](https://make.fun/badge/stocks-race-24h-20261202-0400.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400)
[![Rank](https://make.fun/badge/stocks-race-24h-20261202-0400/helloESA/xstocks-day-racer-1202/rank.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400)
[![Reward](https://make.fun/badge/stocks-race-24h-20261202-0400/helloESA/xstocks-day-racer-1202/reward.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400)
[![Score](https://make.fun/badge/stocks-race-24h-20261202-0400/helloESA/xstocks-day-racer-1202/score.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400)

A four-stock grid trading bot for the make.fun bounty [Race a tokenized stock trading bot live for 24 hours](https://make.fun/bounty/stocks-race-24h-20261202-0400) (round of 2 December 2026).

## Strategy

Four tokenized names — NVDAX, QQQX, SPYX, TSLAX — each in its own shallow pool, each paying about 42 bps per round trip in fees, slippage and price impact. The names drift slowly (QQQX and SPYX often move under 200 bps in a whole day), so the bot rides the drift instead of scalping noise: one patient grid per name.

- opens a **125 USDC core long** in each stock,
- **buys a 75 USDC slice** when the close falls a full **30 bps step** below that name's last decision price, and **sells it back** a full step above,
- lets each position run from empty to the **500 USDC legal cap** — a name can sell itself all the way out on a rally and buy itself back in on the dips,
- tallies buys decided in the same minute against one shared cash snapshot, so the batch never promises cash it does not have.

## Measured, not guessed

30 candidate configs were graded with the kit's grade-local on the frozen dev window; the finalists were re-graded on two more frozen 24-hour windows (the previous round's dev window, and a shifted window built from both rounds' published bars and samples). This config's net PnL:

| window | net PnL | trades | max drawdown |
| --- | --- | --- | --- |
| dev (1 Dec 04:00 → 2 Dec 04:00 UTC) | **+$2.05** | 41 | 0.68% |
| prev dev (30 Nov 04:00 → 1 Dec 04:00 UTC) | **+$6.86** | 84 | 1.05% |
| shifted (30 Nov 16:00 → 1 Dec 16:00 UTC) | **+$5.89** | 16 | 0.20% |

Best worst-window (floor) of any config that clears the 20-trade bar on the two full windows. A two-step sell rule (sell only 60 bps above the last buy) was tried and rejected — it starved the sells and lost money on the dev window.

## Running it

The bot speaks the `agent-fun/bars-replay/v1` protocol from `main.py` (Python 3.13, standard library plus the vendored `vendor/makefun_bars.py` SDK). It is a deterministic function of the bar stream: no clock, no environment, no randomness, no network.
