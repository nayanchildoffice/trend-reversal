"""Deterministic fake web serving the real AMFI / MFAPI / mfnav.in / Kuvera payload formats (verified live 1-Dec-2026)
from synthetic NAV paths, with injected faults. Used only by tests - never by the application."""
from __future__ import annotations

import json
import math
import random
import re
from datetime import date, datetime, timedelta
from urllib.parse import parse_qs, urlparse

END = date(2026, 11, 30)
CATS = [("Equity Scheme", "Large Cap Fund"), ("Equity Scheme", "Mid Cap Fund"), ("Equity Scheme", "Small Cap Fund"),
        ("Equity Scheme", "Flexi Cap Fund"), ("Debt Scheme", "Liquid Fund")]


def isin_with_check(body11: str) -> str:
    """Append a valid ISO 6166 check digit so test ISINs pass the same validation as real ones."""
    digits = "".join(str(int(c, 36)) for c in body11)
    total, dbl = 0, True
    for ch in reversed(digits):
        d = int(ch) * 2 if dbl else int(ch)
        total += d // 10 + d % 10
        dbl = not dbl
    return body11 + str((10 - total % 10) % 10)


def business_days(start, end):
    d = start
    while d <= end:
        if d.weekday() < 5 and not (d.month == 10 and d.day == 2):  # weekends + Gandhi Jayanti holiday
            yield d
        d += timedelta(days=1)


def _isin(base11):
    digits = "".join(str(int(c, 36)) for c in base11)
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch) * (2 if i % 2 == 0 else 1)
        total += d - 9 if d > 9 else d
    return base11 + str((10 - total % 10) % 10)


class World:
    def __init__(self, seed=7, per_cat=12):
        rnd = random.Random(seed)
        self.schemes = []
        code = 200000
        days = list(business_days(date(2019, 1, 1), END))
        for gi, (grp, cat) in enumerate(CATS):
            for k in range(per_cat):
                for plan in ("Regular", "Direct"):
                    code += 1
                    young = (k == per_cat - 1)  # newest scheme: ~2 years history
                    start_i = days.index(next(d for d in days if d >= date(2024, 11, 1))) if young else 0
                    drift = (0.00025 if grp == "Debt Scheme" else 0.0004 + 0.00004 * (k - per_cat / 2)) + (0.00002 if plan == "Direct" else 0)
                    vol = 0.0003 if grp == "Debt Scheme" else 0.009 + 0.001 * gi
                    nav = 10 + rnd.random() * 90
                    path = {}
                    # regime switch: some funds weak long-term but strong recently (reversal candidates)
                    for i, d in enumerate(days[start_i:]):
                        mu = drift
                        if k % 4 == 0 and grp == "Equity Scheme":
                            mu = -0.0002 if d < date(2026, 7, 1) else 0.0025
                        nav *= math.exp(mu + vol * rnd.gauss(0, 1))
                        path[d] = round(nav, 4)
                    isin = _isin(f"INF{code:06d}{plan[0]}0")
                    self.schemes.append(dict(code=str(code), name=f"Demo {cat.replace(' Fund', '')} Fund {k + 1}", plan=plan,
                                             group=grp, cat=cat, amc=f"Demo AMC {k % 3 + 1} Mutual Fund", isin=isin, path=path))
        bench, nav = {}, 100.0
        for d in days:
            nav *= math.exp(0.0004 + 0.009 * rnd.gauss(0, 1))
            bench[d] = round(nav, 4)
        self.schemes.append(dict(code="120716", name="UTI Nifty 50 Index Fund", plan="Direct", group="Other Scheme",
                                 cat="Index Funds", amc="UTI Mutual Fund", isin="INF789F01XA0", path=bench))
        # Faults
        self.by_code = {s["code"]: s for s in self.schemes}
        self.stale_code = self.schemes[3]["code"]          # AMFI latest NAV is 20 days old -> rejected
        self.conflict_code = self.schemes[5]["code"]       # MFAPI differs from AMFI on 1Y anchor date
        self.missing_mfnav_day = date(2026, 5, 29)         # mfnav lacks this day (date mismatch response)
        self.requests = []

    # ---------------------------------------------------------- payload builders
    def navall(self):
        lines = ["Scheme Code;ISIN Div Payout/ ISIN Growth;ISIN Div Reinvestment;Scheme Name;Plan;Option;Net Asset Value;Date", " "]
        for grp, cat in CATS + [("Other Scheme", "Index Funds")]:
            lines += [f"Open Ended Schemes({grp} - {cat})", " "]
            for amc in sorted({s["amc"] for s in self.schemes}):
                lines += [amc, " "]
                for s in self.schemes:
                    if s["cat"] != cat or s["amc"] != amc:
                        continue
                    d = END if s["code"] != self.stale_code else END - timedelta(days=20)
                    d = max(x for x in s["path"] if x <= d)
                    lines.append(f"{s['code']};{s['isin']};-;{s['name']};{s['plan']} Plan;Growth Option;{s['path'][d]:.4f};{d:%d-%b-%Y}")
                    lines.append(f"{int(s['code']) + 900000};-;{s['isin'][:-1]}Z;{s['name']};{s['plan']} Plan;IDCW Option;{s['path'][d] * 0.8:.4f};{d:%d-%b-%Y}")
                lines.append(" ")
        # padding block so the file passes the size validation like the real 1.5 MB file
        lines += ["Open Ended Schemes(Other Scheme - Index Funds)", " ", "UTI Mutual Fund"]
        for i in range(1100):
            lines.append(f"{700000 + i};INF7{i:08d};-;Filler Index Fund {i};Direct Plan;Growth Option;{10 + i % 50}.1234;{END:%d-%b-%Y}")
        return "\n".join(lines)

    def history(self, a: date, b: date):
        lines = ["---", "Scheme Code;NAV Name;Plan;Option;ISIN Div Payout/ISIN Growth;ISIN Div Reinvestment;Net Asset Value;Date", "", ""]
        for grp, cat in CATS + [("Other Scheme", "Index Funds")]:
            lines += [f"Open Ended Schemes ( {grp} - {cat} )", "", ""]
            for s in self.schemes:
                if s["cat"] != cat:
                    continue
                for d, v in s["path"].items():
                    if a <= d <= b:
                        lines.append(f"{s['code']};{s['name']}-{s['plan']} Growth;{s['plan']} Plan;GROWTH;{s['isin']};;{v};{d:%d-%b-%Y}")
        lines += [f"{700000 + i};Filler {i};Direct Plan;GROWTH;INF7{i:08d};;10.5;{b:%d-%b-%Y}" for i in range(200)]
        return "\n".join(lines)

    def mfapi(self, code):
        s = self.by_code.get(code)
        if not s:
            return None
        data = []
        one_year = max(d for d in s["path"] if d <= date(2025, 11, 30))
        for d in sorted(s["path"], reverse=True):
            v = s["path"][d]
            if code == self.conflict_code and d == one_year:
                v = v * 1.01
            data.append({"date": d.strftime("%d-%m-%Y"), "nav": f"{v:.5f}"})
        meta = {"fund_house": s["amc"], "scheme_type": "Open Ended Schemes", "scheme_category": f"{s['group']} - {s['cat']}",
                "scheme_code": int(code), "scheme_name": f"{s['name']} - {s['plan']} Plan - Growth", "isin_growth": s["isin"],
                "isin_div_reinvestment": None}
        return {"meta": meta, "data": data, "status": "SUCCESS"}

    def mfnav(self, day: date, page: int, size: int):
        if day == self.missing_mfnav_day or day.weekday() >= 5:
            prev = day - timedelta(days=1)
            return {"nav_date": prev.isoformat(), "data": [], "total": 0, "page": page, "page_size": size}
        rows = []
        for s in self.schemes:
            if day in s["path"]:
                rows.append({"scheme_code": int(s["code"]), "scheme_name": f"{s['name']} - {s['plan']} Growth", "fund_house": s["amc"],
                             "isin": s["isin"], "category": s["group"], "sub_category": s["cat"], "nav": s["path"][day], "day_change_pct": 0.1})
        chunk = rows[(page - 1) * size: page * size]
        return {"nav_date": day.isoformat(), "data": chunk, "total": len(rows), "page": page, "page_size": size}

    def kuvera(self, isin):
        s = next((x for x in self.schemes if x["isin"] == isin), None)
        if not s or s["plan"] != "Direct":   # Kuvera lists Direct plans only (verified live: Regular ISIN -> 404)
            return None
        k = int(s["code"]) % 7
        return [{"ISIN": isin, "name": s["name"], "expense_ratio": f"{0.4 + k * 0.2 if s['plan'] == 'Regular' else 0.2 + k * 0.1:.2f}",
                 "expense_ratio_date": "2026-10-31", "aum": 1000 + 37 * k, "fund_manager": f"Manager {k}", "crisil_rating": "Very High Risk",
                 "start_date": min(s["path"]).isoformat(), "returns": {"date": END.isoformat(), "week_1": 0.1, "year_1": None, "year_3": None},
                 "nav": {"nav": s["path"][END], "date": END.isoformat()}}]


