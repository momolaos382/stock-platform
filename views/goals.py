# =====================================================
# goals.py — หน้า "วางแผนเป้าหมาย"
# เลือกเป้าหมาย: เกษียณ / การศึกษาของลูก / ความฝันอื่นๆ → ใส่เงินที่มี เงินออมต่อเดือน ระยะเวลา
# ผลลัพธ์: เงินที่ต้องมี ณ วันนั้น (คิดเงินเฟ้อ), เงินที่ได้ถ้าออมตามแผน, ต้องออมเดือนละเท่าไร,
#          และโอกาสถึงเป้าหมายจากการจำลอง 1,500 เส้นทาง   (สมมติฐานปรับได้ทั้งหมด)
# สูตรอยู่ใน core/plan.py
# =====================================================
import plotly.graph_objects as go
import streamlit as st

from core import plan, quiz, theme, tx
from core.i18n import t
from core.ui import big, goto, md, pct, tile
from views.stock import PLOT_CFG

TEXT = {
    "title": {"lo": "ວາງແຜນເປົ້າໝາຍ", "en": "Goal Planner"},
    "sub": {"lo": "ກະສຽນອາຍຸ, ການສຶກສາຂອງລູກ ຫຼື ຄວາມຝັນຂອງທ່ານ — ຕ້ອງອອມເດືອນລະເທົ່າໃດ ຈຶ່ງຈະໄປຮອດ",
            "en": "Retirement, your child's education or any dream — how much to save each month to get there"},
    "goal": {"lo": "ເປົ້າໝາຍ", "en": "Goal"},
    "g_retire": {"lo": "ກະສຽນອາຍຸ", "en": "Retirement"},
    "g_edu": {"lo": "ການສຶກສາລູກ", "en": "Child's education"},
    "g_dream": {"lo": "ຄວາມຝັນອື່ນໆ", "en": "Other dream"},
    "cur": {"lo": "ສະກຸນເງິນ", "en": "Currency"},
    "init": {"lo": "ເງິນທີ່ມີຢູ່ແລ້ວ ({cur})", "en": "Savings you already have ({cur})"},
    "monthly": {"lo": "ເງິນອອມຕໍ່ເດືອນ ({cur})", "en": "Monthly saving ({cur})"},
    "age": {"lo": "ອາຍຸຕອນນີ້", "en": "Age now"},
    "ret_age": {"lo": "ອາຍຸທີ່ຢາກກະສຽນ", "en": "Retirement age"},
    "ret_years": {"lo": "ໃຊ້ຊີວິດຫຼັງກະສຽນອີກ (ປີ)", "en": "Years of retirement to fund"},
    "expense": {"lo": "ຄ່າໃຊ້ຈ່າຍຕໍ່ເດືອນຫຼັງກະສຽນ (ລາຄາວັນນີ້, {cur})", "en": "Monthly spending in retirement (today's prices, {cur})"},
    "child_age": {"lo": "ອາຍຸລູກຕອນນີ້", "en": "Child's age now"},
    "start_age": {"lo": "ອາຍຸທີ່ເລີ່ມຮຽນ", "en": "Age when study starts"},
    "study_years": {"lo": "ຈຳນວນປີທີ່ຮຽນ", "en": "Years of study"},
    "tuition": {"lo": "ຄ່າໃຊ້ຈ່າຍຕໍ່ປີ (ລາຄາວັນນີ້, {cur})", "en": "Cost per year (today's prices, {cur})"},
    "target_now": {"lo": "ເປົ້າໝາຍ (ລາຄາວັນນີ້, {cur})", "en": "Target (today's prices, {cur})"},
    "years": {"lo": "ອີກຈັກປີຈຶ່ງຈະໃຊ້ເງິນ", "en": "Years until you need it"},
    "level": {"lo": "ລະດັບຄວາມສ່ຽງຂອງພອດ", "en": "Portfolio risk level"},
    "lv_src": {"lo": "ຕັ້ງຕາມແບບປະເມີນຂອງທ່ານ (ລະດັບ {i})", "en": "Set from your risk quiz (level {i})"},
    "lv_nosrc": {"lo": "ຍັງບໍ່ໄດ້ເຮັດແບບປະເມີນ — ໃຊ້ລະດັບກາງ", "en": "No quiz yet — using the middle level"},
    "ret_exp": {"lo": "ຜົນຕອບແທນທີ່ຄາດ (ຕໍ່ປີ)", "en": "Expected return (per year)"},
    "ret_after": {"lo": "ຜົນຕອບແທນຫຼັງກະສຽນ (ຕໍ່ປີ)", "en": "Return after retirement (per year)"},
    "infl": {"lo": "ເງິນເຟີ້ (ຕໍ່ປີ)", "en": "Inflation (per year)"},
    "assume": {"lo": "ຕົວເລກຜົນຕອບແທນ ແລະ ເງິນເຟີ້ ເປັນ **ສົມມຸດຖານ** ທີ່ທ່ານປັບໄດ້ ບໍ່ແມ່ນຄຳຮັບປະກັນ",
               "en": "Return and inflation figures are **assumptions** you can change — not guarantees"},
    "need": {"lo": "ເງິນທີ່ຕ້ອງມີ", "en": "Money you need"},
    "need_s": {"lo": "ໃນອີກ {y} ປີ (ລວມເງິນເຟີ້ແລ້ວ)", "en": "in {y} years (inflation included)"},
    "have": {"lo": "ເງິນທີ່ຈະໄດ້ຕາມແຜນ", "en": "You will have"},
    "have_s": {"lo": "ຖ້າອອມ {m} ຕໍ່ເດືອນ", "en": "saving {m} a month"},
    "must": {"lo": "ຕ້ອງອອມຕໍ່ເດືອນ", "en": "Needed monthly"},
    "must_s": {"lo": "ເພື່ອໄປຮອດເປົ້າໝາຍພໍດີ", "en": "to just reach the goal"},
    "must_ok": {"lo": "ແຜນປັດຈຸບັນພໍແລ້ວ", "en": "Your current plan is enough"},
    "chance": {"lo": "ໂອກາດໄປຮອດເປົ້າ", "en": "Chance of reaching it"},
    "chance_s": {"lo": "ຈາກການຈຳລອງ 1,500 ເສັ້ນທາງ", "en": "from 1,500 simulated paths"},
    "on": {"lo": "ເດີນມາຖືກທາງ", "en": "On track"},
    "off": {"lo": "ຍັງຂາດອີກ {x}", "en": "Short by {x}"},
    "chart_t": {"lo": "ເງິນຂອງທ່ານຈະເຕີບໂຕແນວໃດ", "en": "How your money may grow"},
    "chart_s": {"lo": "ແຖບສີ = ຊ່ວງທີ່ເປັນໄປໄດ້ (ລະຫວ່າງ 10% ຫາ 90% ຂອງຜົນຈຳລອງ) · ເສັ້ນກາງ = ກໍລະນີປົກກະຕິ", "en": "Band = plausible range (10th–90th percentile) · line = median case"},
    "l_med": {"lo": "ກໍລະນີປົກກະຕິ", "en": "Median case"},
    "l_goal": {"lo": "ເປົ້າໝາຍ", "en": "Goal"},
    "l_hi": {"lo": "ດີ (90%)", "en": "Good (90th)"},
    "l_lo": {"lo": "ບໍ່ດີ (10%)", "en": "Poor (10th)"},
    "x_years": {"lo": "ປີ", "en": "years"},
    "do_dca": {"lo": "ລອງຈຳລອງ DCA ກັບຮຸ້ນລາວ", "en": "Try the DCA simulator on Lao stocks"},
    "method": {"lo": "ວິທີຄິດ", "en": "How it is calculated"},
    "method_body": {
        "lo": ("- ເງິນທີ່ຕ້ອງມີ = ຄ່າໃຊ້ຈ່າຍວັນນີ້ ປັບຂຶ້ນຕາມເງິນເຟີ້ ເຖິງວັນທີ່ໃຊ້ເງິນ\n"
               "- ກະສຽນ: ຄິດເງິນກ້ອນ ເພື່ອໃຊ້ຈ່າຍເທົ່າກັນ (ຄ່າທີ່ແທ້ຈິງ) ໃນຊ່ວງຫຼັງກະສຽນ ໂດຍເງິນທີ່ເຫຼືອຍັງເຕີບໂຕຕາມຜົນຕອບແທນຫຼັງກະສຽນ\n"
               "- ເງິນທີ່ຈະໄດ້: ເງິນທີ່ມີ + ເງິນອອມຕໍ່ເດືອນ ທົບຕົ້ນລາຍເດືອນຕາມຜົນຕອບແທນທີ່ຄາດ\n"
               "- ໂອກາດ: ຈຳລອງສຸ່ມ 1,500 ເສັ້ນທາງ ໂດຍຄວາມຜັນຜວນຕາມລະດັບຄວາມສ່ຽງ — ເປັນຄ່າສົມມຸດ ບໍ່ແມ່ນການຄາດຄະເນທີ່ແນ່ນອນ\n"
               "- ຜົນຕອບແທນເລີ່ມຕົ້ນຕາມລະດັບ 1–5 (4%, 5.5%, 7%, 9%, 11%) ເປັນຕົວຢ່າງ ບໍ່ແມ່ນຂໍ້ມູນຕະຫຼາດ"),
        "en": ("- Money needed = today's cost grown by inflation until you need it\n"
               "- Retirement: a lump sum that funds level real spending through retirement while the rest keeps growing at the after-retirement return\n"
               "- What you will have: savings plus monthly contributions, compounded monthly at the expected return\n"
               "- Chance: 1,500 random paths with volatility set by the risk level — assumptions, not forecasts\n"
               "- Default returns by level 1–5 (4%, 5.5%, 7%, 9%, 11%) are illustrative, not market data")},
}
T = tx.make(TEXT)

