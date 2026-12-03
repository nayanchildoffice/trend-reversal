# V17.1 changelog (3-Dec-2026)
- New **🔍 Why is a fund not in the results?** explainer in the MF Trend Screener: paste fund names and see, per fund,
  which rule removed it (universe/plan, fund age, unverified data, minimum peers, strict coverage, or percentile vs threshold).
- Strict verified coverage default lowered from 100% to 95%, so one or two late NAV updates no longer hide a whole category.
- Hidden categories now show as a clear yellow warning (with the number of schemes hidden) instead of a small caption.
- Dashboard: every Trend signal card now has a **View list** button that opens the list of schemes with that signal
  (category percentiles that triggered it, returns, Our Rating, category filter, sort and CSV download).
- 3 new automated tests (60 shipped tests, all passing).

# V17 changelog (2-Dec-2026)
- Removed the client section (client vault, CAMS/KFintech/MFCentral/Investwell imports, reconciliation, SIP/AUM/brokerage
  tracking) on request. The app is now a pure research and planning tool; no client personal data is stored.
- "Distributor" menu renamed to "Planning & Tools".
- User guide rewritten in simple English, both inside the app (User Guide page) and in docs/USER_GUIDE.md.
- Fewer dependencies (cryptography, casparser and xlrd are no longer needed).

# V16 changelog

## 2-Dec-2026 update
Professional theme (navy sidebar, KPI cards, light + dark palettes, green/red return colouring); in-app Hinglish guide
(📘 Kaise Use Karein) with routine, tips, data-source reliability and live verification proof; all pages visible in the
sidebar; dashboard warning noise summarised; live 5-fund verification against Kuvera added as a permanent test.

## Client book (new)
CAMS EDGE360 / mailback, KFintech distributor services, MFCentral (investor-consented CAS) and Investwell Mint
integration through report imports. The authorised-API slot is for firms with issued credentials; no portal login or
scraping. Encrypted client vault (AES-256-GCM, PBKDF2 600k), masking, audit trail, encrypted backups, 30-minute auto-lock.
Readers: password ZIP, DBF, XLS/XLSX (with title rows), CSV/pipe/tab, CAS PDF. Automatic report-type and source detection,
editable and saveable column mapping. ISIN check-digit and AMFI identity verification, PAN check, transaction-type
normalisation, TICOB balance-row protection, cross-source de-duplication, conflict isolation, rejected-row reasons.
Analytics: FIFO ledger with reversal matching, valuation at the official NAV (unknown values are never zero), scheme and
client XIRR, holdings reconciliation, transaction NAV and units×NAV checks, integrity checks, SIP tracker, AUM monitor
and history, brokerage verification against a rate card, holdings × Trend Change Screener with replacement and emerging-
opportunity research. See docs/CLIENT_BOOK.md.

## From the extended specification
1D and 10Y periods; ready-made strategies (Early Reversal, Emerging Recovery, Strong Turnaround, Consistent Performer,
Losing Momentum, Hidden Opportunities, Persistent Laggards) and saved custom strategies; SWP planner; backup & restore;
light/dark mode via Streamlit's theme setting; backtest forward-date fix.

# V15 changelog (previous release)

## Critical V14 defects found and fixed
These were confirmed against the live AMFI files on 1-Dec-2026.

1. **Zero schemes selected.** AMFI's `NAVAll.txt` now has Plan and Option columns with values like "Growth Option" and "GROWTH".
   V14 required `option == 'growth'`, so the Regular/Direct Growth universe came out empty. V15 normalises every live option variant.
2. **Historical engine broken.** The AMFI history report header is now `NAV Name`, not `Scheme Name`. V14's parser dropped
   every row, so the archive windows failed. V15 reads both headers.
3. **Split peer groups.** One SEBI category appears under two headings, e.g. Large Cap as 104 + 54 rows and Liquid as 225 + 183.
   V14 ranked each fragment separately. V15 maps all labels to canonical SEBI categories.
4. **Wrong text decoding.** AMFI sends UTF-8 as `text/plain` without a charset, so text came out garbled (e.g. "Childrenâ€™s"). Fixed.
5. **Interval Fund headings** ("Interval Fund Schemes(...)") were read as AMC names. Fixed.
6. **Plan guessed as Regular** when AMFI left it blank. V15 never guesses. It resolves the plan from mfnav.in's name for the
   same code and date, otherwise marks it Unspecified.
7. **IDCW options** written as "Income Distribution cum Capital Withdrawal" were not recognised. Fixed.
8. **Young funds blocked strict categories** in V14. V15 counts coverage only for schemes old enough for each period.
9. **CAGR convention** (actual days / 365.25) did not match industry figures. V15 uses nominal years by default and reproduces
   Kuvera's published returns on live data. Actual-day bases remain available.
10. **Stocks always dropped today's bar.** V15 keeps it after 4:00 pm IST.
11. Found during V15 testing and fixed: NaN star ratings crashed alert evaluation; the dataset cache could be reused
    after the universe's scheme list changed.

## Retained from V11–V14
AMFI official primary plus mirror cross-check; strict verification default; complete-category coverage rule; mid-rank percentiles;
strong/weak periods with Match All/Any and top/bottom %; separate "all schemes" and "matches" views; provider CSV import
with same-date comparison (V12/V13 Value Research workflow, now generic); manual AMFI file import backup; visible scheme
directory; automatic free-port launcher; TradingView/NSE/BSE/AMC research links; NAV audit; evidence export; connection test.

## New in V15
Multi-page dashboard; Equity, Debt, Hybrid, Index, ETF, FoF and Solution universes; trend detection (6 trends) and category
rotation; risk analytics (Sharpe, Sortino, Alpha, Beta, R², tracking error, information ratio, capture ratios, drawdown,
rolling returns, consistency); benchmark comparison; TER/AUM/fund manager metadata; Our Rating; scheme comparison; fund
research page with charts; portfolio-disclosure change comparison; stocks and ETFs with fundamentals (PE, PEG, ROE, ROCE,
EPS growth) and technicals (EMA, RSI, MACD, Supertrend, volume) plus filters and charts; client portfolio review with
restructuring alternatives; SIP / STP / lump-sum simulation with XIRR; watchlist, automatic and custom alerts; daily
snapshots, rank changes, new opportunities, history; walk-forward backtest; Excel (with per-calculation audit), CSV and PDF
reports; independent recalculation of every return; published-return cross-check; source-health diagnostics; retries,
stale-cache fallback, backup directory; Windows auto-installer, desktop shortcut, 08:30 scheduled daily research and
notifications; 53 automated tests.
