# =====================================================
# settings.py — หน้าต่าง "ตั้งค่า" (เปิดจากปุ่มฟันเฟืองในเมนูด้านข้าง)
#   เมนูซ้าย 3 หมวด:
#     บัญชี         รูปโปรไฟล์, ชื่อที่แสดง, เปลี่ยนรหัสผ่าน, ออกจากระบบ
#     การแสดงผล     ธีม (มืด/สว่าง), ภาษา, รูปแบบเมนูด้านข้าง (เต็ม/ย่อ)
#     การแจ้งเตือน   เปิด-ปิดการแจ้งเตือนในเว็บ (ดู core/notify.py)
# ค่าทั้งหมดบันทึกลงฐานข้อมูลต่อผู้ใช้ (core/auth.py: user_settings) → ล็อกอินครั้งหน้ายังอยู่
# =====================================================
from contextlib import contextmanager

import streamlit as st

from core import auth, tx
from core.i18n import t
from core.ui import esc, keep, md

SECTIONS = ["account", "appearance", "notifications"]
ICONS = {"account": ":material/person:", "appearance": ":material/palette:",
         "notifications": ":material/notifications:"}
THRESHOLDS = [2, 3, 5, 10]


# ---------- ตัวช่วย ----------
def avatar_html(profile: dict, username: str, size: int = 40) -> str:
    """รูปโปรไฟล์วงกลม (ไม่มีรูป → ตัวอักษรแรกของชื่อ)"""
    style = f"width:{size}px;height:{size}px;font-size:{size * .42:.0f}px"
    if profile.get("avatar_uri"):
        return f'<img class="avatar" style="{style}" src="{profile["avatar_uri"]}" alt="">'
    letter = (profile.get("display_name") or username or "?").strip()[:1].upper()
    return f'<span class="avatar" style="{style}">{esc(letter)}</span>'


def _reload(uid):
    st.session_state.profile = auth.get_profile(uid)


def persist():
    """บันทึกค่าที่เลือกอยู่ตอนนี้ (ภาษา ธีม เมนู การแจ้งเตือน) ลงฐานข้อมูล"""
    user = st.session_state.get("user")
    if not user:
        return
    prefs = st.session_state.profile["prefs"]
    prefs.update(lang=st.session_state.lang_pref, dark=st.session_state.dark_pref,
                 mini=st.session_state.side_mini)
    auth.save_prefs(user["id"], prefs)


def open_settings():
    """callback ของปุ่มฟันเฟือง: เปิดหน้าต่าง + ล้างค่าตัวเลือกเก่า ให้แสดงตรงกับค่าปัจจุบัน"""
    for k in [k for k in st.session_state if k.startswith("set_") and k != "set_section"]:
        del st.session_state[k]
    st.session_state.settings_open = True


def _closed():
    st.session_state.settings_open = False


def _choice(label, key, options, current, fmt, hide_label=False):
    """ปุ่มเลือกแบบเม็ดยา (แตะง่ายบนจอสัมผัส)  คืนค่าใหม่ถ้าผู้ใช้เปลี่ยน / None ถ้าเหมือนเดิม"""
    if key not in st.session_state:
        st.session_state[key] = current
    v = st.segmented_control(label, options, key=key, format_func=fmt,
                             label_visibility="collapsed" if hide_label else "visible")
    return v if v is not None and v != current else None


# ---------- ตัวช่วยจัดหน้า (สไตล์ "กลุ่มแถวโค้งมน" แบบการตั้งค่าของ Apple) ----------
LABELS = tx.make({
    "cap_profile": {"lo": "ໂປຣໄຟລ໌", "en": "Profile"},
    "cap_security": {"lo": "ຄວາມປອດໄພ", "en": "Security"},
    "cap_display": {"lo": "ໜ້າຕາ", "en": "Display"},
    "cap_assistant": {"lo": "ຜູ້ຊ່ວຍ", "en": "Assistant"},
    "cap_alerts": {"lo": "ເຕືອນເມື່ອ", "en": "Notify me when"},
    "cap_session": {"lo": "ເຊດຊັນ", "en": "Session"},
    "upload": {"lo": "ອັບໂຫຼດຮູບ", "en": "Upload photo"},
})
L = LABELS


