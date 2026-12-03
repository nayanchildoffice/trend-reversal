"""Unit and regression tests for the calculation and data layers."""
import datetime as dt
import io
import math
from datetime import date

import numpy as np
import pandas as pd
import pytest

import fakeweb
from ti import amfi, backtest, config, feeds, metrics, mirrors, net, portfolio, reports, research, stocks, store, universe

# Verbatim lines from the live AMFI files retrieved on 1-Dec-2026
NAVALL_REAL = """Scheme Code;ISIN Div Payout/ ISIN Growth;ISIN Div Reinvestment;Scheme Name;Plan;Option;Net Asset Value;Date

Open Ended Schemes(Children’s Fund - Childrens' Fund)

Axis Mutual Fund

135762;INF846K01WO1;-;Axis Children's Fund;Direct Plan;Growth Option;31.8815;30-Nov-2026
135765;INF846K01WP8;-;Axis Children's Fund;Direct Plan;IDCW Option;29.3686;30-Nov-2026
135759;INF846K01WJ1;-;Axis Children's Fund;Regular Plan;Growth Option;27.7123;30-Nov-2026
135763;INF846K01WS2;INF846K01WQ6;Axis Children's Fund;Direct Plan;IDCW Option;29.4241;30-Nov-2026
135764;INF846K01WR4;-;Axis Children's Fund;Direct Plan;Growth Option;32.4912;30-Nov-2026
"""
HISTORY_REAL = """---
Scheme Code;NAV Name;Plan;Option;ISIN Div Payout/ISIN Growth;ISIN Div Reinvestment;Net Asset Value;Date


Open Ended Schemes ( Equity Scheme - Multi Cap Fund )


Aditya Birla Sun Life Mutual Fund
148921;Aditya Birla Sun Life Multi-Cap Fund-Direct Growth;Direct Plan;GROWTH;INF209KB1Y49;;23.25;27-Nov-2026
148920;Aditya Birla Sun Life Multi-Cap Fund-Direct IDCW Payout;Direct Plan;IDCW Payout;INF209KB1Y56;;19.13;27-Nov-2026
148918;Aditya Birla Sun Life Multi-Cap Fund-Regular Growth;Regular Plan;GROWTH;INF209KB1Y23;;21.6;27-Nov-2026
"""
OLD_FORMAT = """Scheme Code;ISIN Div Payout/ ISIN Growth;ISIN Div Reinvestment;Scheme Name;Net Asset Value;Date
Open Ended Schemes(Equity Scheme - Large Cap Fund)
X Mutual Fund
100001;INF000000001;-;X Bluechip Fund - Direct Plan - Growth;50.1;27-Nov-2026
100002;INF000000002;-;X Bluechip Fund - Regular Plan - IDCW;40.1;27-Nov-2026
100003;INF000000003;-;X Dividend Yield Fund - Growth;20.0;27-Nov-2026
"""


# ------------------------------------------------------------------ AMFI parsing (V14 regression)
def test_navall_current_format_plan_option():
    rows = amfi.parse(NAVALL_REAL)
    assert len(rows) == 5
    r = {x["code"]: x for x in rows}
    assert r["135762"]["plan"] == "Direct" and r["135762"]["option"] == "Growth"   # V14 bug: 'growth option' != 'growth'
    assert r["135759"]["plan"] == "Regular"
    assert r["135765"]["option"] == "IDCW"
    assert r["135763"]["isin_reinv"] == "INF846K01WQ6"
    assert r["135762"]["isin"] == "INF846K01WO1" and r["135762"]["amc"] == "Axis Mutual Fund"
    assert (r["135762"]["group"], r["135762"]["category"]) == ("Solution Oriented", "Children's Fund")


def test_history_nav_name_header():
    rows = amfi.parse(HISTORY_REAL)   # V14 bug: looked for 'scheme name' and dropped every row
    assert [x["code"] for x in rows] == ["148921", "148920", "148918"]
    assert rows[0]["category"] == "Multi Cap Fund" and rows[0]["group"] == "Equity"
    assert rows[0]["option"] == "Growth" and rows[1]["option"] == "IDCW"
    assert rows[2]["nav"] == 21.6 and rows[2]["navdate"] == date(2026, 11, 27)


