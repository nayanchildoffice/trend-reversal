# Trend Intelligence V17 - User Guide (simple English)

## 1. What the app does
Trend Intelligence runs on your own Windows computer and does four things every day:
1. **Collects official data** - downloads mutual fund NAVs from AMFI and checks them against other free sources.
2. **Ranks funds** - compares every fund only with funds in the same SEBI category.
3. **Spots changes early** - shows which funds are improving and which are getting weaker.
4. **Helps you plan** - SIP, STP and SWP tests on real past NAVs, portfolio reviews and fund comparisons.

It is a research tool. You still decide what suits each client.

## 2. Install and start
1. Extract the ZIP to a normal folder, such as Documents. Do not run it from inside the ZIP.
2. Double-click **1_INSTALL.bat** once. It installs everything, puts a **Trend Intelligence** icon on your Desktop
   and schedules an automatic refresh every day at 08:30.
3. Every day, double-click the Desktop icon (or **2_START.bat**). The dashboard opens in your browser.
   Keep the black window open while you work.

The first load takes 2-5 minutes. After that it is instant for the rest of the day.

| Problem | What to do |
|---|---|
| Python could not be installed | Install Python 3.12 from python.org, tick "Add python.exe to PATH", run 1_INSTALL.bat again |
| Packages fail to install | Check internet or office proxy, then run tools\INSTALL_REPAIR.bat |
| No data appears | Run tools\TEST_CONNECTION.bat - it shows which source is blocked |
| The app behaves strangely | Run tools\INSTALL_REPAIR.bat (your data is kept) |

## 3. Two ideas to understand first
**Verification status** - every return has a label:

| Status | Meaning | Use with clients? |
|---|---|---|
| Verified | AMFI's official NAV and an independent copy agree on both dates | Yes |
| Mirrors agree / Official only / Single source | Checked by fewer sources | Only for your own research |
| Conflict | Sources disagree | No - removed from rankings automatically |

Missing data is shown as blank, never as zero.

**Percentile** - "1Y percentile 80" means the fund did better than 80% of funds in its category over one year.
Above 75 is the top quarter; below 25 is the bottom quarter.

## 4. The sidebar (on every page)
1. **Asset group** - Equity, Debt, Hybrid, Index Funds, ETFs and others.
2. **Categories** - leave empty to include all categories in the group.
3. **Plan** - Regular, Direct, or Any (use Any for ETFs).
4. **Option** - Growth or IDCW.
5. Press **Load / refresh research**.

Keep **Verification level** on **Verified only**.

## 5. Research pages
**Dashboard** - today's signal counts, new opportunities since the last update, top-rated funds, category rotation chart,
latest alerts, and a searchable list of every scheme (AMFI code, ISIN, latest NAV).

**Dashboard trend signals** - click **View list** under any signal card (Strong Momentum, Early Reversal, ...) to see
the schemes with that signal, why they qualified, their returns and rating. Filter by category, sort, or download CSV.

**MF Trend Screener** - the main tool.
- Choose **strong periods** (fund should be near the top) and **weak periods** (fund should be near the bottom) from
  1D, 1W, 1M, 3M, 6M, 9M, 1Y, 2Y, 3Y, 4Y, 5Y and 10Y.
- Set **Top %** and **Bottom %**. **Match all** = every condition must hold; **Match any** = one is enough.
- Screen type: **Strong + Weak** (turnarounds), **Strong only** (current leaders), **Weak only** (laggards).
- One-click strategies: Early Reversal, Emerging Recovery, Strong Turnaround, Consistent Performer, Losing Momentum,
  Hidden Opportunities, Persistent Laggards. Save your own settings as a strategy.
- Sort, search, add to watchlist, and export to Excel, CSV or PDF.
- **Fund missing from results?** Open **🔍 Why is a fund not in the results?** under the screener and paste fund names
  (one per line, e.g. from a newsletter). For each fund it shows the exact reason: not in the loaded universe (wrong
  plan/option/category), too young, data not verified, category hidden by strict coverage, or the percentile it
  actually has versus the threshold you set.
- Note: the screener ranks each fund **inside its own SEBI category** by percentile. Lists from websites or newsletters
  often sort absolute returns across categories, use a different NAV date, or use Direct instead of Regular, so they
  will not match one-to-one.
- Tip: too many results - lower Top %; too few - raise it or use Match any.

**Trends & Rotation**

