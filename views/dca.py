# =====================================================
# dca.py — หน้า "จำลอง DCA"
# DCA = ซื้อหุ้นด้วยเงินเท่ากันทุกเดือน (Dollar-Cost Averaging)
# ผู้ใช้เลือกหุ้น เงินต่อเดือน และเดือนที่เริ่ม → จำลองด้วยราคาจริงย้อนหลัง: เงินที่ลงไป / มูลค่าตอนนี้ / กำไร
# เทียบกับการลงเงินก้อนเดียวตอนเริ่ม  (จำลองเท่านั้น ไม่ใช่การซื้อขายจริง)  สูตรอยู่ใน core/plan.py
# =====================================================
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import data, lao, plan, theme, tx
from core.i18n import t
from core.ui import big, esc, md, money, ok, pct, tile
from views.stock import PLOT_CFG

TEXT = {
    "title": {"lo": "ຈຳລອງ DCA", "en": "DCA Simulator"},
    "sub": {"lo": "ຖ້າຊື້ຮຸ້ນດ້ວຍເງິນເທົ່າກັນທຸກເດືອນ ມາຮອດວັນນີ້ຈະເປັນແນວໃດ — ຈຳລອງດ້ວຍລາຄາຈິງຍ້ອນຫຼັງ",
            "en": "What if you had bought the same amount of a stock every month? Simulated with real historical prices"},
    "stock": {"lo": "ເລືອກຮຸ້ນ", "en": "Stock"},
    "monthly": {"lo": "ເງິນລົງທຶນຕໍ່ເດືອນ ({cur})", "en": "Monthly amount ({cur})"},
    "start": {"lo": "ເລີ່ມຕັ້ງແຕ່ເດືອນ", "en": "Start month"},
    "invested": {"lo": "ເງິນທີ່ລົງໄປທັງໝົດ", "en": "Total invested"},
    "invested_s": {"lo": "{n} ເດືອນ × {m}", "en": "{n} months × {m}"},
    "value": {"lo": "ມູນຄ່າຕອນນີ້", "en": "Value today"},
    "value_s": {"lo": "ກຳໄລ/ຂາດທຶນ {p}", "en": "Profit/loss {p}"},
    "ret": {"lo": "ຜົນຕອບແທນລວມ", "en": "Total return"},
    "xirr": {"lo": "ຕໍ່ປີ (ປະມານ {x})", "en": "About {x} per year"},
    "xirr_na": {"lo": "ຄິດຕໍ່ປີບໍ່ໄດ້", "en": "Per-year rate unavailable"},
    "avg": {"lo": "ຕົ້ນທຶນສະເລ່ຍ", "en": "Average cost"},
    "avg_s": {"lo": "ລາຄາຕອນນີ້ {p}", "en": "Price now {p}"},
    "chart_t": {"lo": "ເງິນທີ່ລົງ ທຽບ ມູນຄ່າພອດ", "en": "Money put in vs portfolio value"},
    "chart_s": {"lo": "ເສັ້ນເຕັມ = ມູນຄ່າພອດ · ເສັ້ນຈຸດ = ເງິນທີ່ລົງສະສົມ", "en": "Solid = portfolio value · dotted = cumulative money invested"},
    "l_value": {"lo": "ມູນຄ່າພອດ", "en": "Portfolio value"},
    "l_inv": {"lo": "ເງິນທີ່ລົງສະສົມ", "en": "Money invested"},
    "cmp_t": {"lo": "DCA ທຽບ ລົງເງິນກ້ອນດຽວຕອນເລີ່ມ", "en": "DCA vs one lump sum at the start"},
    "cmp_dca": {"lo": "DCA ທຸກເດືອນ", "en": "Monthly DCA"},
    "cmp_lump": {"lo": "ລົງກ້ອນດຽວ (ເງິນເທົ່າກັນ)", "en": "Lump sum (same total)"},
    "cmp_note": {"lo": "ກ້ອນດຽວມັກດີກວ່າເມື່ອລາຄາຂຶ້ນຕະຫຼອດ ແຕ່ DCA ຫຼຸດຄວາມສ່ຽງຈາກການເຂົ້າຜິດຈັງຫວະ ແລະ ເໝາະກັບຄົນທີ່ມີລາຍໄດ້ເປັນເດືອນ.",
                 "en": "A lump sum tends to win when prices rise steadily, but DCA reduces the risk of bad timing and suits people paid monthly."},
    "short": {"lo": "ຂໍ້ມູນລາຄາຍັງບໍ່ພໍສຳລັບຊ່ວງທີ່ເລືອກ", "en": "Not enough price history for that period"},
    "method": {"lo": "ວິທີຄິດ", "en": "How it is calculated"},
    "method_body": {
        "lo": ("- ຊື້ໃນວັນເຮັດການທຳອິດຂອງແຕ່ລະເດືອນດ້ວຍລາຄາປິດ, ຊື້ເປັນເສດສ່ວນຂອງຮຸ້ນໄດ້\n"
               "- ຜົນຕອບແທນຕໍ່ປີຄິດແບບ XIRR (ຄິດຕາມວັນທີ່ເງິນເຂົ້າ-ອອກຈິງ)\n"
               "- ຮຸ້ນລາວໃຊ້ລາຄາທີ່ປັບການແຕກຮຸ້ນແລ້ວ · ບໍ່ລວມຄ່າທຳນຽມ ແລະ ພາສີ\n"
               "- ຮຸ້ນລາວບາງຕົວຊື້ຂາຍໜ້ອຍ ການຊື້ຈິງອາດໄດ້ລາຄາຕ່າງຈາກລາຄາປິດ\n"
               "- ເປັນການຈຳລອງຍ້ອນຫຼັງ ບໍ່ຮັບປະກັນຜົນໃນອະນາຄົດ"),
        "en": ("- Buys on the first trading day of each month at the closing price; fractional shares allowed\n"
               "- Yearly return is XIRR (based on the actual dates money went in and out)\n"
               "- Lao stocks use split-adjusted prices · fees and taxes are not included\n"
               "- Some Lao stocks trade thinly, so real fills could differ from closing prices\n"
               "- A backward-looking simulation; it guarantees nothing about the future")},
}
T = tx.make(TEXT)

