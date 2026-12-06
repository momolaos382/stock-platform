# =====================================================
# ranking.py — หน้า "พอร์ตจัดอันดับ LSX"
#   1) จัดอันดับหุ้นลาวด้วยคะแนนคุณภาพ (0–10) + เทียบราคากับมูลค่าที่เหมาะสม
#   2) พอร์ตต้นแบบ: หุ้นคะแนนสูงสุด N ตัว น้ำหนักเท่ากัน ปรับปีละครั้ง
#   3) ทดสอบย้อนหลังเทียบดัชนี LSX Composite (ใช้เฉพาะงบที่ประกาศแล้ว ณ วันนั้น)
# เป็นการจำลองเพื่อการเรียนรู้ ไม่ใช่คำแนะนำซื้อขาย  สูตรอยู่ใน core/plan.py
# =====================================================
import plotly.graph_objects as go
import streamlit as st

from core import lao, plan, theme, tx, valuation as val
from core.i18n import t
from core.ui import esc, md, ok, pct, tile
from views.stock import PLOT_CFG

TEXT = {
    "title": {"lo": "ພອດຈັດອັນດັບ LSX", "en": "LSX Ranking Portfolio"},
    "sub": {"lo": "ຈັດອັນດັບຮຸ້ນລາວດ້ວຍຄະແນນຄຸນນະພາບ ແລ້ວສ້າງພອດຕົ້ນແບບຈາກຕົວທີ່ໄດ້ຄະແນນສູງສຸດ",
            "en": "Rank Lao stocks by quality score, then build a model portfolio from the highest scorers"},
    "n_label": {"lo": "ຈຳນວນຮຸ້ນໃນພອດ", "en": "Stocks in the portfolio"},
    "rank_t": {"lo": "ອັນດັບຄະແນນຄຸນນະພາບຕອນນີ້", "en": "Quality ranking today"},
    "rank_s": {"lo": "ຄະແນນ 0–10 ຈາກ 5 ປັດໄຈ · ຕົວທີ່ຕິດພອດຕົ້ນແບບມີປ້າຍ", "en": "0–10 score from 5 factors · portfolio picks are tagged"},
    "in_pf": {"lo": "ຢູ່ໃນພອດ", "en": "In portfolio"},
    "cheap": {"lo": "ຖືກກວ່າມູນຄ່າ {x}", "en": "{x} below fair value"},
    "dear": {"lo": "ແພງກວ່າມູນຄ່າ {x}", "en": "{x} above fair value"},
    "nofair": {"lo": "ບໍ່ມີມູນຄ່າເໝາະສົມ", "en": "No fair value"},
    "skipped": {"lo": "ຍັງບໍ່ມີຄະແນນ (ງົບການເງິນບໍ່ພໍ): {x}", "en": "Not scored yet (not enough financials): {x}"},
    "bt_t": {"lo": "ທົດສອບຍ້ອນຫຼັງ", "en": "Backtest"},
    "bt_s": {"lo": "ເງິນ 100 ທີ່ລົງໃນພອດຈັດອັນດັບ ທຽບກັບດັດຊະນີ LSX ແລະ ຖືທຸກຕົວເທົ່າກັນ", "en": "100 invested in the ranking portfolio vs the LSX index and holding every stock equally"},
    "s_pf": {"lo": "ພອດຈັດອັນດັບ", "en": "Ranking portfolio"},
    "s_all": {"lo": "ຖືທຸກຕົວເທົ່າກັນ", "en": "All scored stocks, equal weight"},
    "s_idx": {"lo": "ດັດຊະນີ LSX", "en": "LSX Composite"},
    "m_total": {"lo": "ຜົນຕອບແທນລວມ", "en": "Total return"},
    "m_cagr": {"lo": "ຕໍ່ປີ (CAGR)", "en": "Per year (CAGR)"},
    "m_vs": {"lo": "ທຽບດັດຊະນີ LSX {x}", "en": "vs LSX index {x}"},
    "m_vol": {"lo": "ຄວາມຜັນຜວນ", "en": "Volatility"},
    "m_mdd": {"lo": "ຂາດທຶນສູງສຸດ", "en": "Max drawdown"},
    "picks_t": {"lo": "ຮຸ້ນທີ່ຖືກເລືອກແຕ່ລະປີ", "en": "Stocks picked each year"},
    "picks_s": {"lo": "ປັບພອດທຸກ 30 ເມສາ ດ້ວຍຄະແນນຈາກງົບທີ່ປະກາດແລ້ວ", "en": "Rebalanced every 30 April using only financials already published"},
    "no_bt": {"lo": "ຂໍ້ມູນບໍ່ພໍສຳລັບທົດສອບຍ້ອນຫຼັງ", "en": "Not enough data to run the backtest"},
    "method": {"lo": "ວິທີທົດສອບ ແລະ ຂໍ້ຄວນລະວັງ", "en": "Method and caveats"},
    "method_body": {
        "lo": ("- **ບໍ່ມອງອະນາຄົດ:** ແຕ່ລະຄັ້ງທີ່ປັບພອດ ໃຊ້ສະເພາະງົບທີ່ປະກາດແລ້ວ (ຖືວ່າປະກາດຫຼັງສິ້ນປີບັນຊີ {lag} ວັນ) ແລະ ຄິດຄະແນນໃໝ່ດ້ວຍສູດດຽວກັບໜ້າວິເຄາະຮຸ້ນ\n"
               "- **ຕົວຢ່າງນ້ອຍ:** ມີພຽງ {n} ຄັ້ງທີ່ປັບພອດ ແລະ ຮຸ້ນໃນຕະຫຼາດ LSX ມີພຽງບໍ່ເທົ່າໃດຕົວ — ຜົນດີໃນອະດີດ **ບໍ່ໄດ້ຢືນຢັນ** ວ່າຈະດີໃນອະນາຄົດ\n"
               "- **ບໍ່ລວມ** ຄ່າທຳນຽມ ພາສີ ປັນຜົນ ແລະ ສະພາບຄ່ອງ (ຮຸ້ນບາງຕົວຊື້ຂາຍໜ້ອຍ ຊື້ໄດ້ຍາກກວ່າໃນຕົວເລກ)\n"
               "- ດັດຊະນີ LSX ເປັນດັດຊະນີລາຄາ ບໍ່ລວມປັນຜົນ ຈຶ່ງທຽບໄດ້ຢ່າງຄ່າວໆເທົ່ານັ້ນ\n"
               "- ເປັນການຈຳລອງເພື່ອການຮຽນຮູ້ ບໍ່ແມ່ນຄຳແນະນຳການຊື້ຂາຍ"),
        "en": ("- **No look-ahead:** at each rebalance only financials already published are used (assumed {lag} days after fiscal year-end), and scores are recomputed with the same formula as the Stock Analysis page\n"
               "- **Small sample:** only {n} rebalances and a handful of LSX stocks — a good past result does **not** confirm a good future\n"
               "- **Excludes** fees, taxes, dividends and liquidity (some stocks trade thinly, so real fills would be harder)\n"
               "- The LSX index is a price index without dividends, so the comparison is only rough\n"
               "- A simulation for learning, not trading advice")},
}
T = tx.make(TEXT)


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def _today():
    """คะแนนปัจจุบัน + ส่วนต่างราคากับมูลค่า ของหุ้นลาวทุกตัว (ไม่มีคะแนน → score เป็น None)"""
    rows = []
    for s, (name, sector) in lao.universe().items():
        try:
            a = val.analyze(lao.load(s))
            rows.append({"symbol": s, "name": name, "score": a["score"], "gap": a["gap"],
                         "price": a["price"], "fair": a["fair"]["now"]})
        except Exception:
            rows.append({"symbol": s, "name": name, "score": None, "gap": None, "price": None, "fair": None})
    return rows


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def _backtest(n):
    return plan.backtest(n)


