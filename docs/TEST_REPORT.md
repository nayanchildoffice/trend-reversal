# Test report — Trend Intelligence V17 (2-Dec-2026)

**Result: 60 of 60 automated tests passed** (core calculations, live-data fixtures and every page of the interface).

## 1. Live data verification (real payloads, fetched through the user's computer)
The build sandbox cannot reach any data host (HTTP 403 from its egress proxy). Live checks were therefore run in
the browser of the user's linked computer on 1-Dec-2026, and the real payloads were saved as test fixtures.

| Check | Result |
|---|---|
| AMFI NAVAll.txt format (header, Plan/Option columns, headings) | Confirmed; 14,486 rows, 8,825 dated 30-Nov-2026 |
| AMFI history report format | Confirmed; header `NAV Name` (exposed V14 defect) |
| AMFI vs MFAPI vs mfnav.in NAVs on 1Y/3Y/5Y anchor dates (codes 120716, 100033) | **Identical** (e.g. 183.092 / 137.9592 / 114.1637; 920.27 / 720.29 / 669.3) |
| Engine returns vs Kuvera's independently published returns (120716, NAV 30-Nov-2026) | 1W 3.1562 vs 3.15625; 1Y 0.6244; 3Y 10.122; 5Y 10.0447 — **match within 0.001 pp** |
| Category headings | Same SEBI category under two naming styles (Large Cap 104 + 54) — canonical map added and tested on all 97 active live headings |
| Blank Plan/Option rows (e.g. Motilal Oswal Large Cap) | Resolved from mfnav.in names for the same date; tested with the real rows |
| Kuvera metadata | Direct-plan ISIN OK (TER 0.25%, manager, AUM); Regular-plan ISIN → 404 (fallback added) |
| Yahoo Finance chart API | OK — RELIANCE.NS daily bars through 1-Dec-2026 |
| NSE quote API | **HTTP 403 Access Denied** (bot protection) — disclosed; best-effort only |
| NSE index CSV | **Not confirmed** (browser refused the download) |

## 1b. Live multi-fund verification (2-Dec-2026, NAV date 1-Dec-2026)
Real NAVs fetched from MFAPI for 5 funds across categories, returns calculated by the app's engine, compared with
Kuvera's independently published returns for the same NAV date:

| Fund | 1W | 1Y | 3Y | 5Y | Result |
|---|---|---|---|---|---|
| SBI Large Cap – Direct | 2.5868 | 3.6257 | 11.0787 | 11.1947 | match |
| HDFC Large Cap – Direct | 1.6647 | 1.4877 | 9.9015 | 12.7479 | match |
| Parag Parikh Flexi Cap – Direct | 2.6534 | 2.6380 | 13.1984 | 12.9308 | match |
| HDFC Mid Cap – Direct | 0.9799 | 3.4440 | 15.1465 | 19.3801 | match |
| Nippon India Small Cap – Direct | 2.3636 | 9.2555 | 12.3952 | 18.2731 | match |

20/20 figures agree (max difference 0.00004 pp = rounding); the independent recalculation passed for every figure.
AMFI's official history report confirmed MFAPI's month-end NAV for SBI Large Cap Regular on Sunday 30-Nov-2025 (96.0668).
Observed: MFAPI had not yet published the 1-Dec-2026 NAV for two schemes when Kuvera had (mirrors can lag by hours);
the engine handles this with a common closing date and same-date-only comparisons.
**Value Research could not be compared automatically:** its returns load via JavaScript and cached pages showed stale
dates (March/July 2026). Use the Provider Feeds import of a permitted VR export, or compare manually on the same NAV date.

## 2. Automated tests
* **Real-format fixtures:** verbatim live AMFI lines, a live Large Cap excerpt (both heading styles, real option
  strings), all live headings, real MFAPI NAVs with Kuvera's published returns.
* **Fake web server** (`tests/fakeweb.py`) serving the exact live formats of AMFI, MFAPI, mfnav.in and Kuvera, with
  faults injected: stale NAV, conflicting mirror NAV, missing mirror date, young scheme, Direct-only metadata.
* **Interface:** Streamlit AppTest runs the real app (first-open auto-load) and every one of the 14 pages, plus
  interactions (screener modes and validation, fund detail, compare, SIP, backtest).
* **Real server:** `launch.py` started Streamlit, `/_stcore/health` returned `ok`, and the offline path (all sources
  blocked) showed a clear error plus the manual AMFI import option.
* **Scale:** 480-scheme universe processed in ~23 s (excluding network), 4,764/4,764 returns independently recalculated.