def test_old_format_inference():
    rows = {x["code"]: x for x in amfi.parse(OLD_FORMAT)}
    assert rows["100001"]["plan"] == "Direct" and rows["100001"]["option"] == "Growth"
    assert rows["100002"]["plan"] == "Regular" and rows["100002"]["option"] == "IDCW"
    assert rows["100003"]["option"] == "Growth"   # 'Dividend Yield' is not an IDCW option
    assert rows["100003"]["plan"] == "Unspecified"   # no plan in field or name: never guessed


def test_display_names_disambiguated():
    d = amfi.Directory(amfi.parse(NAVALL_REAL) * 1, "test", False, date(2026, 12, 1))
    names = [r["display"] for r in d.rows]
    assert len(set(names)) == len(names)
    assert any(n.endswith("[135764]") for n in names)  # two Direct Growth variants with same name
    assert all("Plan" in n for n in names)


def test_directory_rejects_stale_future_conflict():
    base = amfi.parse(NAVALL_REAL)
    stale = dict(base[0], code="999001", navdate=date(2026, 11, 1))
    future = dict(base[0], code="999002", navdate=date(2026, 12, 9))
    dup = dict(base[1], nav=base[1]["nav"] + 1)
    d = amfi.Directory(base + [stale, future, dup] + [dict(base[0], code=str(800000 + i)) for i in range(10)], "t", False, date(2026, 12, 1))
    reasons = {r["code"]: r["reason"] for r in d.rejects}
    assert "Stale" in reasons["999001"] and "Future" in reasons["999002"]
    assert base[1]["code"] not in d.by_code   # conflicting duplicate removed entirely
    assert d.common_date == date(2026, 11, 30)


# ------------------------------------------------------------------ return calculations
def test_anchor_month_end_and_week():
    assert metrics.anchor(date(2026, 3, 31), 1) == date(2026, 2, 28)
    assert metrics.anchor(date(2024, 3, 31), 1) == date(2024, 2, 29)
    assert metrics.anchor(date(2026, 11, 30), 0) == date(2026, 11, 23)
    assert metrics.anchor(date(2026, 11, 30), 60) == date(2021, 11, 30)


def test_point_returns_hand_calculated():
    st = metrics.NavStore()
    st.add("AMFI", {date(2025, 11, 28): 100.0, date(2026, 10, 30): 110.0, date(2026, 11, 30): 121.0, date(2026, 11, 23): 120.0})
    st.add("MFAPI", {date(2025, 11, 28): 100.0, date(2026, 10, 30): 110.0, date(2026, 11, 30): 121.0, date(2026, 11, 23): 120.0})
    out = metrics.point_returns(st, date(2026, 11, 30), s={**config.DEFAULTS})
    assert out["1M"]["start_date"] == date(2026, 10, 30)
    assert out["1M"]["return_pct"] == pytest.approx(10.0)
    assert out["1W"]["return_pct"] == pytest.approx(100 * (121 / 120 - 1))
    # 1Y anchor 30-Nov-2025 is a Sunday -> last NAV on/before = Fri 28-Nov-2025, CAGR over 367 days
    assert out["1Y"]["start_date"] == date(2025, 11, 28) and out["1Y"]["days"] == 367
    assert out["1Y"]["return_pct"] == pytest.approx(21.0)   # nominal-years CAGR (industry convention)
    alt = metrics.point_returns(st, date(2026, 11, 30), ["1Y"], s={**config.DEFAULTS, "day_count": 365.0})
    assert alt["1Y"]["return_pct"] == pytest.approx(100 * (1.21 ** (365 / 367) - 1))
    assert out["1Y"]["status"] == "Verified"
    assert "3M" not in out   # no NAV within 7 days of anchor -> blank, never estimated