def _rank_rows(rows, picks):
    out = []
    for i, r in enumerate(rows, 1):
        g = r["gap"]
        if ok(g):
            gap_txt = T("cheap", x=pct(abs(g), digits=0)) if g < 0 else T("dear", x=pct(g, digits=0))
            tone = "tone-good" if g < 0 else "tone-bad"
        else:
            gap_txt, tone = T("nofair"), "tone-neutral"
        chip = f'<span class="rk-in">✓ {T("in_pf")}</span>' if r["symbol"] in picks else ""
        code = r["symbol"].replace(".LSX", "")
        out.append(
            f'<div class="rk-row{" is-in" if chip else ""}"><div class="rk-n">{i}</div>'
            f'<div class="rk-who"><b>{esc(code)}</b><span>{esc(r["name"])}</span></div>'
            f'<div class="rk-bar"><i style="width:{r["score"] * 10:.0f}%"></i></div>'
            f'<div class="rk-sc">{r["score"]:.2f}<small>/10</small></div>'
            f'<div class="rk-gap {tone}">{gap_txt}</div><div class="rk-tag">{chip}</div></div>')
    return "".join(out)


CSS = """<style>
.rk-row { display: grid; grid-template-columns: 30px minmax(150px,1.3fr) minmax(90px,1.2fr) 74px minmax(140px,1fr) 108px; gap: 14px;
  align-items: center; padding: 12px 14px; border-radius: 14px; border: 1px solid transparent; }
.rk-row + .rk-row { margin-top: 4px; } .rk-row:hover { background: var(--surface2); }
.rk-row.is-in { background: color-mix(in srgb, var(--lime) 22%, transparent); border-color: color-mix(in srgb, var(--lime) 55%, transparent); }
.rk-n { color: var(--muted); font-weight: 700; } .rk-who b { display: block; color: var(--ink); } .rk-who span { color: var(--muted); font-size: .8rem; }
.rk-bar { height: 8px; border-radius: 8px; background: var(--border); overflow: hidden; } .rk-bar i { display: block; height: 100%; border-radius: 8px; background: linear-gradient(90deg, var(--violet), var(--accent)); }
.rk-sc { font-weight: 800; font-size: 1.1rem; color: var(--ink); text-align: right; } .rk-sc small { color: var(--muted); font-weight: 600; font-size: .75rem; }
.rk-gap { font-size: .86rem; font-weight: 600; } .rk-in { display: inline-block; padding: 3px 10px; border-radius: 999px; background: var(--lime); color: var(--lime-ink); font-size: .74rem; font-weight: 800; white-space: nowrap; }
.rk-pick { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; padding: 10px 0; border-top: 1px solid var(--border); }
.rk-pick .y { width: 56px; font-weight: 800; color: var(--ink); } .rk-pick .c { padding: 4px 11px; border-radius: 999px; background: var(--surface2); border: 1px solid var(--border); font-weight: 700; font-size: .82rem; color: var(--ink); }
@media (max-width: 1180px) { .rk-row { grid-template-columns: 26px minmax(90px,1.4fr) 66px minmax(90px,1fr) auto; gap: 10px; } .rk-bar { display: none; } }
@media (max-width: 760px) { .rk-row { grid-template-columns: 24px 1fr 62px; } .rk-bar, .rk-gap, .rk-tag { display: none; } }
</style>"""


