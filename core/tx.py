# =====================================================
# tx.py — ข้อความ 2 ภาษาเฉพาะหน้า (หน้าใหม่ๆ เก็บข้อความไว้ในไฟล์ของหน้าเอง ไม่ต้องไปแก้ i18n.py ก้อนใหญ่)
#   T = tx.make(TEXT)      TEXT = {"คีย์": {"lo": "...", "en": "..."}}
#   T("คีย์")  → ข้อความตามภาษาที่เลือกอยู่   T("คีย์", x=1) → เติมค่าใน {x}
# =====================================================
import streamlit as st


def make(text: dict):
    def T(key, **kw):
        s = text[key]["lo" if st.session_state.get("lang", "lo") == "lo" else "en"]
        return s.format(**kw) if kw else s
    return T
