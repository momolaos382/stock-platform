# =====================================================
# econ.py — ปฏิทินเศรษฐกิจสหรัฐฯ ที่มีผลต่อตลาดหุ้นทั่วโลก
#   ประชุม Fed (FOMC) : วันจริงจากเว็บ federalreserve.gov (ประกาศดอกเบี้ย = วันสุดท้ายของการประชุม)
#   ตัวเลขจ้างงาน (Non-Farm Payrolls) : ประมาณ "วันศุกร์แรกของเดือน" ตามธรรมเนียมของ BLS
#     (เว็บ BLS ไม่อนุญาตให้โปรแกรมดึงตาราง → แสดงเป็นวันที่โดยประมาณ พร้อมลิงก์ตารางทางการ)
# =====================================================
import re
from datetime import date, timedelta

import requests
import streamlit as st

FED_URL = "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"
BLS_URL = "https://www.bls.gov/schedule/news_release/"
_MONTHS = {m: i for i, m in enumerate(("January", "February", "March", "April", "May", "June", "July", "August",
                                       "September", "October", "November", "December"), 1)}


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def fomc_dates() -> list:
    """วันประกาศผลประชุม FOMC (date) เรียงตามเวลา — ดึงไม่ได้ → []"""
    try:
        html = requests.get(FED_URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=12).text
    except Exception:
        return []
    out = []
    for m in re.finditer(r"(\d{4}) FOMC Meetings", html):
        year = int(m.group(1))
        nxt = html.find("FOMC Meetings", m.end())
        seg = html[m.start(): nxt if nxt > 0 else None]
        months = re.findall(r"fomc-meeting__month[^>]*>\s*(?:<strong>)?\s*([A-Za-z/]+)", seg)
        days = re.findall(r"fomc-meeting__date[^>]*>\s*([^<]+)<", seg)
        for mon, d in zip(months, days):
            mon = mon.split("/")[-1]                       # "April/May" → วันสุดท้ายอยู่เดือนหลัง
            nums = re.findall(r"\d+", d)
            if mon in _MONTHS and nums:
                try:
                    out.append(date(year, _MONTHS[mon], int(nums[-1])))
                except ValueError:
                    pass
    return sorted(set(out))


def _first_friday(y, m):
    d = date(y, m, 1)
    f = d + timedelta(days=(4 - d.weekday()) % 7)
    return f + timedelta(days=7) if (m, f.day) == (1, 1) else f   # 1 ม.ค. เป็นวันหยุด → เลื่อนไปศุกร์ถัดไป


def upcoming(today: date = None, n: int = 4) -> list:
    """เหตุการณ์ที่กำลังจะมาถึง: [{"key", "date", "days", "approx", "url"}]"""
    today = today or date.today()
    ev = [{"key": "fomc", "date": d, "approx": False, "url": FED_URL} for d in fomc_dates() if d >= today][:2]
    y, m = today.year, today.month
    for _ in range(3):
        f = _first_friday(y, m)
        if f >= today:
            ev.append({"key": "nfp", "date": f, "approx": True, "url": BLS_URL + "empsit.htm"})
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    ev = sorted(ev, key=lambda e: e["date"])[:n]
    for e in ev:
        e["days"] = (e["date"] - today).days
    return ev


# ---------- ข้อมูลประกอบ (ใช้ในหน้าต่างรายละเอียดเมื่อกดเหตุการณ์) ----------
#   ดอกเบี้ยนโยบาย : NY Fed Markets API (ทางการ ฟรี ไม่ต้องใช้คีย์) — ช่วงเป้าหมาย + EFFR รายวัน
#   ตลาดแรงงาน/เงินเฟ้อ : BLS Public Data API v2 (ทางการ ฟรี จำกัด 25 ครั้ง/วัน → เก็บแคช 12 ชม.)
#   การคาดการณ์ของตลาด : เทียบผลตอบแทนตั๋วเงินคลัง 3 เดือน (^IRX) กับ EFFR — เป็นค่าประมาณ ไม่ใช่ CME FedWatch
NYFED_URL = "https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json"
BLS_API = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
BLS_SERIES = {"unrate": "LNS14000000", "payroll": "CES0000000001", "cpi": "CUUR0000SA0"}


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def fed_rates(start: str = "2024-01-01") -> list:
    """[(date, ล่าง, บน, EFFR)] เรียงจากเก่าไปใหม่ — ดึงไม่ได้ → []"""
    try:
        r = requests.get(NYFED_URL, params={"startDate": start, "endDate": date.today().isoformat()}, timeout=15)
        rows = r.json()["refRates"]
    except Exception:
        return []
    out = []
    for x in rows:
        try:
            out.append((date.fromisoformat(x["effectiveDate"]), float(x["targetRateFrom"]), float(x["targetRateTo"]),
                        float(x["percentRate"])))
        except (KeyError, TypeError, ValueError):
            pass
    return sorted(out)