def test_status_levels():
    s = {**config.DEFAULTS}
    e, a = date(2026, 11, 30), date(2026, 10, 30)
    st = metrics.NavStore(); st.add("AMFI", {e: 2.0, a: 1.0}); st.add("mfnav", {e: 2.0, a: 1.003})
    assert metrics.point_returns(st, e, ["1M"], s)["1M"]["status"] == "Conflict"
    st = metrics.NavStore(); st.add("MFAPI", {e: 2.0, a: 1.0}); st.add("mfnav", {e: 2.0, a: 1.0})
    assert metrics.point_returns(st, e, ["1M"], s)["1M"]["status"] == "Mirrors agree"
    st = metrics.NavStore(); st.add("AMFI", {e: 2.0, a: 1.0})
    assert metrics.point_returns(st, e, ["1M"], s)["1M"]["status"] == "Official only"
    st = metrics.NavStore(); st.add("AMFI", {e: 2.0, a: 1.0}); st.add("mfnav", {e: 2.0004, a: 1.0})   # within 0.0005 rounding tolerance
    assert metrics.point_returns(st, e, ["1M"], s)["1M"]["status"] == "Verified"


def test_independent_check_detects_wrong_value():
    st = metrics.NavStore()
    st.add("AMFI", {date(2026, 10, 30): 100.0, date(2026, 11, 30): 105.0})
    d = metrics.point_returns(st, date(2026, 11, 30), ["1M"])["1M"]
    ser = st.series()
    assert metrics.independent_check(ser, date(2026, 11, 30), d)
    bad = dict(d, return_pct=d["return_pct"] + 0.01)
    assert not metrics.independent_check(ser, date(2026, 11, 30), bad)


def test_percentile_midrank_ties():
    p = metrics.percentile_ranks({"a": 1, "b": 2, "c": 2, "d": 4})
    assert p["a"] == 12.5 and p["b"] == p["c"] == 50.0 and p["d"] == 87.5


def test_drawdown_and_risk():
    idx = pd.bdate_range("2021-01-01", "2026-11-30")
    s = pd.Series(np.linspace(100, 200, len(idx)), idx)
    s.iloc[300:400] = s.iloc[300] * 0.7
    dd = metrics.max_drawdown(s, date(2026, 11, 30), 5)
    assert dd["max_drawdown"] == pytest.approx(-30.0, abs=0.1)
    rm = metrics.risk_metrics(s, date(2026, 11, 30), s, 6.5, 10.0, 10.0)
    assert rm["beta_3y"] == pytest.approx(1.0) and rm["alpha_3y"] == pytest.approx(0.0, abs=1e-9)


# ------------------------------------------------------------------ screening, trends, rating
def _rows(vals):
    out = []
    for i, (cat, rets) in enumerate(vals):
        out.append({"code": str(i), "display": f"S{i}", "category": cat, "group": "Equity", "plan": "Regular", "isin": "",
                    "returns_detail": {p: {"return_pct": v, "status": "Verified"} for p, v in rets.items()}, "metrics": {}, "meta": {}})
    return out


def test_screen_top_bottom_all_any():
    rows = _rows([("A", {"1M": i, "1Y": 10 - i}) for i in range(10)])
    m, ranked, peers = research.screen(rows, ["1M"], ["1Y"], 20, 20)
    assert {x["row"]["code"] for x in m} == {"8", "9"} and peers == {"A": 10}
    m, *_ = research.screen(rows, ["1M"], [], 10, 40)
    assert [x["row"]["code"] for x in m] == ["9"]
    m, *_ = research.screen(rows, [], ["1Y"], 10, 10)
    assert [x["row"]["code"] for x in m] == ["9"]
    rows2 = _rows([("A", {"1M": i, "3M": 10 - i}) for i in range(10)])
    assert len(research.screen(rows2, ["1M", "3M"], [], 20, 40, all_good=True)[0]) == 0
    assert len(research.screen(rows2, ["1M", "3M"], [], 20, 40, all_good=False)[0]) == 4
    # unverified returns are excluded at strict level, included at research level
    rows[0]["returns_detail"]["1M"]["status"] = "Single source"
    assert research.screen(rows, ["1M"], ["1Y"], 20, 20)[2] == {"A": 9}
    assert research.screen(rows, ["1M"], ["1Y"], 20, 20, level=list(research.LEVELS)[-1])[2] == {"A": 10}
    # small categories are not ranked
    assert research.screen(_rows([("B", {"1M": i}) for i in range(4)]), ["1M"], [], 25, 40)[0] == []


