# =====================================================
# brand.py — โลโก้ของเว็บ (ไฟล์อยู่ static/brand/)
#   ฝังเป็น data URI ในหน้า (ไม่ต้องตั้งค่าเสิร์ฟไฟล์ static) แล้วแคชไว้
#   logo(kind)  : kind = "logo" (ไอคอน+ชื่อ) หรือ "icon" (ไอคอนอย่างเดียว)
#   tone="white" สำหรับพื้นเข้ม, "dark" สำหรับพื้นสว่าง, None = เลือกตามธีมปัจจุบัน
# =====================================================
import base64
import os
from functools import lru_cache

import streamlit as st

DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "brand")
NAME = "Meridian Equity Research"
SHORT = "Meridian"
SUB = "Equity Research"


@lru_cache(maxsize=None)
def _uri(file):
    with open(os.path.join(DIR, file), "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode()


def src(kind="logo", tone=None):
    if tone is None:
        tone = "white" if st.session_state.get("theme", "dark") == "dark" else "dark"
    return _uri(f"{kind}-{tone}.png")


def img(kind="logo", tone=None, cls="", alt=NAME):
    return f'<img class="{cls}" src="{src(kind, tone)}" alt="{alt}">'


def favicon():
    return os.path.join(DIR, "favicon.png")
