# =====================================================
# watch.py — รายการหุ้นที่ติดตาม (Watchlist) ของผู้ใช้แต่ละคน
#   เก็บใน prefs ของผู้ใช้ (ตาราง user_settings) → อยู่ครบแม้ออกจากระบบแล้วเข้าใหม่
#   button(sym) : ปุ่ม ☆ ติดตาม / ★ เลิกติดตาม (ใช้ในหน้าวิเคราะห์หุ้น)
#   get()       : รายการหุ้นที่ติดตาม (ใช้ในหน้าหลัก)
# =====================================================
import streamlit as st

from core import auth, tx

TEXT = {
    "add": {"lo": "ຕິດຕາມ", "en": "Watch"},
    "remove": {"lo": "ກຳລັງຕິດຕາມ", "en": "Watching"},
    "added": {"lo": "ເພີ່ມ {s} ໃນລາຍການຕິດຕາມແລ້ວ", "en": "Added {s} to your watchlist"},
    "removed": {"lo": "ເອົາ {s} ອອກຈາກລາຍການແລ້ວ", "en": "Removed {s} from your watchlist"},
}
T = tx.make(TEXT)
MAX = 30


def get() -> list:
    prof = st.session_state.get("profile") or {}
    return list((prof.get("prefs") or {}).get("watch", []))


def toggle(sym: str):
    user = st.session_state.get("user")
    if not user:
        return
    prefs = st.session_state.profile["prefs"]
    lst = list(prefs.get("watch", []))
    if sym in lst:
        lst.remove(sym)
        st.toast(T("removed", s=sym))
    else:
        lst = ([sym] + lst)[:MAX]
        st.toast(T("added", s=sym))
    prefs["watch"] = lst
    auth.save_prefs(user["id"], prefs)


def button(sym: str, key: str):
    on = sym in get()
    st.button(f":material/{'star' if on else 'star_outline'}: {T('remove' if on else 'add')}", key=key,
              on_click=toggle, args=(sym,), type="primary" if on else "secondary")
