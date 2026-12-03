# Methodology — Trend Intelligence V15

## 1. Data sources and roles

| Source | Role | Status |
|---|---|---|
| AMFI `NAVAll.txt` | Official directory: AMFI code, ISIN (growth/payout and reinvestment), scheme name, plan, option, NAV, NAV date, SEBI category heading, AMC | Primary |
| AMFI NAV history report (`DownloadNAVHistoryReport_Po.aspx`) | Official NAVs in a 7-day window before each anchor date | Primary for anchor NAVs |
| MFAPI (`api.mfapi.in/mf/{code}`) | Full daily NAV history: cross-check and analytics (risk, rolling, drawdown, backtest, SIP/STP) | Mirror of AMFI |
| mfnav.in (`/api/date/{date}`) | All-scheme snapshot for each exact date used: cross-check; backup directory; resolves blank plan/option | Mirror of AMFI |
| Kuvera public API (via `mf.captnemo.in/kuvera/{ISIN}`) | TER, AUM, fund manager, riskometer, published returns (independent return calculation) | Unofficial; Direct plans only |
| Yahoo Finance (`yfinance`) | Stock/ETF OHLCV, fundamentals, annual statements | Single source |
| NSE | Index constituent CSVs; quote cross-check | Best effort (often blocked) |

MFAPI and mfnav.in are derived from AMFI publications. Agreement proves the figures were transcribed consistently;
it is not an independent valuation of the NAV.

## 2. Directory cleaning
* **Canonical SEBI categories.** The live AMFI file (verified 1-Dec-2026) lists the same category under two naming
  styles depending on the AMC upload, e.g. `Equity Scheme - Large Cap Fund` (104 active rows) and
  `Equity Schemes - Large Cap Fund` (54 rows); `Debt Scheme - Liquid Fund` and `Income/Debt Oriented Schemes - Liquid Fund`.
  All labels are mapped to one canonical group/category (e.g. Equity › Large Cap Fund = 158 rows) so peer groups are complete.
  Legacy debt labels map to SEBI names (Short Term → Short Duration, Ultra Short to Short Term → Low Duration,
  Dynamic Term → Dynamic Bond, Floating Interest Rates → Floater, etc.). The raw AMFI heading is kept for audit.
* **Plan / option.** Taken from AMFI's Plan and Option fields. Where both are blank and the name does not say, the
  plan is `Unspecified` (never guessed) and is resolved only from mfnav.in's scheme name for the same code and date;
  legacy plans (e.g. "Plan B") stay Unspecified and are excluded from Regular/Direct universes.
* **Rejected:** NAV ≤ 0 or non-numeric; NAV date in the future; NAV older than `stale_days` (5) versus the common
  closing date; conflicting duplicate rows for the same code/date (both removed); duplicates (latest kept).
* **Common closing date:** the latest NAV date published by at least 25% of the modal count.

## 3. Returns
* **Anchor:** same calendar day N months before the common closing date, clamped to month end
  (31-Mar → 28/29-Feb); 1W = 7 days before.
* **NAV used:** the last NAV on or before the anchor within 7 calendar days (holidays/weekends). AMFI dates are
  preferred when available. No NAV in the window → the period is blank (never estimated or interpolated).
* **Formula:** periods < 1Y absolute `(End/Start − 1) × 100`. Periods ≥ 1Y CAGR `((End/Start)^(1/N) − 1) × 100`
  with N = years (industry convention used by AMFI disclosures, Value Research and Kuvera). Live check on
  30-Nov-2026 reproduced Kuvera's published 1W/1Y/3Y/5Y for UTI Nifty 50 Index Fund to < 0.001 pp. Actual-day
  bases (365 or 365.25) are optional in Settings.

## 4. Verification status (per scheme, per period)
| Status | Rule | Ranked in strict mode |
|---|---|---|
| Verified | AMFI official NAV + at least one mirror agree on BOTH start and end dates | Yes |
| Mirrors agree | Two mirrors agree on both dates; AMFI value unavailable | Optional level |
| Official only | AMFI on both dates, no second source | Research level only |
| Single source | One mirror only | Research level only |
| Conflict | Any source disagrees beyond tolerance (max(0.0005, 0.002% of NAV)), or independent recalculation failed | Never |

**Independent recalculation:** every return is recomputed by a second implementation (pandas, log-based CAGR);
any mismatch > 1e-6 pp turns the figure into Conflict. **Published-return check:** where Kuvera publishes returns
for the identical NAV date, 1Y/3Y/5Y are compared (tolerance 0.30 pp) and shown as Match/Mismatch.