def test_trend_rules():
    assert ("Strong Momentum" in [t for t, _ in research.detect_trends({"1M": 80, "3M": 90, "6M": 76})])
    er = research.detect_trends({"1W": 70, "1M": 80, "6M": 30, "1Y": 20})
    assert "Early Reversal" in [t for t, _ in er]
    lm = research.detect_trends({"1M": 10, "3M": 20, "1Y": 80, "3Y": 70})
    assert "Losing Momentum" in [t for t, _ in lm]
    assert research.detect_trends({}) == []


def test_rating_distribution():
    rows = _rows([("A", {"3Y": i, "5Y": i}) for i in range(20)])
    for i, r in enumerate(rows):
        r["metrics"] = {"sharpe_3y": i / 10, "max_drawdown": -40 + i}
    rt = research.our_rating(rows, research.DEFAULT_LEVEL)
    assert len(rt) == 20 and rt["19"]["stars"] == 5 and rt["0"]["stars"] == 1
    assert sorted(v["stars"] for v in rt.values()).count(5) == 2


# ------------------------------------------------------------------ distributor tools
def test_xirr_known():
    assert portfolio.xirr([(date(2021, 1, 1), -1000), (date(2022, 1, 1), 1100)]) == pytest.approx(10.0, abs=1e-4)
    assert portfolio.xirr([(date(2021, 1, 1), 1000)]) is None


def test_sip_stp_constant_nav():
    idx = pd.bdate_range("2023-01-01", "2026-11-30")
    flat = pd.Series(10.0, idx)
    sip = portfolio.simulate_sip(flat, 1000, date(2024, 1, 1), date(2026, 11, 30))
    assert sip["value"] == pytest.approx(sip["invested"]) and abs(sip["xirr"]) < 1e-3
    stp = portfolio.simulate_stp(flat, flat * 2, 12000, 12, date(2025, 1, 1), date(2026, 11, 30))
    assert stp["value"] == pytest.approx(12000) and stp["transfers"] == 12


def test_portfolio_disclosure_compare():
    old = "Name of the Instrument,ISIN,% to Net Assets\nA Ltd,INE000000001,5.0\nB Ltd,INE000000002,3.0\nGrand Total,,100\n"
    new = "Name of the Instrument,ISIN,% to Net Assets\nA Ltd,INE000000001,6.0\nC Ltd,INE000000003,2.0\n"
    diff = portfolio.compare_portfolios(portfolio.parse_portfolio_disclosure(old.encode(), "o.csv"), portfolio.parse_portfolio_disclosure(new.encode(), "n.csv"))
    acts = dict(zip(diff["Instrument"], diff["Action"]))
    assert acts == {"A Ltd": "Increased", "B Ltd": "Complete exit", "C Ltd": "New entry"}


# ------------------------------------------------------------------ technical indicators
def _ohlc(close):
    idx = pd.bdate_range("2024-01-01", periods=len(close))
    c = pd.Series(close, idx, dtype=float)
    return pd.DataFrame({"Open": c, "High": c * 1.01, "Low": c * 0.99, "Close": c, "Volume": 1000.0})


def test_rsi_wilder_and_macd():
    close = pd.Series([44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.10, 45.42, 45.84, 46.08, 45.89, 46.03, 45.61, 46.28, 46.28, 46.00, 46.03, 46.41, 46.22, 45.64])
    r = stocks.rsi(close)
    d = close.diff()
    g, l = d.clip(lower=0), -d.clip(upper=0)
    ag, al = g.iloc[1:15].mean(), l.iloc[1:15].mean()
    assert 0 < r.iloc[-1] < 100 and r.iloc[:13].isna().all()
    assert stocks.rsi(pd.Series(range(1, 40), dtype=float)).iloc[-1] == 100.0
    line, sig, hist = stocks.macd(close)
    assert hist.iloc[-1] == pytest.approx(line.iloc[-1] - sig.iloc[-1])


def test_supertrend_direction():
    up = stocks.add_indicators(_ohlc(np.linspace(100, 200, 300)))
    assert up["ST_dir"].iloc[-1] == 1 and up["Supertrend"].iloc[-1] < up["Close"].iloc[-1]
    dn = stocks.add_indicators(_ohlc(np.linspace(200, 100, 300)))
    assert dn["ST_dir"].iloc[-1] == -1
    sig = stocks.signals(up)
    assert sig["Above EMA200"] and sig["Technical bias"] == "Bullish"


