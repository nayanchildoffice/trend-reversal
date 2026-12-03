"""Trend Intelligence V17 - Mutual Fund, Stock & ETF research screener."""
import streamlit as st

st.set_page_config(page_title="Trend Intelligence V17", page_icon="📈", layout="wide", initial_sidebar_state="expanded")

from ti import config, research  # noqa: E402
from ui import pages_admin, pages_dist, pages_help, pages_mf, pages_stocks  # noqa: E402
from ui.common import directory, load_dataset, status_badge  # noqa: E402

st.markdown("""<style>
.block-container{padding-top:1.2rem;padding-bottom:2rem}
/* KPI cards */
[data-testid="stMetric"]{background:var(--secondary-background-color,#F3F6FB);border:1px solid rgba(100,116,139,.18);
  border-radius:12px;padding:12px 14px;box-shadow:0 1px 2px rgba(15,23,42,.04)}
[data-testid="stMetricLabel"] p{font-size:.78rem;text-transform:uppercase;letter-spacing:.04em;opacity:.75}
/* page titles */
h1{font-weight:700 !important;letter-spacing:-.01em}
/* tables */
[data-testid="stDataFrame"]{border-radius:10px}
/* brand header */
.ti-brand{background:linear-gradient(90deg,#0F1E3D 0%,#1D4ED8 100%);color:#fff;border-radius:12px;padding:14px 18px;margin-bottom:14px}
.ti-brand b{font-size:1.15rem}.ti-brand span{opacity:.85;font-size:.85rem}
.ti-badge{display:inline-block;padding:2px 8px;border-radius:999px;font-size:.75rem;font-weight:600}
.ti-ok{background:#DCFCE7;color:#166534}.ti-warn{background:#FEF3C7;color:#92400E}.ti-bad{background:#FEE2E2;color:#991B1B}
</style>""", unsafe_allow_html=True)


def sidebar():
    with st.sidebar:
        st.markdown(f"### 📈 Trend Intelligence `v{config.VERSION}`")
        d = directory()
        if d is None and st.session_state.get("manual_dir") is not None:
            d = st.session_state["manual_dir"]
        if d is None:
            st.error("Scheme directory unavailable: " + st.session_state.get("dir_error", ""))
            if st.button("Retry connection"):
                directory(force=True)
                st.rerun()
            up = st.file_uploader("Backup: import official AMFI NAVAll.txt downloaded manually", type=["txt"], key="manual_navall")
            if up is not None:
                from ti import amfi
                try:
                    st.session_state["manual_dir"] = amfi.Directory(amfi.parse(up.getvalue().decode("utf-8-sig", errors="replace")),
                                                                    "User-imported AMFI NAVAll.txt (provenance not authenticated)", False)
                    st.rerun()
                except Exception as exc:  # noqa: BLE001
                    st.error(f"Import failed: {exc}")
            return
        badge = "🟠 OFFLINE CACHE" if d.from_stale_cache else "🟢"
        st.caption(f"{badge} {d.source}\n\nLatest NAV date **{d.common_date}** · {len(d.rows):,} active schemes")
        with st.form("universe"):
            groups = st.multiselect("Asset group", d.groups(), default=["Equity"] if "Equity" in d.groups() else [])
            cats = st.multiselect("Categories (empty = all in group)", [c for g in (groups or d.groups()) for c in d.categories(g)])
            plan = st.radio("Plan", ["Regular", "Direct", "Any"], horizontal=True, help="Use Any for ETFs (no plans).")
            option = st.radio("Option", ["Growth", "IDCW", "Any"], horizontal=True)
            c1, c2 = st.columns(2)
            go_ = c1.form_submit_button("Load / refresh research", type="primary")
            force = c2.form_submit_button("Force re-download")
        if go_ or force:
            if force:
                directory(force=True)
                d = directory()
            st.session_state["universe_args"] = (groups, cats, plan, option)
            load_dataset(d, groups, cats, plan, option, force=force)
        elif st.session_state.pop("auto_reload", False) and st.session_state.get("universe_args"):
            st.toast(f"New NAV date {d.common_date} published - refreshing research", icon="🔄")
            load_dataset(d, *st.session_state["universe_args"])
        elif "ds" not in st.session_state and not st.session_state.get("auto_done"):
            st.session_state["auto_done"] = True
            st.session_state["universe_args"] = (["Equity"], [], "Regular", "Growth")
            load_dataset(d, ["Equity"], [], "Regular", "Growth")
        st.selectbox("Verification level used for ranking", list(research.LEVELS), key="level",
                     help="Verified = AMFI official NAV agrees with at least one independent mirror on both dates.")
        ds = st.session_state.get("ds")
        if ds is not None:
            st.caption(status_badge(ds))
            st.caption(f"Universe: {ds.universe_label}")
            if ds.end != d.common_date:
                st.warning(f"Newer NAV date {d.common_date} available - press Load / refresh.")
        st.caption("Research tool for AMFI-registered distributors. Not investment advice. Mutual fund investments are subject to market risks.")


@st.fragment(run_every="30m")
def date_watch():
    """While the app is open: re-check AMFI every 30 minutes and reload when a newer NAV date is published."""
    if st.session_state.get("watch_started") is None:
        st.session_state["watch_started"] = True
        return
    ds = st.session_state.get("ds")
    d = directory(force=True)
    if d is not None and ds is not None and d.common_date > ds.end:
        st.session_state["auto_reload"] = True
        st.rerun(scope="app")


pages = {
    "Start": [st.Page(pages_help.help_page, title="User Guide", icon="📘", url_path="guide")],
    "Research": [st.Page(pages_mf.dashboard, title="Dashboard", icon="📊", default=True),
                 st.Page(pages_mf.screener, title="MF Trend Screener", icon="🔎", url_path="screener"),
                 st.Page(pages_mf.trends_page, title="Trends & Rotation", icon="📈", url_path="trends"),
                 st.Page(pages_mf.fund_research, title="Fund Research", icon="🧪", url_path="fund"),
                 st.Page(pages_mf.compare, title="Compare Schemes", icon="⚖️", url_path="compare"),
                 st.Page(pages_stocks.stocks_page, title="Stocks & ETFs", icon="💹", url_path="stocks")],
    "Planning & Tools": [st.Page(pages_dist.portfolio_page, title="Portfolio Review", icon="💼", url_path="portfolio"),
                    st.Page(pages_dist.sip_stp_page, title="SIP / STP Research", icon="🔁", url_path="sipstp"),
                    st.Page(pages_dist.alerts_page, title="Watchlist & Alerts", icon="🔔", url_path="alerts"),
                    st.Page(pages_dist.history_page, title="Daily History", icon="🗂", url_path="history"),
                    st.Page(pages_dist.backtest_page, title="Backtest", icon="🧮", url_path="backtest")],
    "System": [st.Page(pages_admin.health_page, title="Data Health & Sources", icon="🩺", url_path="health"),
               st.Page(pages_admin.feeds_page, title="Provider Feeds", icon="🔌", url_path="feeds"),
               st.Page(pages_admin.settings_page, title="Settings", icon="⚙️", url_path="settings")],
}
nav = st.navigation(pages, expanded=True)
sidebar()
date_watch()
nav.run()