@contextmanager
def group(key: str, caption: str = ""):
    """กลุ่มแถวพื้นโค้งมน (มีหัวข้อเล็กๆ ด้านบนถ้าใส่ caption)"""
    if caption:
        md(f'<div class="set-cap">{esc(caption)}</div>')
    with st.container(key=f"setgrp_{key}"):
        yield


@contextmanager
def row(key: str, title: str, desc: str = ""):
    """หนึ่งแถว: ชื่อ (+คำอธิบายเล็ก) ซ้าย · ตัวควบคุมชิดขวา — ใช้ `with row(...):` แล้ววางวิดเจ็ตข้างใน"""
    with st.container(key=f"setrow_{key}", horizontal=True, vertical_alignment="center", gap="medium"):
        d = f'<div class="muted">{esc(desc)}</div>' if desc else ""
        md(f'<div class="set-lab"><b>{esc(title)}</b>{d}</div>')
        with st.container(key=f"setctl_{key}", horizontal=True, horizontal_alignment="right", vertical_alignment="center"):
            yield


def _switch(label: str, key: str, current: bool):
    """สวิตช์เปิด/ปิดแบบ iOS  คืนค่าใหม่ถ้าผู้ใช้สลับ / None ถ้าเหมือนเดิม"""
    if key not in st.session_state:
        st.session_state[key] = current
    v = st.toggle(label, key=key, label_visibility="collapsed")
    return v if v != current else None


# ---------- หมวด: บัญชี ----------
def _account(uid, prof):
    user = st.session_state.user
    md(f'<div class="set-title">{t("set_account")}</div>')

    with group("hero"):
        with st.container(key="set_hero", horizontal=True, vertical_alignment="center", gap="medium"):
            md(avatar_html(prof, user["username"], 76))
            md(f'<div class="set-who"><div class="nm">{esc(prof["display_name"] or user["username"])}</div>'
               f'<div class="un">@{esc(user["username"])}</div></div>')
            with st.container(key="set_hero_act", horizontal=True, vertical_alignment="center", gap="small"):
                n = st.session_state.get("set_up_n", 0)      # เปลี่ยน key หลังอัปโหลดเสร็จ → ช่องอัปโหลดกลับมาว่าง
                up = st.file_uploader(t("set_avatar"), type=["png", "jpg", "jpeg", "webp"], key=f"set_up_{n}",
                                      label_visibility="collapsed")
                if prof["avatar_uri"] and st.button(t("set_avatar_remove"), key="set_rm_avatar", icon=":material/delete:"):
                    auth.save_avatar(uid, None)
                    _reload(uid)
                    st.rerun()
        if up is not None:
            if up.size > 5 * 1024 * 1024 or not auth.save_avatar(uid, up.getvalue()):
                st.error(t("set_img_bad"))
            else:
                _reload(uid)
                st.session_state.set_up_n = n + 1
                st.rerun()

    md(f'<div class="set-hint">{t("set_avatar")}</div>')
    if "set_name" not in st.session_state:
        st.session_state.set_name = prof["display_name"]
    with group("names", L("cap_profile")):
        with row("name", t("set_display_name")):
            name = st.text_input(t("set_display_name"), key="set_name", max_chars=40, placeholder=user["username"],
                                 label_visibility="collapsed")
        with row("user", t("username")):
            st.text_input(t("username"), value=user["username"], disabled=True, key="set_username_ro",
                          label_visibility="collapsed")
        with row("save", ""):
            if st.button(t("set_save"), type="primary", key="set_save_name"):
                auth.save_display_name(uid, name)
                _reload(uid)
                st.toast(t("set_saved"), icon=":material/check_circle:")
                st.rerun()

    with group("pw", L("cap_security")):
        with st.expander(t("set_pw_title")):
            with st.form("set_pw_form", border=False, clear_on_submit=True):
                old = st.text_input(t("set_pw_old"), type="password")
                new = st.text_input(t("set_pw_new"), type="password")
                new2 = st.text_input(t("password2"), type="password")
                go = st.form_submit_button(t("set_pw_change"))
            if go:
                if len(new) < 6:
                    st.warning(t("pw_short"))
                elif new != new2:
                    st.warning(t("pw_mismatch"))
                elif auth.change_password(uid, old, new):
                    st.success(t("set_pw_ok"))
                else:
                    st.error(t("set_pw_bad"))

    with group("session", L("cap_session")):
        with st.container(key="setrow_logout"):
            if st.button(t("logout"), key="set_logout", icon=":material/logout:"):
                st.session_state.user = None
                st.session_state.dark_pref = False          # ออกจากระบบ → กลับธีมเริ่มต้น (สว่าง) จนกว่าจะเข้าสู่ระบบอีกครั้ง
                st.session_state.pop("_profile_uid", None)
                st.session_state.settings_open = False
                st.rerun()