CURS = ["LAK", "THB", "USD"]
# ค่าเริ่มต้นของแต่ละสกุลเงิน: (เงินที่มี, ออมต่อเดือน, ใช้จ่ายหลังเกษียณ/เดือน, ค่าเรียน/ปี, เป้าหมายความฝัน)
BASE = {"LAK": (10_000_000, 1_000_000, 5_000_000, 20_000_000, 200_000_000),
        "THB": (20_000, 2_000, 15_000, 60_000, 500_000),
        "USD": (500, 100, 400, 2_000, 15_000)}
STEP = {"LAK": 500_000, "THB": 1_000, "USD": 50}
LEVEL_RET = {1: (0.04, 0.05), 2: (0.055, 0.08), 3: (0.07, 0.12), 4: (0.09, 0.17), 5: (0.11, 0.22)}   # (ผลตอบแทน, ความผันผวน) — ตัวอย่างสมมติ


def _level_default():
    u = st.session_state.get("user")
    if u:
        try:
            p = quiz.load(u["id"])
            if p:
                return p["level"], True
        except Exception:
            pass
    return 3, False


def render():
    st.title(T("title"))
    md(f'<p class="muted" style="margin-top:-.4rem">{T("sub")}</p>')
    lv0, from_quiz = _level_default()
    st.session_state.setdefault("gl_level", lv0)

    left, right = st.columns([1, 1.15], gap="large")
    with left, st.container(key="card_glset"):
        goal = st.segmented_control(T("goal"), ["retire", "edu", "dream"], default="retire", key="gl_goal",
                                    format_func=lambda g: T("g_" + g)) or "retire"
        cur = st.segmented_control(T("cur"), CURS, default="LAK", key="gl_cur") or "LAK"
        i0, m0, ex0, tu0, dr0 = BASE[cur]
        k = f"_{cur}"
        initial = st.number_input(T("init", cur=cur), min_value=0.0, value=float(i0), step=float(STEP[cur]), format="%.0f", key="gl_init" + k)
        monthly = st.number_input(T("monthly", cur=cur), min_value=0.0, value=float(m0), step=float(STEP[cur]) / 5, format="%.0f", key="gl_mon" + k)

        retire_years = 25
        if goal == "retire":
            a, b = st.columns(2)
            age = a.number_input(T("age"), 18, 80, 30, key="gl_age")
            rage = b.number_input(T("ret_age"), 40, 90, 60, key="gl_rage")
            years = max(float(rage - age), 1.0)
            retire_years = st.slider(T("ret_years"), 5, 40, 25, key="gl_ryears")
            expense = st.number_input(T("expense", cur=cur), min_value=0.0, value=float(ex0), step=float(STEP[cur]), format="%.0f", key="gl_exp" + k)
        elif goal == "edu":
            a, b, c = st.columns(3)
            cage = a.number_input(T("child_age"), 0, 25, 3, key="gl_cage")
            sage = b.number_input(T("start_age"), 3, 30, 18, key="gl_sage")
            syears = c.number_input(T("study_years"), 1, 10, 4, key="gl_syears")
            years = max(float(sage - cage), 1.0)
            tuition = st.number_input(T("tuition", cur=cur), min_value=0.0, value=float(tu0), step=float(STEP[cur]), format="%.0f", key="gl_tui" + k)
        else:
            years = float(st.slider(T("years"), 1, 40, 10, key="gl_years"))
            dream = st.number_input(T("target_now", cur=cur), min_value=0.0, value=float(dr0), step=float(STEP[cur]) * 5, format="%.0f", key="gl_dream" + k)

        st.segmented_control(T("level"), [1, 2, 3, 4, 5], key="gl_level")
        lvl = st.session_state.gl_level or 3
        md(f'<div class="muted" style="font-size:.85rem">{T("lv_src", i=lv0) if from_quiz else T("lv_nosrc")}</div>')
        base_ret, vol = LEVEL_RET[lvl]
        ret = st.slider(T("ret_exp"), 0.0, 15.0, base_ret * 100, 0.5, key=f"gl_ret_{lvl}", format="%.1f%%") / 100
        infl = st.slider(T("infl"), 0.0, 15.0, 4.0, 0.5, key="gl_infl", format="%.1f%%") / 100
        ret_after = st.slider(T("ret_after"), 0.0, 12.0, 4.0, 0.5, key="gl_retafter", format="%.1f%%") / 100 if goal == "retire" else 0.0
        st.markdown(T("assume"))

    # ---- คำนวณ ----
    if goal == "retire":
        target = plan.retirement_target(expense, years, retire_years, infl, ret_after)
    elif goal == "edu":
        target = sum(tuition * (1 + infl) ** (years + j) for j in range(int(syears)))
    else:
        target = dream * (1 + infl) ** years
    projected = plan.fv(initial, monthly, years, ret)
    need_m = plan.monthly_needed(target, initial, years, ret)
    fan, ends = plan.simulate(initial, monthly, years, ret, vol)
    chance = float((ends >= target).mean()) if target > 0 else 1.0

    with right:
        c1, c2 = st.columns(2)
        with c1, st.container(key="cardblue_glneed"):
            tile(T("need"), big(target, cur), T("need_s", y=f"{years:.0f}"))
        with c2, st.container(key="cardlav_glhave"):
            gap = projected - target
            sub = T("on") if gap >= 0 else T("off", x=big(-gap, cur))
            tile(T("have"), big(projected, cur), f'{T("have_s", m=big(monthly, cur))} · <b>{sub}</b>')
        c3, c4 = st.columns(2)
        with c3, st.container(key="cardmint_glmust"):
            tile(T("must"), big(need_m, cur) if need_m > 0 else "✓", T("must_s") if need_m > 0 else T("must_ok"))
        with c4, st.container(key="cardcream_glchance"):
            tone = "tone-good" if chance >= 0.7 else ("tone-neutral" if chance >= 0.4 else "tone-bad")
            tile(T("chance"), f'<span class="{tone}">{pct(chance, digits=0)}</span>', T("chance_s"), meter=chance)
        with st.container(key="card_glchart"):
            c = theme.tokens()
            md(f'<div class="card-title">{T("chart_t")}</div><div class="muted">{T("chart_s")}</div>')
            x = [i / 12 for i in range(len(fan))]
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=x, y=fan["p90"], name=T("l_hi"), mode="lines", line=dict(width=0), hoverinfo="skip", showlegend=False))
            fig.add_trace(go.Scatter(x=x, y=fan["p10"], name=T("l_lo"), mode="lines", line=dict(width=0), fill="tonexty",
                                     fillcolor=_alpha(c["accent"], 0.16), hoverinfo="skip", showlegend=False))
            fig.add_trace(go.Scatter(x=x, y=fan["p50"], name=T("l_med"), mode="lines", line=dict(color=c["accent"], width=3),
                                     hovertemplate="%{y:,.0f}"))
            fig.add_hline(y=target, line=dict(color=c["ink"], width=1.5, dash="dash"),
                          annotation_text=T("l_goal"), annotation_position="top left", annotation_font_color=c["ink"])
            theme.plot_layout(fig, height=330)
            fig.update_xaxes(title_text=T("x_years"))
            st.plotly_chart(fig, theme=None, config=PLOT_CFG, width="stretch")
        st.button(T("do_dca"), on_click=goto, args=("page_dca",))

    with st.expander(T("method")):
        st.markdown(T("method_body"))
    md(f'<p class="muted" style="margin-top:1rem">⚠️ {t("disclaimer")}</p>')


def _alpha(hex_color: str, a: float) -> str:
    h = hex_color.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})"