CUR = {"LA": "LAK", "TH": "THB", "US": "USD"}
STEP = {"LAK": 100_000.0, "THB": 500.0, "USD": 50.0}
DEFAULT = {"LAK": 500_000.0, "THB": 2_000.0, "USD": 100.0}


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def _prices(symbol: str) -> pd.Series:
    if lao.is_lao(symbol):
        return lao.daily(symbol)
    return data.load_daily(symbol)["stock"]


def _options():
    uni = data.universe()
    order = {"LA": 0, "US": 1, "TH": 2}
    return sorted(uni, key=lambda s: (order.get(data.market_of(s), 3), s))


def render():
    st.title(T("title"))
    md(f'<p class="muted" style="margin-top:-.4rem">{T("sub")}</p>')
    uni = data.universe()
    opts = _options()
    st.session_state.setdefault("dca_sym", "BCEL.LSX" if "BCEL.LSX" in opts else opts[0])

    with st.container(key="card_dcaset"):
        c1, c2, c3 = st.columns([1.4, 1, 1])
        sym = c1.selectbox(T("stock"), opts, key="dca_sym", format_func=lambda s: f"{s} · {uni[s][0]}")
        cur = CUR.get(data.market_of(sym), "USD")
        monthly = c2.number_input(T("monthly", cur=cur), min_value=0.0, value=DEFAULT[cur], step=STEP[cur],
                                  format="%.0f", key=f"dca_m_{cur}")
        try:
            with st.spinner(t("loading")):
                price = _prices(sym).dropna()
        except Exception:
            st.error(f"{sym} — {t('not_found')}")
            return
        if price.empty:
            st.error(f"{sym} — {t('not_found')}")
            return
        first, last = price.index[0].date(), price.index[-1].date()
        default_start = max(first, date(last.year - 5, last.month, 1))
        start = c3.date_input(T("start"), value=default_start, min_value=first, max_value=last,
                              key=f"dca_start_{sym}", format="YYYY/MM/DD")

    df = plan.dca(price, monthly, pd.Timestamp(start))
    if df.empty:
        st.info(T("short"))
        return
    s = plan.dca_summary(df, monthly)

    c1, c2, c3, c4 = st.columns(4)
    with c1, st.container(key="cardblue_dcainv"):
        tile(T("invested"), big(s["invested"], cur), T("invested_s", n=s["months"], m=big(monthly, cur)))
    with c2, st.container(key="cardlav_dcaval"):
        tile(T("value"), big(s["value"], cur), T("value_s", p=big(s["profit"], cur)))
    with c3, st.container(key="cardmint_dcaret"):
        tone = "tone-good" if s["ret"] >= 0 else "tone-bad"
        tile(T("ret"), f'<span class="{tone}">{pct(s["ret"], signed=True, digits=0)}</span>',
             T("xirr", x=pct(s["xirr"], signed=True)) if ok(s["xirr"]) else T("xirr_na"))
    with c4, st.container(key="cardcream_dcaavg"):
        tile(T("avg"), money(s["avg_cost"], cur, 2), T("avg_s", p=money(s["price"], cur, 2)))

    left, right = st.columns([2, 1])
    with left, st.container(key="card_dcachart"):
        c = theme.tokens()
        md(f'<div class="card-title">{T("chart_t")}</div><div class="muted">{T("chart_s")}</div>')
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=df.index, y=df["value"], name=T("l_value"), mode="lines",
                                 line=dict(color=c["accent"], width=3), hovertemplate="%{y:,.0f}"))
        fig.add_trace(go.Scatter(x=df.index, y=df["invested"], name=T("l_inv"), mode="lines",
                                 line=dict(color=c["series2"], width=2, dash="dot"), hovertemplate="%{y:,.0f}"))
        theme.plot_layout(fig, height=340)
        st.plotly_chart(fig, theme=None, config=PLOT_CFG, width="stretch")
    with right, st.container(key="card_dcacmp"):
        md(f'<div class="card-title">{T("cmp_t")}</div>')
        for label, v in ((T("cmp_dca"), s["value"]), (T("cmp_lump"), s["lump_value"])):
            md(f'<div style="padding:.55rem 0;border-bottom:1px solid var(--border)"><div class="muted" style="font-size:.85rem">{esc(label)}</div><b style="font-size:1.15rem">{big(v, cur)}</b></div>')
        md(f'<p class="muted" style="margin-top:.8rem">{T("cmp_note")}</p>')

    with st.expander(T("method")):
        st.markdown(T("method_body"))
    md(f'<p class="muted" style="margin-top:1rem">⚠️ {t("disclaimer")}</p>')