# ---------- หมวด: การแสดงผล ----------
def _appearance(uid, prof):
    md(f'<div class="set-title">{t("set_appearance")}</div>')
    with group("display", L("cap_display")):
        now = "dark" if st.session_state.dark_pref else "light"
        with row("theme", t("theme")):
            v = _choice(t("theme"), "set_theme", ["dark", "light"], now,
                        lambda x: (":material/dark_mode: " + t("theme_dark")) if x == "dark"
                        else (":material/light_mode: " + t("theme_light")), hide_label=True)
        if v:
            st.session_state.dark_pref = v == "dark"
            persist()
            st.rerun()                       # ธีมเป็น CSS ของทั้งหน้า → ต้องวาดใหม่ทั้งแอป

        with row("lang", t("language")):
            v = _choice(t("language"), "set_lang", ["ລາວ", "English"], st.session_state.lang_pref, lambda x: x,
                        hide_label=True)
        if v:
            st.session_state.lang_pref = v
            persist()
            st.rerun()

        now = "mini" if st.session_state.side_mini else "full"
        with row("menu", t("set_menu_style")):
            v = _choice(t("set_menu_style"), "set_menu", ["full", "mini"], now, lambda x: t("set_menu_" + x),
                        hide_label=True)
        if v:
            st.session_state.side_mini = v == "mini"
            persist()
            st.rerun()

    prefs = prof["prefs"]
    with group("assistant", L("cap_assistant")):
        with row("aifab", t("set_ai_fab"), t("set_ai_fab_d")):
            v = _switch(t("set_ai_fab"), "set_ai_fab", bool(prefs.get("ai_fab", True)))
        if v is not None:
            prefs["ai_fab"] = v
            auth.save_prefs(uid, prefs)
            st.rerun()
    md(f'<div class="set-hint">{t("set_appearance_note")}</div>')


# ---------- หมวด: การแจ้งเตือน ----------
def _notifications(uid, prof):
    prefs = prof["prefs"]
    md(f'<div class="set-title">{t("set_notifications")}</div><div class="set-sub">{t("nt_note")}</div>')

    def toggle_row(key):
        with row("nt_" + key, t("nt_" + key), t("nt_" + key + "_d")):
            v = _switch(t("nt_" + key), "set_nt_" + key, bool(prefs["notify_" + key]))
        if v is not None:
            prefs["notify_" + key] = v
            auth.save_prefs(uid, prefs)

    with group("alerts", L("cap_alerts")):
        toggle_row("moves")
        if prefs["notify_moves"]:
            with row("thr", t("nt_threshold")):
                v = _choice(t("nt_threshold"), "set_nt_thr", THRESHOLDS, prefs.get("move_threshold", 3),
                            lambda x: f"±{x}%", hide_label=True)
            if v:
                prefs["move_threshold"] = v
                auth.save_prefs(uid, prefs)
                st.session_state.pop("_nt_moves", None)       # ให้แจ้งใหม่ด้วยเกณฑ์ใหม่
        toggle_row("lao")
        toggle_row("quiz")


# ---------- หน้าต่างหลัก ----------
def _body():
    uid = st.session_state.user["id"]
    prof = st.session_state.profile
    nav, main = st.columns([1, 2.7])
    with nav, st.container(key="set_nav"):
        keep("set_section", "account")
        sec = st.radio("section", SECTIONS, key="set_section", label_visibility="collapsed",
                       format_func=lambda s: f"{ICONS[s]} {t('set_' + s)}")
    with main, st.container(key="set_main"):
        {"account": _account, "appearance": _appearance, "notifications": _notifications}[sec](uid, prof)


def show():
    """เรียกทุกรอบที่ settings_open เป็นจริง (ชื่อหน้าต่างแปลตามภาษา จึงสร้าง dialog ตอนเรียก)"""
    st.dialog(t("settings"), width="large", on_dismiss=_closed)(_body)()