# ------------------------------------------------------------------ data layer robustness
@pytest.fixture()
def world():
    config.today_ist = lambda: fakeweb.END + dt.timedelta(days=1)
    w = fakeweb.World(per_cat=6)
    fakeweb.install(w)
    net.clear_cache()
    return w


def test_offline_falls_back_to_labelled_cache(world):
    d = amfi.load_directory(force=True)
    assert not d.from_stale_cache
    fakeweb.install(world, offline=True)
    d2 = amfi.load_directory(force=True)
    assert d2.from_stale_cache and "CACHED" in d2.source


def test_html_error_page_never_cached(world):
    class Bad(fakeweb.FakeSession):
        def get(self, url, timeout=None, headers=None):
            return fakeweb.FakeResponse(200, "<html>Service unavailable</html>")
    net.session = lambda: Bad(world)
    with pytest.raises(ValueError):
        net.fetch("https://portal.amfiindia.com/spages/NAVAll.txt", "AMFI NAVAll", 0, False, amfi._validate_amfi, cache_key="x_bad")
    assert not net._cache_path("x_bad").exists()


def test_mirror_validation(world):
    with pytest.raises(mirrors.MirrorDateMismatch):
        mirrors.mfnav_snapshot(world.missing_mfnav_day)
    code = world.schemes[0]["code"]
    meta, pts = mirrors.mfapi_history(code)
    assert str(meta["scheme_code"]) == code and len(pts) > 1000
    with pytest.raises(ValueError):
        mirrors._parse_mfapi('{"meta":{"scheme_code":1},"data":[{"date":"01-01-2026","nav":"1"}]}', "2")


def test_mfnav_pagination(world, monkeypatch):
    monkeypatch.setattr(mirrors, "MFNAV", "https://mfnav.in/api/date/{day}?page={page}&page_size=7")
    snap = mirrors.mfnav_snapshot(date(2026, 11, 27))
    assert len(snap) == sum(1 for s in world.schemes if date(2026, 11, 27) in s["path"])


def test_end_to_end_pipeline_store_reports(world):
    d = amfi.load_directory(force=True)
    sel = d.select(groups=["Equity"], plan="Direct", option="Growth")
    ds = universe.build(d, sel, "test-universe")
    assert ds.self_check["passed"] == ds.self_check["checked"] > 0
    st_conf = [p for p, x in ds.by_code().get(world.conflict_code, {"returns_detail": {}})["returns_detail"].items() if x["status"] == "Conflict"]
    assert st_conf == ["1Y"]
    # the conflict blocks strict 1Y ranking for that category only
    cat = ds.by_code()[world.conflict_code]["category"]
    assert cat not in universe.strict_categories(ds, ["1Y"], {"Verified"})
    assert cat in universe.strict_categories(ds, ["1M"], {"Verified"})
    # young scheme does not block 3Y coverage
    assert len(universe.strict_categories(ds, ["3Y"], {"Verified"})) >= 3
    # reports
    m, *_ = research.screen(ds.rows, ["1M"], [], 25, 40)
    fr = reports.frames(ds, research.DEFAULT_LEVEL, m, {"strong": ["1M"]})
    x = reports.to_excel(fr)
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(x))
    assert {"Summary", "Screen matches", "Calculation audit", "Coverage", "Methodology"} <= set(wb.sheetnames)
    aud = fr["Calculation audit"]
    row = aud.iloc[0]
    recomputed = (row["End NAV used"] / row["Start NAV used"] - 1) * 100 if row["Basis"] == "Absolute" else \
        ((row["End NAV used"] / row["Start NAV used"]) ** (12 / config.PERIODS[row["Period"]]) - 1) * 100
    assert recomputed == pytest.approx(row["Return %"], abs=1e-5)
    assert reports.to_pdf(fr)[:4] == b"%PDF"
    # store, rank changes and alerts
    sid1 = store.save_snapshot(ds, research.DEFAULT_LEVEL)
    code = ds.rows[0]["code"]
    store.watch_add("MF", code, ds.rows[0]["display"])
    ds.end = ds.end - dt.timedelta(days=1)   # simulate an older snapshot
    sid0 = store.save_snapshot(ds, research.DEFAULT_LEVEL)
    assert store.previous_snapshot(sid1) == sid0
    assert not store.rank_changes(sid1, sid0).empty
    store.rule_add("MF", "*", "return_1W", ">", -1000)
    assert store.evaluate_mf_alerts(sid1) >= len(ds.rows)
    assert store.evaluate_mf_alerts(sid1) == 0   # de-duplicated