class FakeResponse:
    def __init__(self, status, text):
        self.status_code, self.text, self.encoding = status, text, "utf-8"
        self.headers = {"Content-Type": "text/plain; charset=utf-8"}

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests
            raise requests.HTTPError(f"{self.status_code} error")

    def json(self):
        return json.loads(self.text)


class FakeSession:
    def __init__(self, world: World, offline=False):
        self.w, self.offline, self.headers = world, offline, {}

    def get(self, url, timeout=None, headers=None):
        self.w.requests.append(url)
        if self.offline:
            import requests
            raise requests.ConnectionError("offline (test)")
        u = urlparse(url)
        q = parse_qs(u.query)
        if u.path.endswith("NAVAll.txt"):
            return FakeResponse(200, self.w.navall())
        if "DownloadNAVHistoryReport" in u.path:
            a = datetime.strptime(q["frmdt"][0], "%d-%b-%Y").date()
            b = datetime.strptime(q["todt"][0], "%d-%b-%Y").date()
            return FakeResponse(200, self.w.history(a, b))
        if u.netloc == "api.mfapi.in":
            j = self.w.mfapi(u.path.rsplit("/", 1)[-1])
            return FakeResponse(200, json.dumps(j)) if j else FakeResponse(200, json.dumps({"meta": {}, "data": [], "status": "SUCCESS"}))
        if u.netloc == "mfnav.in":
            day = date.fromisoformat(u.path.rsplit("/", 1)[-1])
            return FakeResponse(200, json.dumps(self.w.mfnav(day, int(q["page"][0]), int(q["page_size"][0]))))
        if u.netloc == "mf.captnemo.in":
            j = self.w.kuvera(u.path.rsplit("/", 1)[-1])
            return FakeResponse(200, json.dumps(j)) if j else FakeResponse(404, "not found")
        return FakeResponse(404, "unknown")


def install(world: World, offline=False):
    from ti import net
    fake = FakeSession(world, offline)
    net._local.s = fake
    net.session = lambda: fake  # type: ignore
    return fake