| Signal | Plain meaning |
|---|---|
| Strong Momentum | Top 25% of its category over 1M, 3M and 6M |
| Early Reversal | Weak over 1 year but suddenly strong in the last month |
| Emerging Recovery | Strong for 3-6 months after a poor 2-3 years |
| Consistent Performance | Above average in every long period (1Y-5Y) |
| Losing Momentum | Long-term winner that has weakened in the last 1-3 months |
| Persistent Laggard | Bottom 25% over 1Y, 3Y and 5Y |

Category Rotation shows which whole categories are gaining favour ("Rotating In") or fading ("Rotating Out").

**Fund Research** - one fund in depth: returns vs category median, Our Rating, Sharpe, alpha, beta, drawdown, rolling returns,
expense ratio, fund manager, charts vs benchmark, and a **calculation audit** (the exact NAVs and dates behind every return).
You can also upload two monthly AMC portfolio files to see which stocks were added or sold.

**Compare Schemes** - 2-5 funds side by side with a growth chart from the same start date.

**Stocks & ETFs** - enter NSE symbols with .NS (for example TCS.NS), BSE with .BO, or ETFs like NIFTYBEES.NS.
Shows PE, PEG, ROE, ROCE, EPS growth, RSI, MACD, EMA, Supertrend and volume, with filters and charts.

| Term | Plain meaning | What is good |
|---|---|---|
| CAGR | Average yearly growth | Higher |
| Sharpe ratio | Return per unit of risk | Above 1 |
| Alpha | Return above what the benchmark explains | Positive |
| Beta | How much the fund moves with the market | Below 1 = calmer |
| Max drawdown | Biggest fall from a peak | Smaller |
| Rolling return | Returns from many start dates (consistency) | Stable |
| XIRR | True yearly return when money goes in on different dates | Higher |
| TER | Yearly fund cost | Lower |

## 6. Planning & Tools
**Portfolio Review** - download the template, fill AMFI code or ISIN with units or value, upload it. You get flags
(bottom-quartile funds, same-category overlap, high cost, concentration) and better-rated alternatives.

**SIP / STP Research** - tests on real past NAVs (exit load, stamp duty and tax are not included):
- **SIP comparison** - the same monthly SIP in 2-5 funds; shows invested amount, value, gain and XIRR.
  SIP day can be 1-28; if that day is a holiday, the instalment uses the next day with a NAV, just like a real SIP.
- **STP vs Lump sum vs SIP** - a large amount parked in a liquid/overnight/arbitrage fund and moved monthly into an
  equity fund, compared with investing all at once and with a plain SIP.
- **SWP planner** - how long monthly withdrawals would last.

**Watchlist & Alerts** - alerts when a watched fund's trend, rating, manager or cost changes, when its 1-month return
falls below -5%, or when a watched stock's RSI, Supertrend or MACD signal changes. You can add your own rules.

**Daily History** - compare any two days: rank changes and new signals. You can also run the daily job now.

**Backtest** - tests a screen on past data month by month without looking ahead. A hit rate above 55% is useful.

## 7. System pages
- **Data Health & Sources** - source status, live connection test, coverage by category, rejected and conflicting data.
- **Provider Feeds** - import a permitted Value Research / Morningstar / ACE MF / Advisorkhoj export to compare returns on the same date.
- **Settings** - data sources, CAGR basis, risk-free rate, trend thresholds, daily refresh list, backup and restore.
- **Light or dark look** - the menu at the top right -> Settings -> Theme.

## 8. How ranking and Our Rating work
The app calculates everything itself from official NAVs; nothing is copied from another website.
Our Rating (within each category): 3-year return 25%, 5-year return 15%, Sharpe 20%, maximum drawdown 15%,
rolling consistency 15%, expense ratio 10%. Stars: top 10% = 5 stars, next 22.5% = 4, middle 35% = 3,
next 22.5% = 2, bottom 10% = 1. A fund needs at least 3 years of history.

## 9. Suggested routine
**Every morning (10 minutes):** Dashboard -> run your saved screen -> study 2-3 funds in Fund Research.
**Every week:** review alerts; compare with last week in Daily History.
**Every month:** take a backup (Settings -> Backup & restore); update the risk-free rate a few times a year.
**Before a client meeting:** compare options, test SIP/STP plans, download the report.

## 10. Tips
1. Use only Verified figures with clients.
2. Never decide on one signal - check trend, rating, drawdown and fund manager together.
3. Before suggesting a switch, check exit load, tax and the client's goal.
4. When comparing with any website, make sure the NAV date is the same.
5. Do not close the black window while working; do not move or rename the folder after installing.
6. Past performance is not a guarantee. Mutual fund investments are subject to market risks.