def render():
    md(CSS)
    st.title(T("title"))
    md(f'<p class="muted" style="margin-top:-.4rem">{T("sub")}</p>')
    n = st.segmented_control(T("n_label"), [3, 4, 5, 6], default=5, key="rk_n") or 5

    with st.spinner(t("loading")):
        rows = _today()
        scored = sorted([r for r in rows if r["score"] is not None], key=lambda r: -r["score"])
        unscored = [r["symbol"].replace(".LSX", "") for r in rows if r["score"] is None]
        bt = _backtest(n)
    picks = {r["symbol"] for r in scored[:n]}

    with st.container(key="card_rankboard"):
        md(f'<div class="card-title">{T("rank_t")}</div><div class="muted">{T("rank_s")}</div>')
        md(_rank_rows(scored, picks))
        if unscored:
            md(f'<p class="muted" style="margin-top:.8rem;font-size:.85rem">{T("skipped", x=esc(", ".join(unscored)))}</p>')

    if not bt:
        st.info(T("no_bt"))
    else:
        _backtest_view(bt, n)

    with st.expander(T("method")):
        st.markdown(T("method_body", lag=plan.REPORT_LAG_DAYS, n=len(bt.get("picks", [])) if bt else "–"))
    md(f'<p class="muted" style="margin-top:1rem">⚠️ {t("disclaimer")}</p>')


def _backtest_view(bt, n):
    m, c = bt["metrics"], theme.tokens()
    mp, mi = m["portfolio"], m["index"]
    c1, c2, c3, c4 = st.columns(4)
    with c1, st.container(key="cardblue_btret"):
        tile(T("m_total"), pct(mp["total"], signed=True, digits=0), T("m_vs", x=pct(mi["total"], signed=True, digits=0)))
    with c2, st.container(key="cardlav_btcagr"):
        tile(T("m_cagr"), pct(mp["cagr"], signed=True), T("m_vs", x=pct(mi["cagr"], signed=True)))
    with c3, st.container(key="cardmint_btvol"):
        tile(T("m_vol"), pct(mp["vol"], digits=0), T("m_vs", x=pct(mi["vol"], digits=0)))
    with c4, st.container(key="cardcream_btmdd"):
        tile(T("m_mdd"), pct(abs(mp["mdd"]), digits=0), T("m_vs", x=pct(abs(mi["mdd"]), digits=0)))

    with st.container(key="card_btchart"):
        md(f'<div class="card-title">{T("bt_t")}</div><div class="muted">{T("bt_s")}</div>')
        nav = bt["nav"]
        fig = go.Figure()
        for col, name, color, width in (("portfolio", T("s_pf"), c["accent"], 3), ("all", T("s_all"), c["series3"], 1.6),
                                         ("index", T("s_idx"), c["series2"], 1.6)):
            fig.add_trace(go.Scatter(x=nav.index, y=nav[col], name=name, mode="lines", line=dict(color=color, width=width),
                                     hovertemplate="%{y:,.0f}"))
        fig.add_hline(y=100, line=dict(color=c["muted"], width=1, dash="dot"))
        theme.plot_layout(fig, height=340)
        st.plotly_chart(fig, theme=None, config=PLOT_CFG, width="stretch")

    with st.container(key="card_btpicks"):
        md(f'<div class="card-title">{T("picks_t")}</div><div class="muted">{T("picks_s")}</div>')
        md("".join(f'<div class="rk-pick"><span class="y">{p["date"].year}</span>'
                   + "".join(f'<span class="c">{esc(s.replace(".LSX", ""))}</span>' for s in p["symbols"]) + "</div>"
                   for p in bt["picks"]))
