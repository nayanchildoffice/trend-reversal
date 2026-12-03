"""Interface tests: runs the real Streamlit app (AppTest) against the fake web; every page must render without exceptions."""
import datetime as dt
import fakeweb
import pytest
from streamlit.testing.v1 import AppTest
from ti import config

PAGES = ["", "screener", "trends", "fund", "compare", "stocks", "portfolio", "sipstp", "alerts", "history", "backtest", "health", "feeds", "settings"]


@pytest.fixture(scope="module")
def app():
    config.today_ist = lambda: fakeweb.END + dt.timedelta(days=1)
    fakeweb.install(fakeweb.World())
    from ti import net
    net.clear_cache()
    for p in config.DATA.glob("dataset_*.pkl"):
        p.unlink()
    at = AppTest.from_file("../app.py", default_timeout=240)
    at.run()
    return at


def test_first_open_autoloads(app):
    assert not app.exception, app.exception
    assert "ds" in app.session_state
    assert len(app.session_state["ds"].rows) == 48


def page(name):
    at = AppTest.from_file("page_driver.py", default_timeout=240)
    at.session_state["page"] = name
    at.run()
    return at


@pytest.mark.parametrize("name", list(__import__("page_driver_names").NAMES))
def test_page_renders(app, name):
    at = page(name)
    assert not at.exception, f"{name}: {at.exception}"


def test_screener_results(app):
    at = page("screener")
    assert not at.exception
    assert any("matches" in m.value for m in at.markdown)
    at.radio(key="scr_mode").set_value("Strong only").run()
    assert not at.exception
    assert any("matches" in m.value for m in at.markdown)
    at.radio(key="scr_mode").set_value("Strong + Weak (reversal)").run()
    at.multiselect(key="scr_good").set_value(["1M", "1Y"]).run()
    assert any("cannot be both strong and weak" in e.value for e in at.error)


def test_fund_research_detail(app):
    at = page("fund")
    sb = at.selectbox(key="fr_pick")
    sb.set_value(sb.options[0]).run()
    assert not at.exception
    assert len(at.metric) >= 6


def test_compare_two(app):
    at = page("compare")
    ms = at.multiselect(key="cmp_pick")
    ms.set_value(ms.options[:3]).run()
    assert not at.exception


def test_sip(app):
    at = page("sipstp")
    ms = at.multiselect(key="sip_pick")
    ms.set_value(ms.options[:2]).run()
    assert not at.exception
    assert len(at.dataframe) >= 1


def test_backtest_runs(app):
    at = page("backtest")
    at.button[0].click().run()
    assert not at.exception


def test_screener_preset_applies(app):
    at = page("screener")
    at.selectbox(key="scr_strategy").set_value("★ Strong Turnaround").run()
    at.button[0].click().run()
    assert not at.exception
    assert at.session_state["scr_good"] == ["1M", "3M", "6M"]


def test_screener_why_not_explainer(app):
    at = page("screener")
    at.text_area(key="why_names").set_value("Some Large Cap Fund\nzzqx nonexistent").run()
    assert not at.exception, at.exception
    exp = [d.value for d in at.dataframe if "Verdict" in d.value.columns]
    assert exp and list(exp[0]["Your input"]) == ["Some Large Cap Fund", "zzqx nonexistent"]
    assert exp[0]["Verdict"].iloc[1] == "❌ Not found"


def test_dashboard_signal_click_shows_list(app):
    at = page("dashboard")
    btn = next(b for b in at.button if b.key and b.key.startswith("sig_") and not b.disabled)
    btn.click().run()
    assert not at.exception, at.exception
    tables = [d.value for d in at.dataframe if hasattr(d.value, "columns") and "Why (category percentiles)" in d.value.columns]
    if not tables:  # styler
        tables = [d.value.data for d in at.dataframe if hasattr(d.value, "data") and "Why (category percentiles)" in d.value.data.columns]
    assert tables and len(tables[0]) > 0
    at.button(key="sig_close").click().run()
    assert not at.exception and "dash_signal" not in at.session_state