def test_backtest_no_lookahead():
    idx = pd.bdate_range("2019-01-01", "2026-11-30")
    rnd = np.random.default_rng(1)
    series = {str(i): pd.Series(np.exp(np.cumsum(rnd.normal(0.0004, 0.01, len(idx)))), idx) for i in range(12)}
    cats = {k: "A" for k in series}
    s1, p1, i1 = backtest.run(series, cats, ["3M"], [], 25, 40, True, True, date(2021, 1, 1), date(2026, 11, 30), 6)
    altered = {k: v.where(v.index <= "2024-06-30", v * (1 + int(k) / 10)) for k, v in series.items()}
    s2, p2, i2 = backtest.run(altered, cats, ["3M"], [], 25, 40, True, True, date(2021, 1, 1), date(2026, 11, 30), 6)
    early1 = i1[i1["Date"] <= date(2023, 12, 31)][["Date", "Code"]].reset_index(drop=True)
    early2 = i2[i2["Date"] <= date(2023, 12, 31)][["Date", "Code"]].reset_index(drop=True)
    assert early1.equals(early2) and len(early1) > 0


def test_provider_compare_same_date_only(world):
    d = amfi.load_directory(force=True)
    ds = universe.build(d, d.select(groups=["Equity"], plan="Regular", option="Growth")[:6], "t2", analytics=False)
    r = ds.rows[0]
    v = r["returns_detail"]["1Y"]["return_pct"]
    df = pd.DataFrame({"code": [r["code"], r["code"]], "date": [str(ds.end), "2026-11-20"], "1Y": [f"{v + 0.1:.4f}", "5"]})
    recs, rej = feeds.normalise(df, {"AMFI Code": "code", "NAV Date": "date", "1Y": "1Y"}, "VR export")
    out = feeds.compare(ds, recs, 0.3)
    assert list(out["Status"]) == ["Match", f"Not comparable (provider date 2026-11-20 vs {ds.end})"]


def test_live_data_matches_published_returns():
    """Real MFAPI NAVs captured live on 1-Dec-2026; Kuvera independently published returns for the same NAV date."""
    import json, os
    j = json.load(open(os.path.join(os.path.dirname(__file__), "fixtures", "live_mfapi_2026-11-30.json")))
    pts = {dt.datetime.strptime(x.split("=")[0], "%d-%m-%Y").date(): float(x.split("=")[1]) for x in j["120716"].split(",")}
    st = metrics.NavStore(); st.add("MFAPI", pts)
    out = metrics.point_returns(st, date(2026, 11, 30), s={**config.DEFAULTS})
    pub = j["kuvera_published_120716"]
    for p in ("1W", "1Y", "3Y", "5Y"):
        assert out[p]["return_pct"] == pytest.approx(pub[p], abs=0.001), p
    assert metrics.independent_check(st.series(), date(2026, 11, 30), out["3Y"])


def test_live_headings_canonical():
    """Every active heading in the live AMFI file maps to one canonical SEBI category; split naming styles merge."""
    import json, os
    j = json.load(open(os.path.join(os.path.dirname(__file__), "fixtures", "live_amfi_headings_2026-12-01.json"), encoding="utf-8"))
    out = {h: amfi.split_category(h) for h, _ in j["headings"]}
    assert all(k for k, g, c in out.values()), [h for h, v in out.items() if not v[0]]
    assert out["Open Ended Schemes(Equity Scheme - Large Cap Fund)"] == out["Open Ended Schemes(Equity Schemes - Large Cap Fund)"] == ("Open Ended", "Equity", "Large Cap Fund")
    assert out["Open Ended Schemes(Debt Scheme - Liquid Fund)"][1:] == out["Open Ended Schemes(Income/Debt Oriented Schemes - Liquid Fund)"][1:] == ("Debt", "Liquid Fund")
    assert out["Open Ended Schemes(Equity Schemes - ELSS- Tax Saver Fund)"][2] == "ELSS"
    assert out["Open Ended Schemes(Equity Schemes - Thematic Fund)"][2] == out["Open Ended Schemes(Equity Scheme - Sectoral/ Thematic)"][2]
    assert out["Interval Fund Schemes(Income)"][0] == "Interval"
    eq = {c for k, g, c in out.values() if g == "Equity" and k == "Open Ended"}
    assert eq == {"Large Cap Fund", "Large & Mid Cap Fund", "Mid Cap Fund", "Small Cap Fund", "Multi Cap Fund", "Flexi Cap Fund", "Focused Fund",
                  "ELSS", "Value Fund", "Contra Fund", "Dividend Yield Fund", "Sectoral/Thematic"}


