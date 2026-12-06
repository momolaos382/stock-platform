# =====================================================
# sentiment.py — ดัชนี "ความกลัว / ความโลภ" ของตลาด (0 = กลัวสุด, 100 = โลภสุด)
#   สหรัฐฯ : ดึงจาก CNN Fear & Greed Index (ข้อมูลฟรี อัปเดตทุกวันทำการ)
#   ลาว / ไทย : ไม่มีดัชนีแบบนี้ให้ดึง → คำนวณเองจากราคาดัชนี 3 ปัจจัย (เปิดเผยวิธีคิดบนหน้าเว็บ)
#       1) โมเมนตัม   : ราคาเทียบเส้นค่าเฉลี่ย 125 วัน   (-10% → 0, +10% → 100)
#       2) ความแรง    : ผลตอบแทน 1 เดือน เทียบกับทุกช่วง 1 เดือนใน 3 ปีที่ผ่านมา (เปอร์เซ็นไทล์)
#       3) ความผันผวน : ความผันผวน 20 วัน เทียบค่าเฉลี่ย 1 ปี (ผันผวนน้อย = โลภ, มาก = กลัว)
# =====================================================
import numpy as np
import pandas as pd
import requests
import streamlit as st

CNN_URL = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"
# CNN ปฏิเสธคำขอที่ไม่มี User-Agent แบบเบราว์เซอร์ — ใช้ชื่อทั่วไป ไม่ส่งข้อมูลผู้ใช้
_HEAD = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
         "Accept": "application/json", "Referer": "https://edition.cnn.com/"}

# ช่วงคะแนนแบบเดียวกับ CNN
BANDS = ((25, "xfear"), (45, "fear"), (55, "neutral"), (75, "greed"), (101, "xgreed"))


def band(score: float) -> str:
    return next(k for hi, k in BANDS if score < hi)


@st.cache_data(ttl=3600, show_spinner=False)
def cnn():
    """{"score", "prev": {"1d","1w","1m","1y"}, "date"} หรือ None ถ้าดึงไม่ได้"""
    try:
        r = requests.get(CNN_URL, headers=_HEAD, timeout=12)
        r.raise_for_status()
        fg = r.json()["fear_and_greed"]
        return {"score": float(fg["score"]), "date": str(fg.get("timestamp", ""))[:10],
                "prev": {"1d": fg.get("previous_close"), "1w": fg.get("previous_1_week"),
                         "1m": fg.get("previous_1_month"), "1y": fg.get("previous_1_year")}}
    except Exception:
        return None


def _clip(v):
    return float(np.clip(v, 0, 100))


def _score_at(s: pd.Series) -> dict:
    """คะแนนจากราคาดัชนีจนถึงวันสุดท้ายของ s"""
    mom = _clip((s.iloc[-1] / s.tail(125).mean() - 1) * 500 + 50)
    r21 = s.pct_change(21).dropna().tail(756)
    strength = _clip((r21 < r21.iloc[-1]).mean() * 100) if len(r21) > 30 else 50.0
    ret = s.pct_change().dropna()
    v20, v1y = ret.tail(20).std(), ret.tail(252).std()
    vol = _clip(50 - (v20 / v1y - 1) * 60) if v1y and v1y > 0 else 50.0
    return {"score": (mom + strength + vol) / 3, "parts": {"mom": mom, "strength": strength, "vol": vol}}


def own(series):
    """ดัชนีความรู้สึกที่คำนวณเองจากราคาดัชนี (ใช้กับ LSX / SET)"""
    if series is None:
        return None
    s = series.dropna()
    s = s[s > 0]
    if len(s) < 160:
        return None
    now = _score_at(s)
    prev = {k: _score_at(s.iloc[:-n])["score"] for k, n in (("1d", 1), ("1w", 5), ("1m", 21), ("1y", 252)) if len(s) - n >= 160}
    return {"score": now["score"], "parts": now["parts"], "prev": prev, "date": s.index[-1].strftime("%Y-%m-%d")}