## 5. Screening
Peers = schemes in the same canonical category having ALL selected periods at the chosen verification level.
Percentile = mid-rank `(below + 0.5 × ties incl. self) / n × 100`. Strong: percentile ≥ 100 − top%. Weak: ≤ bottom%.
Match All / Any per side. Strong-only and weak-only modes. Categories with < 5 peers are not ranked.
**Strict coverage:** a category is ranked only if every *age-eligible* scheme (first NAV on/before the anchor) has
the selected periods at the required level — young schemes no longer block a category.
Score = mean(strong percentiles, 100 − weak percentiles).

## 6. Trend detection (category percentiles, thresholds editable)
| Trend | Rule |
|---|---|
| Strong Momentum | 1M, 3M, 6M ≥ 75 |
| Early Reversal | 1M ≥ 75 and 1W ≥ 60, 6M < 50 and 1Y ≤ 40 |
| Emerging Recovery | 3M ≥ 60 and 6M ≥ 60, 1Y ≤ 55 and (2Y ≤ 40 or 3Y ≤ 40) |
| Consistent Performance | ≥ 3 of 1Y/2Y/3Y/5Y available, all ≥ 60 |
| Losing Momentum | (1Y ≥ 60 or 3Y ≥ 60) and 1M ≤ 40 and 3M ≤ 40 |
| Persistent Laggard | 1Y ≤ 25 and 3Y ≤ 25 (and 5Y ≤ 25 if available) |
| Category Rotation | Category median 3M in top third of its group while 1Y median in bottom half = Rotating In; reverse = Rotating Out; also Sustained Leader/Laggard |

## 7. Risk analytics (3 years of weekly Friday NAVs)
Volatility = SD(weekly) × √52. Sharpe = (3Y CAGR − Rf) / volatility. Sortino uses downside deviation below weekly
Rf. Beta = cov(fund, benchmark)/var(benchmark). Alpha (Jensen) = Rp − [Rf + β(Rb − Rf)] on 3Y CAGRs. R², tracking
error, information ratio, up/down capture (36 monthly returns). Max drawdown over 5 years with peak, trough and
recovery dates. Rolling 1Y and 3Y returns (weekly steps, last 5 years): mean, median, min, max, % positive.
Consistency = % of weeks the fund's rolling 1Y return beat its category median. Rf default 6.50% — set it to the
current 91-day T-bill yield in Settings.
**Benchmark:** an index fund tracking the category's TRI (resolved by name from the live directory, Direct-Growth,
lowest code = longest history), e.g. UTI Nifty 50 Index Fund (120716) for Large Cap. Its NAV is TRI minus the
fund's expense ratio, so excess return vs benchmark is slightly flattered (~0.2–0.4% p.a.). Map editable in
`config/benchmarks.json`. Categories without a mapping show no benchmark statistics.

## 8. Our Rating (house rating)
Within category, among schemes with a 3Y return: weighted percentile composite — 3Y return 25%, 5Y return 15%,
Sharpe 3Y 20%, max drawdown 5Y 15%, rolling consistency 15%, expense ratio 10% (lower better). Missing components
are dropped and weights renormalised; needs 3Y + ≥ 2 others; ≥ 5 rated peers. Stars by composite percentile: top
10% ★★★★★, next 22.5% ★★★★, middle 35% ★★★, next 22.5% ★★, bottom 10% ★. Regular plans usually lack TER (see
LIMITATIONS), so their rating uses the other five components. Quantitative, backward-looking; not a recommendation.

## 9. Planning tools
* **Portfolio review:** holdings valued at the latest AMFI NAV; flags for bottom-quartile 1Y/3Y, Losing Momentum,
  Persistent Laggard, same-category overlap, > 30% concentration, TER > category median + 0.25%. Actions:
  "Retain", "Review", "Switch research suggested" (≥ 2 performance flags). Alternatives = 4–5★ schemes, same category & plan.
* **SIP/STP:** historical simulation on actual NAVs; instalment on the chosen day or next NAV date; XIRR by bisection
  (365-day year). Ignores exit load, stamp duty, taxes.
* **Portfolio changes:** compares two AMC monthly portfolio disclosures (by ISIN when available): new entries, exits,
  weight changes.

## 10. Backtest
Walk-forward monthly: screen with NAVs ≤ t only, forward return over H months versus all category peers. Reports hit
rate vs category median, average/median excess, per-date results. Biases: survivorship (closed/merged schemes
absent), current category labels applied to the past; start no earlier than June 2018 (post SEBI re-categorisation).

## 11. Stocks & ETFs
EMA 20/50/200; RSI 14 (Wilder); MACD 12/26/9; Supertrend 10/3 (Wilder ATR); volume vs 20-day average; 52-week
range. Fundamentals from Yahoo: PE, forward PE, PEG (Yahoo; else PE ÷ annual EPS growth, labelled computed), PB,
ROE, ROA, debt/equity, margins, growth. ROCE = EBIT / (total assets − current liabilities) from the latest annual
statements (computed). Returns use adjusted close; today's bar is excluded until 4:00 pm IST.