@st.cache_data(ttl=12 * 3600, show_spinner=False)
def bls() -> dict:
    """{"unrate": [(date เดือน, ค่า)], "payroll": [...], "cpi": [...]} เรียงเก่า→ใหม่ — ดึงไม่ได้ → {}"""
    y = date.today().year
    try:
        r = requests.post(BLS_API, json={"seriesid": list(BLS_SERIES.values()), "startyear": str(y - 2),
                                         "endyear": str(y)}, timeout=20)
        series = r.json()["Results"]["series"]
    except Exception:
        return {}
    back = {v: k for k, v in BLS_SERIES.items()}
    out = {}
    for s in series:
        pts = []
        for d in s.get("data", []):
            if d.get("period", "").startswith("M") and d["period"] != "M13":
                try:
                    pts.append((date(int(d["year"]), int(d["period"][1:]), 1), float(d["value"])))
                except ValueError:
                    pass
        out[back.get(s["seriesID"], s["seriesID"])] = sorted(pts)
    return out


@st.cache_data(ttl=3600, show_spinner=False)
def tbill_3m():
    """ผลตอบแทนตั๋วเงินคลัง 3 เดือนล่าสุด (%) หรือ None"""
    try:
        import yfinance as yf
        s = yf.Ticker("^IRX").history(period="10d")["Close"].dropna()
        return float(s.iloc[-1]) if len(s) else None
    except Exception:
        return None


def fomc_history(n: int = 8) -> list:
    """ผลประชุมที่ผ่านมา: [{"date", "lo", "hi", "bp"}] ใหม่→เก่า (bp = เปลี่ยนกี่ basis point)"""
    rates = fed_rates()
    if not rates:
        return []
    out = []
    for d in fomc_dates():
        before = [r for r in rates if r[0] <= d]
        after = [r for r in rates if r[0] > d]
        if not before or not after:
            continue
        b, a = before[-1], after[0]
        out.append({"date": d, "lo": a[1], "hi": a[2], "bp": round((a[2] - b[2]) * 100)})
    return out[::-1][:n]


def market_lean():
    """การคาดการณ์ของตลาดแบบคร่าวๆ: "cut" / "hold" / "hike" + ส่วนต่าง (bp) หรือ None"""
    rates, bill = fed_rates(), tbill_3m()
    if not rates or bill is None:
        return None
    gap = round((bill - rates[-1][3]) * 100)
    return {"lean": "cut" if gap <= -20 else "hike" if gap >= 20 else "hold", "gap": gap, "bill": bill}


def payroll_changes(k: int = 12) -> list:
    """[(เดือน, เปลี่ยนแปลงพันตำแหน่ง, อัตราว่างงาน)] ล่าสุด k เดือน เก่า→ใหม่"""
    b = bls()
    pay, ur = b.get("payroll", []), dict(b.get("unrate", []))
    def consecutive(a, b):                           # เดือนติดกันเท่านั้น (บางเดือนไม่มีการเผยแพร่)
        return (b.year * 12 + b.month) - (a.year * 12 + a.month) == 1
    out = [(pay[i][0], pay[i][1] - pay[i - 1][1], ur.get(pay[i][0])) for i in range(1, len(pay))
           if consecutive(pay[i - 1][0], pay[i][0])]
    return out[-k:]


def cpi_yoy():
    """(เดือน, เงินเฟ้อเทียบปีก่อน %) ล่าสุด หรือ None"""
    c = dict(bls().get("cpi", []))
    if not c:
        return None
    for m in sorted(c, reverse=True):                # บางเดือนไม่มีการเผยแพร่ (เช่น ต.ค. 2025) → ใช้เดือนล่าสุดที่เทียบได้
        prev = c.get(date(m.year - 1, m.month, 1))
        if prev:
            return m, (c[m] / prev - 1) * 100
    return None


def full_calendar(today: date = None) -> list:
    """ปฏิทินเต็ม: FOMC ทั้งปีนี้+ปีหน้า และรายงานจ้างงาน 6 เดือนก่อน–12 เดือนข้างหน้า (เรียงตามวัน)"""
    today = today or date.today()
    ev = [{"key": "fomc", "date": d, "approx": False} for d in fomc_dates() if today.year <= d.year <= today.year + 1]
    y, m = (today.year - 1, today.month + 6) if today.month <= 6 else (today.year, today.month - 6)
    for _ in range(19):
        ev.append({"key": "nfp", "date": _first_friday(y, m), "approx": True,
                   "ref": date(y - 1, 12, 1) if m == 1 else date(y, m - 1, 1)})   # รายงานของเดือนก่อนหน้า
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    for e in ev:
        e["days"] = (e["date"] - today).days
    return sorted(ev, key=lambda e: e["date"])
