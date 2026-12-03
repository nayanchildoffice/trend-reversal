import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import streamlit as st
from ui import pages_admin, pages_dist, pages_help, pages_mf, pages_stocks
from ui.common import directory, load_dataset
FUNCS = {"guide": pages_help.help_page, "dashboard": pages_mf.dashboard, "screener": pages_mf.screener, "trends": pages_mf.trends_page, "fund": pages_mf.fund_research,
         "compare": pages_mf.compare, "stocks": pages_stocks.stocks_page, "portfolio": pages_dist.portfolio_page, "sipstp": pages_dist.sip_stp_page,
         "alerts": pages_dist.alerts_page, "history": pages_dist.history_page, "backtest": pages_dist.backtest_page,
         "health": pages_admin.health_page, "feeds": pages_admin.feeds_page, "settings": pages_admin.settings_page}
d = directory()
if "ds" not in st.session_state:
    load_dataset(d, ["Equity"], [], "Regular", "Growth")
FUNCS[st.session_state.get("page", "dashboard")]()