def test_utf8_without_charset_decoded(monkeypatch):
    class R(fakeweb.FakeResponse):
        def __init__(self, *a):
            super().__init__(*a)
            self.headers = {"Content-Type": "text/plain"}
    body = NAVALL_REAL + "\n" * 2000
    class S(fakeweb.FakeSession):
        def get(self, url, timeout=None, headers=None):
            r = R(200, body); r.content = body.encode("utf-8"); return r
    monkeypatch.setattr(net, "session", lambda: S(None))
    f = net.fetch("https://x.test/NAVAll.txt", "t", 0, False, cache_key="utf8test")
    assert "Children\u2019s" in f.text and "\u00e2\u20ac" not in f.text


def test_live_excerpt_plan_option_resolution():
    """Real AMFI rows (1-Dec-2026): blank Plan/Option resolved from same-date mfnav.in names; IDCW variants recognised."""
    import os
    raw = open(os.path.join(os.path.dirname(__file__), "fixtures", "live_navall_largecap_excerpt_2026-11-30.txt"), encoding="utf-8").read()
    rows = amfi.parse(raw)
    assert {r["category"] for r in rows} == {"Large Cap Fund"} and {r["group"] for r in rows} == {"Equity"}
    by = {r["code"]: r for r in rows}
    assert by["114457"]["option"] == "IDCW" and by["108403"]["option"] == "IDCW" and by["140810"]["option"] == "IDCW"
    assert by["118633"]["option"] == "Bonus" and by["138312"]["option"] == "Growth" and by["113221"]["option"] == "Growth"
    assert by["152354"]["plan"] == "Unspecified"
    d = amfi.Directory(rows + [dict(rows[5], code=str(900000 + i)) for i in range(5)], "t", False, date(2026, 12, 1))
    assert "108467" not in d.by_code and "106238" not in d.by_code      # 2020-dated rows rejected as stale
    # names exactly as mfnav.in published them on 30-Nov-2026
    n = d.resolve({"152354": "Motilal Oswal Large Cap Direct Plan Growth", "152351": "Motilal Oswal Large Cap Direct Plan IDCW",
                   "152352": "Motilal Oswal Large Cap Regular Plan Growth", "119527": "Aditya Birla Sun Life Large Cap Fund-DIRECT - IDCW",
                   "111935": "Edelweiss Large Cap Fund -Plan B - Growth option"}, "mfnav.in scheme name")
    assert n == 4
    assert (d.by_code["152354"]["plan"], d.by_code["152354"]["option"]) == ("Direct", "Growth")
    assert (d.by_code["152352"]["plan"], d.by_code["152352"]["option"]) == ("Regular", "Growth")
    assert (d.by_code["119527"]["plan"], d.by_code["119527"]["option"]) == ("Direct", "IDCW")
    assert d.by_code["111935"]["plan"] == "Unspecified" and d.by_code["111935"]["option"] == "Growth"   # legacy 'Plan B' stays unspecified
    regular_growth = {r["code"] for r in d.select(plan="Regular", option="Growth")}
    assert {"103174", "152352", "114458", "106235", "112277", "113221"} <= regular_growth
    assert "152354" not in regular_growth


def test_regular_plan_metadata_from_direct_sibling(world):
    d = amfi.load_directory(force=True)
    ds = universe.build(d, d.select(groups=["Equity"], plan="Regular", option="Growth")[:4], "t3")
    m = ds.rows[0]["meta"]
    assert m["fund_manager"].startswith("Manager") and m["expense_ratio"] is None and "Direct plan" in m["meta_source"]


