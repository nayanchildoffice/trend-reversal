# Unconnected feeds, failed tests and remaining limitations (honest disclosure)

## Feeds that are NOT connected
| Feed | Why | What the software offers instead |
|---|---|---|
| Value Research | No public API; data is licensed | Import a permitted export (Provider Feeds page or `feeds\` folder) with column mapping; same-date comparison; licensed-API adapter if you subscribe |
| ACE MF | Licensed product | Same import / licensed-API adapter |
| Morningstar | Licensed data | Same import / licensed-API adapter |
| Advisorkhoj | No public API | Same import |
| TradingView | No public data API | Chart links only |
| BSE | No stable public API | `.BO` symbols through Yahoo Finance |
| NSE quote API | Returned **HTTP 403 "Access Denied"** in a live test on 1-Dec-2026 (bot protection) | Cross-check shows "Unavailable"; Yahoo remains the price source |
| NSE index constituent CSVs | Could not be confirmed live (the browser blocked the download) | If unavailable, use "My list" or the watchlist |

The licensed-API adapter is generic (URL template + key header + JSON map). It has **not** been tested against any
real provider API because none was available.

## Data limitations
* MFAPI and mfnav.in are mirrors of AMFI data. "Verified" means two publications of the same AMFI NAV agree.
  It does not mean the NAV was independently valued.
* **Regular-plan metadata:** Kuvera lists Direct plans only (a Regular ISIN returned 404 live). For Regular plans,
  fund manager, AUM and riskometer come from the Direct plan of the same scheme (labelled as such). The Regular TER is
  **unavailable**, so the TER flag and the TER part of Our Rating do not apply to Regular plans. Import TER from a
  provider export if you need it.
* AUM is shown in the units Kuvera publishes. Those units were not confirmed, so treat AUM as relative. Verify all metadata against the AMC factsheet.
* **Portfolio holdings / overlap:** no free holdings feed. Portfolio changes need two AMC monthly disclosure files that you upload.
  The parser is heuristic and was tested only on synthetic files laid out like AMC disclosures.
* **Benchmarks** are index-fund proxies of the TRI (NAV includes the fund's expense ratio). Categories without a
  configured proxy (debt, hybrid, sectoral) get no beta/alpha/capture figures.
* Legacy schemes whose plan cannot be determined (e.g. "Plan B") are excluded from Regular/Direct universes. Choose Plan "Any" to see them.
* Sectoral/Thematic is one SEBI category with very different mandates, so ranks there are less meaningful.
* "Equity & Other ETF" mixes equity and some debt ETFs because AMFI's "Other ETFs" heading mixes them.
* Yahoo Finance data is single source, delayed, and subject to Yahoo's terms. Commercial use may need licensed data.
* AMFI publishes NAVs once a day (by about 11 pm). There is no intraday data.
* The backtest has survivorship bias and applies current categories to the past.

## Testing limitations (see TEST_REPORT.md)
* **Windows was NOT tested.** The build machine is Linux. The `.bat`/PowerShell installer, Task Scheduler task,
  desktop shortcut, winget Python install and Windows notifications were checked by review only, never run.
* **The full live pipeline did NOT run end-to-end.** The build sandbox blocks all data hosts. Live checks used your
  computer's browser instead. Real AMFI, MFAPI, mfnav.in, Kuvera and Yahoo payloads were fetched and checked, and their
  formats and values are in the automated tests. But the complete app (hundreds of schemes, all sources) has never
  run against live data. Run tools\TEST_CONNECTION.bat first, then a full load, and compare a few schemes with the AMC factsheet.
* yfinance fundamentals/statements and the NSE cross-check code were tested only offline (indicator maths on synthetic data).
* Network timing on your connection was not measured. The first full load is estimated at 2–5 minutes.

No claim is made that the software is bug-free. Treat outputs as research inputs, not advice.