- `test_core.py::test_navall_current_format_plan_option` — PASSED
- `test_core.py::test_history_nav_name_header` — PASSED
- `test_core.py::test_old_format_inference` — PASSED
- `test_core.py::test_display_names_disambiguated` — PASSED
- `test_core.py::test_directory_rejects_stale_future_conflict` — PASSED
- `test_core.py::test_anchor_month_end_and_week` — PASSED
- `test_core.py::test_point_returns_hand_calculated` — PASSED
- `test_core.py::test_status_levels` — PASSED
- `test_core.py::test_independent_check_detects_wrong_value` — PASSED
- `test_core.py::test_percentile_midrank_ties` — PASSED
- `test_core.py::test_drawdown_and_risk` — PASSED
- `test_core.py::test_screen_top_bottom_all_any` — PASSED
- `test_core.py::test_trend_rules` — PASSED
- `test_core.py::test_rating_distribution` — PASSED
- `test_core.py::test_xirr_known` — PASSED
- `test_core.py::test_sip_stp_constant_nav` — PASSED
- `test_core.py::test_portfolio_disclosure_compare` — PASSED
- `test_core.py::test_rsi_wilder_and_macd` — PASSED
- `test_core.py::test_supertrend_direction` — PASSED
- `test_core.py::test_offline_falls_back_to_labelled_cache` — PASSED
- `test_core.py::test_html_error_page_never_cached` — PASSED
- `test_core.py::test_mirror_validation` — PASSED
- `test_core.py::test_mfnav_pagination` — PASSED
- `test_core.py::test_end_to_end_pipeline_store_reports` — PASSED
- `test_core.py::test_backtest_no_lookahead` — PASSED
- `test_core.py::test_provider_compare_same_date_only` — PASSED
- `test_core.py::test_live_data_matches_published_returns` — PASSED
- `test_core.py::test_live_headings_canonical` — PASSED
- `test_core.py::test_utf8_without_charset_decoded` — PASSED
- `test_core.py::test_live_excerpt_plan_option_resolution` — PASSED
- `test_core.py::test_regular_plan_metadata_from_direct_sibling` — PASSED
- `test_core.py::test_daily_job_writes_reports` — PASSED
- `test_core.py::test_excel_robust_to_empty_and_duplicate_columns` — PASSED
- `test_core.py::test_live_multi_fund_verification_vs_kuvera` — PASSED
- `test_core.py::test_swp_and_new_periods` — PASSED
- `test_ui.py::test_first_open_autoloads` — PASSED
- `test_ui.py::test_page_renders[guide]` — PASSED
- `test_ui.py::test_page_renders[dashboard]` — PASSED
- `test_ui.py::test_page_renders[screener]` — PASSED
- `test_ui.py::test_page_renders[trends]` — PASSED
- `test_ui.py::test_page_renders[fund]` — PASSED
- `test_ui.py::test_page_renders[compare]` — PASSED
- `test_ui.py::test_page_renders[stocks]` — PASSED
- `test_ui.py::test_page_renders[portfolio]` — PASSED
- `test_ui.py::test_page_renders[sipstp]` — PASSED
- `test_ui.py::test_page_renders[alerts]` — PASSED
- `test_ui.py::test_page_renders[history]` — PASSED
- `test_ui.py::test_page_renders[backtest]` — PASSED
- `test_ui.py::test_page_renders[health]` — PASSED
- `test_ui.py::test_page_renders[feeds]` — PASSED
- `test_ui.py::test_page_renders[settings]` — PASSED
- `test_ui.py::test_screener_results` — PASSED
- `test_ui.py::test_fund_research_detail` — PASSED
- `test_ui.py::test_compare_two` — PASSED
- `test_ui.py::test_sip` — PASSED
- `test_ui.py::test_backtest_runs` — PASSED
- `test_ui.py::test_screener_preset_applies` — PASSED

## 3. Defects found by testing and fixed during the build
NaN star ratings crashed alert evaluation; the dataset cache was reused after the universe changed; Excel column
sizing failed on empty columns; the Interval-fund heading was read as an AMC name; UTF-8 was decoded as Latin-1;
"Force re-download" honoured the 1-hour disk cache.

## 4. NOT tested — must be done on the target PC
1. **Windows**: installer (`setup/install.ps1`), winget Python install, `.bat` files, desktop shortcut, Task
   Scheduler job, balloon notification. Reviewed only; PowerShell was not available in the build environment.
2. **Full live end-to-end load** of a complete universe against all live sources together.
3. yfinance fundamentals/statements and the NSE cross-check on live data.
4. Real AMC portfolio disclosure files (the parser was tested on a synthetic layout).
5. Licensed provider APIs (none available).

**Recommended acceptance test on Windows:** run 1_INSTALL.bat → tools\TEST_CONNECTION.bat → 2_START.bat → load Equity |
Regular | Growth → Data Health → check recalculation is 100% and coverage is high → compare 3–5 schemes' 1Y/3Y/5Y
with the AMC factsheet or Value Research for the same NAV date → tools\RUN_TESTS.bat.