def test_daily_job_writes_reports(world):
    from ti import daily
    config.save_settings({"stock_watchlist": [], "daily_universes": [{"group": "Equity", "plan": "Regular", "option": "Growth"}]})
    res = daily.run()
    assert res["universes"] and not res["errors"], res["errors"]
    out = config.REPORTS / res["nav_date"]
    assert (out / "Equity_Regular_Growth.xlsx").stat().st_size > 10000 and (out / "Equity_Regular_Growth.pdf").exists()


def test_excel_robust_to_empty_and_duplicate_columns():
    x = reports.to_excel({"A": pd.DataFrame([[1, None]], columns=["a", "a"]), "B": pd.DataFrame({"x": []})})
    assert x[:2] == b"PK"


def test_live_multi_fund_verification_vs_kuvera():
    """Live NAVs (MFAPI) for 5 funds across Large/Flexi/Mid/Small cap on NAV date 1-Dec-2026, compared with Kuvera's
    independently published returns for the same date: every 1W/1Y/3Y/5Y figure must agree within 0.001 pp."""
    import json, os
    j = json.load(open(os.path.join(os.path.dirname(__file__), "fixtures", "live_verification_2026-12-01.json")))
    def p(s):
        return {dt.datetime.strptime(x.split("=")[0], "%d-%m-%Y").date(): float(x.split("=")[1]) for x in s.split(",")}
    n = 0
    for code, f in j["funds"].items():
        if f.get("skip_here"):
            continue
        st = metrics.NavStore()
        pts = p(f["navs"]); pts.update(p(f["end"]))
        st.add("MFAPI", pts)
        out = metrics.point_returns(st, date(2026, 12, 1), ["1W", "1Y", "3Y", "5Y"], s={**config.DEFAULTS})
        for per, ref in f["kuvera"].items():
            assert out[per]["return_pct"] == pytest.approx(ref, abs=0.001), (code, per)
            assert metrics.independent_check(st.series(), date(2026, 12, 1), out[per])
            n += 1
    assert n == 20


def test_swp_and_new_periods():
    idx = pd.bdate_range("2014-01-01", "2026-11-30")
    flat = pd.Series(10.0, idx)
    r = portfolio.simulate_swp(flat, 100000, 10000, date(2025, 1, 1), date(2026, 11, 30))
    assert r["exhausted_on"] is not None and r["withdrawn"] == pytest.approx(100000)
    st = metrics.NavStore()
    st.add("AMFI", {date(2016, 11, 30): 50.0, date(2026, 11, 27): 99.0, date(2026, 11, 30): 100.0})
    out = metrics.point_returns(st, date(2026, 11, 30), ["1D", "10Y"], s={**config.DEFAULTS})
    assert out["1D"]["start_date"] == date(2026, 11, 27) and out["1D"]["return_pct"] == pytest.approx(100 / 99 * 100 - 100)
    assert out["10Y"]["return_pct"] == pytest.approx((2 ** 0.1 - 1) * 100)


def test_why_not_in_results_explainer(world):
    from ti import explain
    d = amfi.load_directory(force=True)
    ds = universe.build(d, d.select(groups=["Equity"], plan="Direct", option="Growth"), "why-test", analytics=False)
    conf = ds.by_code()[world.conflict_code]
    other = next(r for r in ds.rows if r["category"] != conf["category"])
    regular = next(r for r in d.rows if r["plan"] == "Regular" and r["option"] == "Growth" and r["group"] == "Equity")
    allowed = universe.strict_categories(ds, ["1Y"], research.LEVELS["Verified only"] if "Verified only" in research.LEVELS else next(iter(research.LEVELS.values())))
    lv = next(iter(research.LEVELS))
    df = explain.explain([other["name"], regular["name"] + " - Regular Plan", "zzqx nonexistent", conf["name"]],
                         ds, d, ["1Y"], [], 100, 0, True, True, lv, allowed)
    v = list(df["Verdict"])
    assert v[0].startswith(("✅", "⚠️", "❌ Category", "❌ Missing"))  # every rule evaluated without error
    assert v[2] == "❌ Not found"
    assert v[3].startswith("❌ Missing")  # conflict 1Y is not verified -> explained, never silently dropped
    assert "Conflict" in df["Reasons"][3]
