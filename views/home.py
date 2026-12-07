# =====================================================
# home.py — หน้าหลัก (Dashboard) หลังเข้าสู่ระบบ
#   แถวบน:   คำทักทายตัวใหญ่ + การ์ดดัชนี 3 ตลาด (สหรัฐฯ / ไทย / ลาว)
#   แถวกลาง: ตัวกรองตลาด + ช่องค้นหา
#   แถวล่าง: การ์ดหุ้นเด่น 3 ตัว + ตารางหุ้นยอดนิยมของตลาดที่เลือก + การ์ดชวนเรียนรู้
# =====================================================
import pandas as pd
import streamlit as st

from core import brand, data, econ, heatmap, lao, notify, sentiment, theme, tx, watch
from core import quiz as quiz_core
from core.i18n import t
from core.ui import change_html, esc, goto, keep, md, money, num, pct, sparkline, tile

INDEX_US, INDEX_TH = "^GSPC", "TDEX.BK"            # S&P 500 / กองทุนตามดัชนี SET50
BASE = {"US": ["AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "TSLA", "JPM", "KO"],
        "TH": ["PTT.BK", "CPALL.BK", "KBANK.BK", "ADVANC.BK", "AOT.BK", "SCB.BK"]}
CARDS = ["cardlav", "cardmint", "cardcream"]
CURRENCY_OF = {"US": "USD", "TH": "THB", "LA": "LAK"}


def _lao_symbols():
    return [s for s in data.universe() if data.market_of(s) == "LA"]


def _symbols(market):
    """หุ้นที่จะแสดงตามตัวกรองตลาด"""
    la = _lao_symbols()
    if market == "US":
        return BASE["US"]
    if market == "TH":
        return BASE["TH"]
    if market == "LA":
        return la
    return BASE["US"][:4] + BASE["TH"][:3] + la[:3]          # ทั้งหมด = ผสม 3 ตลาด


def _search():
    with st.form("home_search", border=False):
        c1, c2 = st.columns([3, 1])
        q = c1.text_input(t("search_ph"), placeholder=t("search_ph"), label_visibility="collapsed")
        submitted = c2.form_submit_button(t("analyze"), type="primary", width="stretch")
    if submitted and q:
        sym = data.clean_symbol(q)
        if sym:
            goto("page_valuation", sym)
            st.rerun()
        else:
            st.warning(t("bad_symbol"))


def _lao_index_quote():
    s = lao.index_daily()
    if s is None or len(s) < 2:
        return None
    c = s.tail(22)
    return {"price": float(c.iloc[-1]), "chg": float(c.iloc[-1] / c.iloc[-2] - 1), "spark": [float(x) for x in c]}


# ธงชาติแบบย่อ (SVG สัดส่วน 3:2) ใช้บอกว่าการ์ดนี้เป็นตลาดประเทศไหน
FLAGS = {
    "LA": ('<rect width="30" height="20" fill="#CE1126"/><rect y="5" width="30" height="10" fill="#002868"/>'
           '<circle cx="15" cy="10" r="4" fill="#fff"/>'),
    "TH": ('<rect width="30" height="20" fill="#A51931"/><rect y="3.33" width="30" height="13.34" fill="#F4F5F8"/>'
           '<rect y="6.67" width="30" height="6.66" fill="#2D2A4A"/>'),
    "US": ('<rect width="30" height="20" fill="#fff"/>'
           + "".join(f'<rect y="{i * 20 / 13:.2f}" width="30" height="{20 / 13:.2f}" fill="#B22234"/>' for i in range(0, 13, 2))
           + '<rect width="13" height="10.77" fill="#3C3B6E"/>'
           + "".join(f'<circle cx="{x}" cy="{y}" r=".7" fill="#fff"/>' for y in (2.2, 5.4, 8.6) for x in (2.2, 5.2, 8.2, 11.2))),
}


def _flag(code, cls):
    return f'<svg class="{cls}" viewBox="0 0 30 20" preserveAspectRatio="xMidYMid slice" aria-hidden="true">{FLAGS[code]}</svg>'


def _index_card(key, code, name, market, q):
    """การ์ดดัชนี: ธงชาติ + ชื่อดัชนี + ตัวเลขใหญ่ + เม็ดยา % วันนี้ + เส้นกราฟสีตามทิศทาง (ขึ้นเขียว / ลงแดง)"""
    c = theme.tokens()
    with st.container(key=key):
        head = (f'<div class="idx-head">{_flag(code, "idx-flag")}<div><div class="idx-name">{name}</div>'
                f'<div class="idx-mkt">{market}</div></div></div>')
        if q:
            up = q["chg"] >= 0
            pill = _pill(q["chg"])
            md(f'<div class="idx">{_flag(code, "idx-wm")}{head}{pill}</div>'
               f'<div class="idx-val">{num(q["price"])}<span>{t("today")}</span></div>'
               f'<div class="idx-spark">{sparkline(q["spark"], c["good"] if up else c["bad"], h=52)}</div>')
        else:
            md(f'<div class="idx">{_flag(code, "idx-wm")}{head}</div><div class="idx-val">–</div>')
        md(f'<div class="idx-hint">{T("open_mkt")} →</div>')
        st.button(f"{name} · {T('open_mkt')}", key=f"open_idx_{code}", on_click=_open_mkt, args=(code,))


def _row_html(sym, q):
    name = data.universe().get(sym, (sym,))[0]
    cur = CURRENCY_OF[data.market_of(sym)]
    digits = 0 if cur == "LAK" else 2
    return (f'<tr><td><span class="sym">{esc(sym)}</span> <span class="co">{esc(name)}</span></td>'
            f'<td>{money(q["price"], cur, digits) if q else "–"}</td>'
            f'<td>{change_html(q["chg"] if q else None)}</td></tr>')


TEXT = {
    "mkts": {"lo": "ຕະຫຼາດມື້ນີ້", "en": "Markets today"},
    "hot": {"lo": "ຮຸ້ນເດັ່ນ", "en": "Hot stocks"},
    "col_trend": {"lo": "ແນວໂນ້ມ", "en": "Trend"},
    "tools": {"lo": "ເຄື່ອງມືຍອດນິຍົມ", "en": "Popular tools"},
    "t_rank": {"lo": "ຈັດອັນດັບຮຸ້ນລາວ", "en": "LSX ranking"},
    "t_rank_s": {"lo": "ພອດທີ່ເລືອກຮຸ້ນຄະແນນສູງ ພ້ອມທົດສອບຍ້ອນຫຼັງ", "en": "Top-scored picks with a backtest"},
    "t_dca": {"lo": "ຈຳລອງ DCA", "en": "DCA simulator"},
    "t_dca_s": {"lo": "ຊື້ທຸກເດືອນ ມາຮອດວັນນີ້ໄດ້ເທົ່າໃດ", "en": "Buy monthly — what would it be today?"},
    "t_goal": {"lo": "ວາງແຜນເປົ້າໝາຍ", "en": "Goal planner"},
    "t_goal_s": {"lo": "ກະສຽນ, ຮຽນຕໍ່, ຫຼື ຄວາມຝັນຂອງທ່ານ", "en": "Retirement, education or a dream"},
    "my_level": {"lo": "ລະດັບນັກລົງທຶນຂອງທ່ານ", "en": "Your investor level"},
    "level_n": {"lo": "ລະດັບ {n} / 5", "en": "Level {n} / 5"},
    "no_level": {"lo": "ຍັງບໍ່ໄດ້ປະເມີນ", "en": "Not assessed yet"},
    "no_level_s": {"lo": "ເຮັດແບບປະເມີນ 2 ນາທີ ເພື່ອຮູ້ວ່າເໝາະກັບພອດແບບໃດ", "en": "Take the 2-minute quiz to find a fitting portfolio"},
    "do_quiz": {"lo": "ເຮັດແບບປະເມີນ", "en": "Take the quiz"},
    "see_plan": {"lo": "ເບິ່ງພອດຂອງຂ້ອຍ", "en": "View my portfolio"},
    "open_mkt": {"lo": "ເບິ່ງກາຟເຕັມ", "en": "Open full chart"},
    "watch_t": {"lo": "ຮຸ້ນທີ່ຂ້ອຍຕິດຕາມ", "en": "My watchlist"},
    "watch_empty": {"lo": "ຍັງບໍ່ມີຮຸ້ນທີ່ຕິດຕາມ. ເປີດໜ້າວິເຄາະຮຸ້ນ ແລ້ວກົດ ☆ ຕິດຕາມ ເພື່ອໃຫ້ມາສະແດງຢູ່ນີ້.",
                    "en": "No stocks yet. Open a stock's analysis page and tap ☆ Watch to see it here."},
    "watch_go": {"lo": "ໄປໜ້າວິເຄາະຮຸ້ນ", "en": "Go to stock analysis"},
    "econ_t": {"lo": "ປະຕິທິນເສດຖະກິດສະຫະລັດ", "en": "US economic calendar"},
    "econ_s": {"lo": "ເຫດການທີ່ມັກເຮັດໃຫ້ຕະຫຼາດທົ່ວໂລກເໜັງຕີງ", "en": "Events that tend to move markets worldwide"},
    "ev_fomc": {"lo": "Fed ປະກາດອັດຕາດອກເບ້ຍ (FOMC)", "en": "Fed interest-rate decision (FOMC)"},
    "ev_fomc_s": {"lo": "ພ້ອມປະທານ Fed ແຖຫຼງຂ່າວ", "en": "Followed by the Fed Chair's press conference"},
    "ev_nfp": {"lo": "ລາຍງານການຈ້າງງານ (Non-Farm Payrolls)", "en": "Jobs report (Non-Farm Payrolls)"},
    "ev_nfp_s": {"lo": "ລວມອັດຕາການຫວ່າງງານ", "en": "Includes the unemployment rate"},
    "ev_today": {"lo": "ມື້ນີ້", "en": "Today"},
    "ev_days": {"lo": "ອີກ {n} ວັນ", "en": "in {n} days"},
    "ev_approx": {"lo": "ປະມານ", "en": "approx."},
    "ev_ago": {"lo": "{n} ວັນກ່ອນ", "en": "{n} days ago"},
    "ev_click": {"lo": "ເບິ່ງລາຍລະອຽດ", "en": "View details"},
    "full_cal": {"lo": "ເບິ່ງປະຕິທິນເຕັມ", "en": "Full calendar"},
    "cal_intro": {"lo": "ວັນປະຊຸມ Fed ທັງປີນີ້ ແລະ ປີໜ້າ, ແລະ ລາຍງານການຈ້າງງານ 6 ເດືອນກ່ອນ ຫາ 12 ເດືອນຂ້າງໜ້າ. ເຫດການທີ່ຜ່ານມາແລ້ວສະແດງຜົນຈິງ.",
                  "en": "Fed meetings for this year and next, plus jobs reports from 6 months back to 12 months ahead. Past events show the actual result."},
    "cal_ev": {"lo": "ເຫດການ", "en": "Event"},
    "cal_res": {"lo": "ຜົນ / ສະຖານະ", "en": "Result / status"},
    "d_na": {"lo": "ດຶງຂໍ້ມູນບໍ່ໄດ້ໃນຕອນນີ້ ລອງໃໝ່ພາຍຫຼັງ", "en": "Could not load the data right now — try again later"},
    "d_why_fomc": {"lo": "Fed ປະຊຸມກຳນົດອັດຕາດອກເບ້ຍນະໂຍບາຍ 8 ຄັ້ງຕໍ່ປີ. ດອກເບ້ຍສູງຂຶ້ນມັກກົດດັນລາຄາຮຸ້ນ, ຫຼຸດລົງມັກໜູນລາຄາຮຸ້ນ.",
                   "en": "The Fed sets its policy rate 8 times a year. Higher rates tend to weigh on stocks; cuts tend to support them."},
    "d_range": {"lo": "ອັດຕາດອກເບ້ຍນະໂຍບາຍປັດຈຸບັນ", "en": "Current policy rate"},
    "d_effr": {"lo": "ອັດຕາຕົວຈິງ (EFFR) {v}%", "en": "Effective rate (EFFR) {v}%"},
    "d_lean": {"lo": "ຕະຫຼາດຄາດວ່າ", "en": "Market expects"},
    "lean_cut": {"lo": "ອາດຫຼຸດດອກເບ້ຍ", "en": "A possible cut"},
    "lean_hold": {"lo": "ອາດຄົງທີ່", "en": "Likely a hold"},
    "lean_hike": {"lo": "ອາດເພີ່ມດອກເບ້ຍ", "en": "A possible hike"},
    "d_lean_sub": {"lo": "ຕົ໋ວເງິນຄັງ 3 ເດືອນ {b}% · ສ່ວນຕ່າງ {g} bp", "en": "3-month T-bill {b}% · gap {g} bp"},
    "d_lean_note": {"lo": "ຄ່າປະມານຂອງເວັບໄຊນີ້: ຖ້າອັດຕາຕົ໋ວເງິນຄັງ 3 ເດືອນ ຕ່ຳກວ່າ EFFR ຫຼາຍກວ່າ 0.20% ຖືວ່າຕະຫຼາດຄາດວ່າຈະຫຼຸດ, ສູງກວ່າ 0.20% ຖືວ່າຄາດວ່າຈະເພີ່ມ. ບໍ່ແມ່ນການຄາດການທາງການ ແລະ ບໍ່ແມ່ນ CME FedWatch.",
                    "en": "Our own estimate: a 3-month T-bill more than 0.20% below the EFFR reads as an expected cut, more than 0.20% above as an expected hike. Not an official forecast and not CME FedWatch."},
    "d_chart_rate": {"lo": "ຊ່ວງອັດຕາດອກເບ້ຍນະໂຍບາຍ ຕັ້ງແຕ່ 2024", "en": "Policy-rate target range since 2024"},
    "d_hist": {"lo": "ຜົນການປະຊຸມທີ່ຜ່ານມາ", "en": "Recent decisions"},
    "d_col_date": {"lo": "ວັນທີ", "en": "Date"},
    "d_col_dec": {"lo": "ການຕັດສິນ", "en": "Decision"},
    "d_col_rng": {"lo": "ຊ່ວງອັດຕາຫຼັງປະຊຸມ", "en": "Range after"},
    "dec_cut": {"lo": "ຫຼຸດ {n} bp", "en": "Cut {n} bp"},
    "dec_hike": {"lo": "ເພີ່ມ {n} bp", "en": "Hike {n} bp"},
    "dec_hold": {"lo": "ຄົງທີ່", "en": "Hold"},
    "d_ctx": {"lo": "ຂໍ້ມູນທີ່ Fed ໃຊ້ປະກອບການຕັດສິນ", "en": "What the Fed is watching"},
    "d_unrate": {"lo": "ອັດຕາການຫວ່າງງານ", "en": "Unemployment rate"},
    "d_cpi": {"lo": "ເງິນເຟີ້ (CPI ທຽບປີກ່ອນ)", "en": "Inflation (CPI, year on year)"},
    "d_src_fed": {"lo": "ແຫຼ່ງ: NY Fed Markets API · BLS Public Data API · ^IRX ຈາກ Yahoo Finance",
                  "en": "Sources: NY Fed Markets API · BLS Public Data API · ^IRX from Yahoo Finance"},
    "d_why_nfp": {"lo": "ລາຍງານຕະຫຼາດແຮງງານສະຫະລັດ ອອກທຸກເດືອນ. ຕົວເລກດີກວ່າຄາດ = ເສດຖະກິດແຂງແຮງ ແຕ່ອາດເຮັດໃຫ້ Fed ຊັກຊ້າການຫຼຸດດອກເບ້ຍ.",
                  "en": "The monthly US labour-market report. A strong number means a solid economy, but can make the Fed slower to cut."},
    "d_nfp_last": {"lo": "ຕຳແໜ່ງງານທີ່ເພີ່ມ (ເດືອນຫຼ້າສຸດ)", "en": "Jobs added (latest month)"},
    "d_vs_prev": {"lo": "{v} ຈາກເດືອນກ່ອນ", "en": "{v} vs the month before"},
    "d_avg3": {"lo": "ສະເລ່ຍ 3 ເດືອນ", "en": "3-month average"},
    "d_bench": {"lo": "ໃຊ້ເປັນເກນທຽບ", "en": "Used as a benchmark"},
    "d_no_consensus": {"lo": "ຕົວເລກຄາດການຂອງນັກວິເຄາະ (consensus) ບໍ່ມີແຫຼ່ງຟຣີໃຫ້ດຶງ, ຈຶ່ງໃຊ້ຄ່າສະເລ່ຍ 3 ເດືອນເປັນເກນທຽບແທນ.",
                       "en": "Analyst consensus forecasts are not available from a free source, so the 3-month average is shown as the benchmark instead."},
    "d_nfp_chart": {"lo": "ຕຳແໜ່ງງານທີ່ເພີ່ມ / ຫຼຸດ ແຕ່ລະເດືອນ (ພັນຕຳແໜ່ງ)", "en": "Jobs added / lost each month (thousands)"},
    "d_col_month": {"lo": "ເດືອນ", "en": "Month"},
    "d_col_pay": {"lo": "ຕຳແໜ່ງງານ", "en": "Payrolls"},
    "d_src_bls": {"lo": "ແຫຼ່ງ: BLS Public Data API (ຂໍ້ມູນເດືອນຫຼ້າສຸດເປັນຕົວເລກເບື້ອງຕົ້ນ ອາດຖືກປັບ)",
                  "en": "Source: BLS Public Data API (the latest months are preliminary and may be revised)"},
    "econ_note": {"lo": "ວັນ Fed ຈາກ federalreserve.gov · ວັນລາຍງານການຈ້າງງານເປັນວັນໂດຍປະມານ (ວັນສຸກທຳອິດຂອງເດືອນ) — ວັນທາງການ ແລະ ວັນປະກາດເງິນເຟີ້ (CPI) ເບິ່ງທີ່",
                  "en": "Fed dates from federalreserve.gov · jobs-report dates are estimates (first Friday of the month) — for official dates and CPI release days see"},
    "foot_credits": {"lo": "ແຫຼ່ງຂໍ້ມູນ: ລາຄາ/ຂ່າວຈາກ Yahoo Finance · ຮຸ້ນລາວຈາກ LSX · ວັນປະຊຸມ Fed ຈາກ federalreserve.gov · ດອກເບ້ຍຈາກ NY Fed · ຕະຫຼາດແຮງງານ/ເງິນເຟີ້ຈາກ BLS. ວັນລາຍງານການຈ້າງງານເປັນວັນໂດຍປະມານ (ວັນສຸກທຳອິດຂອງເດືອນ) — ວັນທາງການເບິ່ງທີ່",
                     "en": "Data: prices and news from Yahoo Finance · Lao stocks from LSX · Fed dates from federalreserve.gov · rates from the NY Fed · labour and inflation data from BLS. Jobs-report dates are estimates (first Friday of the month) — official dates at"},
    "foot_sent": {"lo": "ຄວາມຮູ້ສຶກຕະຫຼາດ:", "en": "Market sentiment:"},
    "econ_na": {"lo": "ຍັງດຶງປະຕິທິນບໍ່ໄດ້", "en": "Could not load the calendar"},
    "news_t": {"lo": "ຂ່າວຕະຫຼາດຕ່າງປະເທດ", "en": "Global market news"},
    "news_na": {"lo": "ຍັງດຶງຂ່າວບໍ່ໄດ້", "en": "Could not load news"},
    "fg_title": {"lo": "ຄວາມຮູ້ສຶກຂອງຕະຫຼາດ", "en": "Market sentiment"},
    "fg_xfear": {"lo": "ຢ້ານຫຼາຍ", "en": "Extreme fear"},
    "fg_fear": {"lo": "ຢ້ານ", "en": "Fear"},
    "fg_neutral": {"lo": "ເປັນກາງ", "en": "Neutral"},
    "fg_greed": {"lo": "ໂລບ", "en": "Greed"},
    "fg_xgreed": {"lo": "ໂລບຫຼາຍ", "en": "Extreme greed"},
    "fg_1d": {"lo": "ມື້ກ່ອນ", "en": "Prev. close"},
    "fg_1w": {"lo": "1 ອາທິດກ່ອນ", "en": "1 week ago"},
    "fg_1m": {"lo": "1 ເດືອນກ່ອນ", "en": "1 month ago"},
    "fg_src_cnn": {"lo": "ແຫຼ່ງ: CNN Fear &amp; Greed Index · {d}", "en": "Source: CNN Fear &amp; Greed Index · {d}"},
    "fg_src_own": {"lo": "ຄຳນວນເອງຈາກດັດຊະນີ · ໂມເມັນຕຳ {m} · ຄວາມແຮງ {s} · ຄວາມຜັນຜວນ {v} · {d}",
                   "en": "Our own score from the index · momentum {m} · strength {s} · volatility {v} · {d}"},
    "fg_na": {"lo": "ຍັງຄຳນວນບໍ່ໄດ້ (ຂໍ້ມູນບໍ່ພໍ)", "en": "Not available (not enough data)"},
    "back": {"lo": "ກັບໜ້າຫຼັກ", "en": "Back to home"},
    "asof": {"lo": "ຂໍ້ມູນເຖິງ {d}", "en": "Data as of {d}"},
    "r_ret": {"lo": "ຜົນຕອບແທນໃນຊ່ວງນີ້", "en": "Return over this range"},
    "hi52": {"lo": "ສູງສຸດໃນ 52 ອາທິດ", "en": "52-week high"},
    "lo52": {"lo": "ຕ່ຳສຸດໃນ 52 ອາທິດ", "en": "52-week low"},
    "mdd": {"lo": "ການຫຼຸດລົງສູງສຸດໃນຊ່ວງນີ້", "en": "Max drawdown in range"},
    "from_hi": {"lo": "ຕ່ຳກວ່າຈຸດສູງສຸດ {p}", "en": "{p} below the high"},
    "from_lo": {"lo": "ສູງກວ່າຈຸດຕ່ຳສຸດ {p}", "en": "{p} above the low"},
    "stocks_in": {"lo": "ຮຸ້ນໃນຕະຫຼາດນີ້", "en": "Stocks in this market"},
    "th_note": {"lo": "ດັດຊະນີ SET (ຈຸດ) · ແຫຼ່ງຂໍ້ມູນຟຣີມີຂໍ້ມູນລາຍວັນສະເພາະປະມານ 1 ເດືອນຫຼ້າສຸດ",
                "en": "SET index (points) · the free source only has about the last month of daily data"},
    "no_series": {"lo": "ຍັງໂຫຼດຂໍ້ມູນດັດຊະນີນີ້ບໍ່ໄດ້", "en": "Could not load this index"},
}
T = tx.make(TEXT)


def _index_strip(c, quotes, lao_syms):
    """แถบตลาด: 3 ดัชนี การ์ดขาวเหมือนกันทุกใบ แยกประเทศด้วยธงชาติ"""
    k1, k2, k3 = st.columns(3)
    with k1:
        _index_card("card_idx_la", "LA", "LSX Composite", t("pf_market_LA"), _lao_index_quote())
    with k2:
        _index_card("card_idx_us", "US", "S&amp;P 500", t("pf_market_US"), quotes.get(INDEX_US))
    with k3:
        _index_card("card_idx_th", "TH", "SET", t("pf_market_TH"), data.set_quote())


def _hot_row(sym, q, c):
    name = data.universe().get(sym, (sym,))[0]
    cur = CURRENCY_OF[data.market_of(sym)]
    digits = 0 if cur == "LAK" else 2
    col = c["good"] if q and q["chg"] >= 0 else c["bad"]
    spark = sparkline(q["spark"], col, w=90, h=28, fill=False) if q and q.get("spark") else ""
    return (f'<tr><td><span class="sym">{esc(sym)}</span> <span class="co">{esc(name)}</span></td>'
            f'<td class="trend">{spark}</td>'
            f'<td>{money(q["price"], cur, digits) if q else "–"}</td>'
            f'<td>{_pill(q["chg"]) if q else "–"}</td></tr>')


def _pill(chg):
    up = chg >= 0
    return f'<span class="chg-pill {"up" if up else "dn"}">{"▲" if up else "▼"} {pct(abs(chg), digits=2)}</span>'


# ---------- รายการหุ้นที่ติดตาม ----------
def _watchlist(quotes, c):
    syms = watch.get()
    with st.container(key="card_watch"):
        md(f'<div class="card-title">★ {T("watch_t")}</div>')
        if not syms:
            md(f'<p class="muted" style="margin:.4rem 0 .8rem">{T("watch_empty")}</p>')
            st.button(T("watch_go"), key="watch_go", on_click=goto, args=("page_valuation",), width="stretch")
            return
        body = "".join(_hot_row(x, quotes.get(x), c) for x in syms)
        md(f'<div class="tbl-wrap"><table class="tbl"><tbody>{body}</tbody></table></div>')
        st.pills(t("open_stock"), syms, key="watch_pick", on_change=_pick_watch, label_visibility="collapsed")


def _pick_watch():
    if st.session_state.get("watch_pick"):
        goto("page_valuation", st.session_state.watch_pick)
        st.session_state.watch_pick = None


# ---------- ปฏิทินเศรษฐกิจสหรัฐฯ ----------
def _when(days):
    if days == 0:
        return T("ev_today")
    return T("ev_days", n=days) if days > 0 else T("ev_ago", n=-days)


def _econ():
    with st.container(key="card_econ"):
        md(f'<div class="card-title">{T("econ_t")}</div><div class="muted">{T("econ_s")}</div>')
        try:
            ev = econ.upcoming(n=4)
        except Exception:
            ev = []
        if not ev:
            md(f'<p class="muted">{T("econ_na")}</p>')
            return
        for i, e in enumerate(ev):
            d = e["date"]
            approx = f'<em>{T("ev_approx")}</em>' if e["approx"] else ""
            icon = "account_balance" if e["key"] == "fomc" else "work"
            with st.container(key=f"ev_row_{i}"):
                md(f'<div class="ev {e["key"]}"><div class="ev-d"><b>{d.day}</b><span>{d.strftime("%m/%y")}</span></div>'
                   f'<div class="ev-b"><div class="ev-n"><span class="material-symbols-rounded">{icon}</span>{T("ev_" + e["key"])}</div>'
                   f'<div class="ev-s">{T("ev_" + e["key"] + "_s")} · {d.strftime("%d/%m/%Y")}</div></div>'
                   f'<div class="ev-w">{_when(e["days"])}{approx}</div>'
                   f'<span class="ev-go material-symbols-rounded">chevron_right</span></div>')
                if st.button(f'{T("ev_" + e["key"])} · {T("ev_click")}', key=f"ev_btn_{i}"):
                    (_dlg_fomc if e["key"] == "fomc" else _dlg_nfp)(e)
        if st.button(f':material/calendar_month: {T("full_cal")}', key="ev_full", width="stretch"):
            _dlg_cal()


def _stat(label, value, sub=""):
    return f'<div class="dl-st"><span>{label}</span><b>{value}</b><em>{sub}</em></div>'


def _decision(bp):
    return T("dec_hold") if bp == 0 else T("dec_cut" if bp < 0 else "dec_hike", n=abs(bp))


def _fomc_body(e):
    import plotly.graph_objects as go
    from views.stock import PLOT_CFG
    c = theme.tokens()
    rates = econ.fed_rates()
    if not rates:
        st.info(T("d_na"))
        return
    _, lo, hi, effr = rates[-1]
    lean = econ.market_lean()
    lean_txt = T("lean_" + lean["lean"]) if lean else "–"
    lean_sub = T("d_lean_sub", b=f'{lean["bill"]:.2f}', g=f'{lean["gap"]:+d}') if lean else ""
    md(f'<div class="dl-head"><span class="material-symbols-rounded">account_balance</span><div>'
       f'<div class="dl-date">{e["date"].strftime("%d/%m/%Y")} · {_when(e["days"])}</div>'
       f'<div class="muted">{T("d_why_fomc")}</div></div></div>'
       f'<div class="dl-stats">{_stat(T("d_range"), f"{lo:.2f}–{hi:.2f}%", T("d_effr", v=f"{effr:.2f}"))}'
       f'{_stat(T("d_lean"), lean_txt, lean_sub)}'
       f'</div>')
    if lean:
        md(f'<p class="dl-note">{T("d_lean_note")}</p>')
    # กราฟช่วงเป้าหมายดอกเบี้ย
    xs = [r[0] for r in rates]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=[r[1] for r in rates], mode="lines", line=dict(width=0, shape="hv"),
                             hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(x=xs, y=[r[2] for r in rates], mode="lines", fill="tonexty", fillcolor=_rgba(c["accent"], .14),
                             line=dict(color=c["accent"], width=2, shape="hv"), name=T("d_range"),
                             customdata=[r[1] for r in rates],
                             hovertemplate="%{x|%d/%m/%Y}<br><b>%{customdata:.2f}–%{y:.2f}%</b><extra></extra>"))
    theme.plot_layout(fig, height=220, legend=False)
    fig.update_layout(hovermode="x", margin=dict(l=44, r=10, t=10, b=28))
    fig.update_yaxes(ticksuffix="%")
    md(f'<div class="dl-sec">{T("d_chart_rate")}</div>')
    st.plotly_chart(fig, theme=None, config=PLOT_CFG, width="stretch")
    # ผลประชุมที่ผ่านมา
    hist = econ.fomc_history(6)
    if hist:
        rows = "".join(f'<tr><td>{h["date"].strftime("%d/%m/%Y")}</td>'
                       f'<td><span class="dec {"cut" if h["bp"] < 0 else "hike" if h["bp"] > 0 else "hold"}">{_decision(h["bp"])}</span></td>'
                       f'<td>{h["lo"]:.2f}–{h["hi"]:.2f}%</td></tr>' for h in hist)
        md(f'<div class="dl-sec">{T("d_hist")}</div><div class="tbl-wrap"><table class="tbl"><thead><tr>'
           f'<th>{T("d_col_date")}</th><th>{T("d_col_dec")}</th><th>{T("d_col_rng")}</th></tr></thead><tbody>{rows}</tbody></table></div>')
    # ข้อมูลที่ Fed ใช้ตัดสินใจ
    pc, cpi = econ.payroll_changes(1), econ.cpi_yoy()
    ctx = ""
    if pc and pc[-1][2] is not None:
        ctx += _stat(T("d_unrate"), f"{pc[-1][2]:.1f}%", pc[-1][0].strftime("%m/%Y"))
    if cpi:
        ctx += _stat(T("d_cpi"), f"{cpi[1]:.1f}%", cpi[0].strftime("%m/%Y"))
    if ctx:
        md(f'<div class="dl-sec">{T("d_ctx")}</div><div class="dl-stats">{ctx}</div>')
    md(f'<div class="fg-src">{T("d_src_fed")} · <a href="{econ.FED_URL}" target="_blank" rel="noopener">federalreserve.gov</a></div>')


def _nfp_body(e):
    import plotly.graph_objects as go
    from views.stock import PLOT_CFG
    c = theme.tokens()
    pc = econ.payroll_changes(13)
    if not pc:
        st.info(T("d_na"))
        return
    m, chg, ur = pc[-1]
    avg3 = sum(x[1] for x in pc[-3:]) / min(3, len(pc))
    prev_ur = pc[-2][2] if len(pc) > 1 else None
    ur_sub = T("d_vs_prev", v=f"{ur - prev_ur:+.1f}") if ur is not None and prev_ur is not None else ""
    md(f'<div class="dl-head"><span class="material-symbols-rounded">work</span><div>'
       f'<div class="dl-date">{e["date"].strftime("%d/%m/%Y")} ({T("ev_approx")}) · {_when(e["days"])}</div>'
       f'<div class="muted">{T("d_why_nfp")}</div></div></div>'
       f'<div class="dl-stats">{_stat(T("d_nfp_last"), f"{chg:+,.0f}K", m.strftime("%m/%Y"))}'
       f'{_stat(T("d_unrate"), f"{ur:.1f}%" if ur is not None else "–", ur_sub)}'
       f'{_stat(T("d_avg3"), f"{avg3:+,.0f}K", T("d_bench"))}</div>'
       f'<p class="dl-note">{T("d_no_consensus")}</p>')
    fig = go.Figure(go.Bar(x=[x[0] for x in pc], y=[x[1] for x in pc], marker_color=[c["good"] if x[1] >= 0 else c["bad"] for x in pc],
                           marker_cornerradius=4, hovertemplate="%{x|%m/%Y}<br><b>%{y:+,.0f}K</b><extra></extra>"))
    theme.plot_layout(fig, height=220, legend=False)
    fig.update_layout(margin=dict(l=44, r=10, t=10, b=28), bargap=.35)
    fig.update_xaxes(tickformat="%m/%y")
    md(f'<div class="dl-sec">{T("d_nfp_chart")}</div>')
    st.plotly_chart(fig, theme=None, config=PLOT_CFG, width="stretch")
    rows = "".join(f'<tr><td>{x[0].strftime("%m/%Y")}</td><td>{x[1]:+,.0f}K</td>'
                   f'<td>{"–" if x[2] is None else f"{x[2]:.1f}%"}</td></tr>' for x in pc[::-1][:6])
    md(f'<div class="tbl-wrap"><table class="tbl"><thead><tr><th>{T("d_col_month")}</th><th>{T("d_col_pay")}</th>'
       f'<th>{T("d_unrate")}</th></tr></thead><tbody>{rows}</tbody></table></div>'
       f'<div class="fg-src">{T("d_src_bls")} · <a href="{econ.BLS_URL}empsit.htm" target="_blank" rel="noopener">bls.gov</a></div>')


def _cal_body():
    today = econ.date.today()
    hist = {h["date"]: h for h in econ.fomc_history(20)}
    pay = {x[0]: x for x in econ.payroll_changes(24)}
    rows = ""
    for e in econ.full_calendar(today):
        d, past = e["date"], e["days"] < 0
        if e["key"] == "fomc":
            h = hist.get(d)
            res = (f'<span class="dec {"cut" if h["bp"] < 0 else "hike" if h["bp"] > 0 else "hold"}">{_decision(h["bp"])}</span> '
                   f'{h["lo"]:.2f}–{h["hi"]:.2f}%') if h else (_when(e["days"]) if not past else "–")
        else:
            p = pay.get(e["ref"])
            res = (f'{p[1]:+,.0f}K · {T("d_unrate")} {p[2]:.1f}%' if p and p[2] is not None else
                   (_when(e["days"]) if not past else "–"))
        approx = f' <em class="ev-ap">{T("ev_approx")}</em>' if e["approx"] else ""
        cls = "past" if past else "next" if e["days"] <= 31 else ""
        rows += (f'<tr class="{cls}"><td>{d.strftime("%d/%m/%Y")}{approx}</td><td>{T("ev_" + e["key"])}</td>'
                 f'<td>{res}</td></tr>')
    md(f'<p class="muted">{T("cal_intro")}</p><div class="tbl-wrap cal-tbl"><table class="tbl"><thead><tr>'
       f'<th>{T("d_col_date")}</th><th>{T("cal_ev")}</th><th>{T("cal_res")}</th></tr></thead><tbody>{rows}</tbody></table></div>'
       f'<div class="fg-src">{T("econ_note")} <a href="{econ.FED_URL}" target="_blank" rel="noopener">Fed</a> · '
       f'<a href="{econ.BLS_URL}" target="_blank" rel="noopener">BLS</a></div>')


def _dlg_fomc(e):
    st.dialog(T("ev_fomc"), width="large")(_fomc_body)(e)


def _dlg_nfp(e):
    st.dialog(T("ev_nfp"), width="large")(_nfp_body)(e)


def _dlg_cal():
    st.dialog(T("full_cal"), width="large")(_cal_body)()


# ---------- ข่าวตลาดต่างประเทศ ----------
@st.cache_data(ttl=1800, show_spinner=False)
def _market_news(limit=7):
    import yfinance as yf
    seen, out = set(), []
    for sym in ("^GSPC", "^IXIC", "^DJI", "SPY"):
        try:
            items = data._news(yf.Ticker(sym), limit=10)
        except Exception:
            items = []
        for it in items:
            if it["title"] not in seen:
                seen.add(it["title"])
                out.append(it)
    out = sorted(out, key=lambda x: x["date"], reverse=True)
    with_img = [x for x in out if x.get("img")]                 # ข่าวที่มีรูปขึ้นก่อน
    return (with_img + [x for x in out if not x.get("img")])[:limit]


def _bg(url):
    """รูปพื้นหลัง + สีสำรอง (ถ้ารูปโหลดไม่ได้ก็ยังเห็นกล่องสีสวยๆ ไม่ใช่รูปแตก)"""
    fb = "linear-gradient(135deg, color-mix(in srgb, var(--accent) 30%, var(--surface2)), var(--surface2))"
    return f"background-image:url('{esc(url)}'), {fb}" if url else f"background-image:{fb}"


def _news():
    with st.container(key="card_news"):
        md(f'<div class="card-title">{T("news_t")}</div>')
        items = _market_news()
        if not items:
            md(f'<p class="muted">{T("news_na")}</p>')
            return
        f, rest = items[0], items[1:]
        summ = esc(f.get("summary") or "")
        summ = summ[:220] + "…" if len(summ) > 220 else summ
        html = (f'<div class="nw"><a class="nw-feat" href="{esc(f["url"])}" target="_blank" rel="noopener">'
                f'<div class="nw-img" style="{_bg(f.get("img"))}"></div><div class="nw-body">'
                f'<div class="nm">{esc(f["publisher"])} · {esc(f["date"])}</div><div class="nt">{esc(f["title"])}</div>'
                f'<div class="nw-sum">{summ}</div></div></a><div class="nw-grid">')
        for n in rest:
            html += (f'<a class="nw-item" href="{esc(n["url"])}" target="_blank" rel="noopener">'
                     f'<div class="nw-th" style="{_bg(n.get("thumb") or n.get("img"))}"></div><div>'
                     f'<div class="nt">{esc(n["title"])}</div><div class="nm">{esc(n["publisher"])} · {esc(n["date"])}</div></div></a>')
        md(html + "</div></div>")


# ---------- แผนที่ความร้อน 3 ตลาด (ราคาปิดล่าสุด) ----------
def _heat():
    keep("hm_mkt", "LA")
    md(f"<style>{heatmap.CSS}{heatmap.CSS3}</style>")
    with st.container(key="card_heat"):
        h1, h2 = st.columns([1, 1], vertical_alignment="center")
        h1.markdown(f'<div class="card-title">{heatmap.T("t3_title")}</div>', unsafe_allow_html=True)
        mkt = h2.segmented_control("hm", ["LA", "US", "TH"], key="hm_mkt", label_visibility="collapsed",
                                   format_func=lambda m: {"LA": "LSX", "US": "S&P 500", "TH": "SET50"}[m]) or "LA"
        md(f'<div class="muted" style="margin-top:-.3rem">{heatmap.T("t3_sub")}</div>')
        d = heatmap.today(mkt)
        if not d:
            md(f'<p class="muted">{T("no_series")}</p>')
            return
        md(heatmap.static_html(mkt, d))


# ---------- เข็มวัดความรู้สึกตลาด (กลัว ↔ โลภ) ----------
FG_COLORS = (("xfear", 0, 25, "#D94841"), ("fear", 25, 45, "#F08C4A"), ("neutral", 45, 55, "#C9C2B2"),
             ("greed", 55, 75, "#8CC97B"), ("xgreed", 75, 100, "#2E9E62"))


def _fg_color(score):
    return next(col for _, lo, hi, col in FG_COLORS if score < hi or hi == 100)


def _arc(a0, a1, r=88, cx=110, cy=112):
    import math
    p = lambda a: (cx + r * math.cos(math.radians(180 - a * 1.8)), cy - r * math.sin(math.radians(180 - a * 1.8)))
    (x0, y0), (x1, y1) = p(a0), p(a1)
    return f"M{x0:.1f},{y0:.1f} A{r},{r} 0 0 1 {x1:.1f},{y1:.1f}"


def _gauge_svg(score):
    """มาตรวัดสไตล์ Apple: ราวโค้งไล่สีบางๆ + ส่วนที่เติมตามค่า + ปุ่มกลมสีขาวเกาะบนราว + เข็มเส้นบางจากแกนกลาง
    เข็ม/ปุ่มสวิงแบบสปริงจาก "มุมเดิม" ไปมุมใหม่ (จำมุมเดิมไว้ใน session) · สลับชื่อ animation (sw0/sw1)
    ทุกครั้งที่วาด เพื่อให้เบราว์เซอร์เล่นใหม่เมื่อกดเปลี่ยนตลาด"""
    import math
    stops = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in
                    ((0, "#E5484D"), (.27, "#F5873B"), (.5, "#E8C547"), (.73, "#8FD07C"), (1, "#2EA66A")))
    d = "M22,112 A88,88 0 0 1 198,112"
    ticks = ""
    for v in range(0, 101, 5):
        a_ = math.radians(180 - v * 1.8)
        major = v % 25 == 0
        r0, r1 = (70, 77) if major else (73, 77)
        ticks += (f'<line class="{"m" if major else ""}" x1="{110 + r0 * math.cos(a_):.1f}" y1="{112 - r0 * math.sin(a_):.1f}" '
                  f'x2="{110 + r1 * math.cos(a_):.1f}" y2="{112 - r1 * math.sin(a_):.1f}"/>')
    labels = "".join(f'<text x="{x}" y="{y}">{v}</text>' for v, x, y in ((0, 22, 129), (100, 198, 129)))
    ang = (score - 50) * 1.8
    frm = st.session_state.get("fg_ang", -90.0)
    sign = (ang > frm) - (ang < frm)
    flip = st.session_state["fg_flip"] = 1 - st.session_state.get("fg_flip", 0)
    st.session_state["fg_ang"] = ang
    pf, pt = (frm / 1.8 + 50), score
    sty = f'--pf:{max(pf, 0.01):.1f};--pt:{max(pt, 0.01):.1f}'
    return (f'<svg class="fg-svg" viewBox="0 0 220 132" aria-hidden="true">'
            f'<defs><linearGradient id="fgG" gradientUnits="userSpaceOnUse" x1="22" y1="0" x2="198" y2="0">{stops}</linearGradient></defs>'
            f'<path class="fg-arc fg-trk" d="{d}" stroke="url(#fgG)"/>'
            f'<path class="fg-arc fg-glow fg-fill sw{flip}" d="{d}" pathLength="100" stroke="url(#fgG)" style="{sty}"/>'
            f'<path class="fg-arc fg-fill sw{flip}" d="{d}" pathLength="100" stroke="url(#fgG)" style="{sty}"/>'
            f'<g class="fg-tk">{ticks}{labels}</g>'
            f'<g class="fg-needle sw{flip}" style="--a:{ang:.1f}deg;--f:{frm:.1f}deg;--s:{sign}">'
            f'<line class="fg-nd" x1="110" y1="119" x2="110" y2="50"/>'
            f'<circle class="fg-knob" cx="110" cy="24" r="9.5"/><circle class="fg-kdot" cx="110" cy="24" r="4.6"/></g>'
            f'<circle cx="110" cy="112" r="8" class="fg-hub"/><circle cx="110" cy="112" r="2.8" class="fg-dot"/></svg>')


def _fear_greed():
    keep("fg_mkt", "US")
    with st.container(key="card_fg"):
        md(f'<div class="card-title">{T("fg_title")}</div>')
        mkt = st.segmented_control("fg", ["US", "LA", "TH"], key="fg_mkt", label_visibility="collapsed",
                                   format_func=lambda m: {"US": "S&P 500", "LA": "LSX", "TH": "SET50"}[m]) or "US"
        res, src = None, ""
        try:
            if mkt == "US":
                res = sentiment.cnn()
                if res:
                    src = T("fg_src_cnn", d=res["date"])
            if res is None:
                res = sentiment.own(_index_series(mkt))
                if res:
                    p = res["parts"]
                    src = T("fg_src_own", m=f'{p["mom"]:.0f}', s=f'{p["strength"]:.0f}', v=f'{p["vol"]:.0f}', d=res["date"])
        except Exception:
            res = None
        if not res:
            md(f'<p class="muted">{T("fg_na")}</p>')
            return
        sc = res["score"]
        prev = "".join(
            f'<div><span>{T("fg_" + k)}</span><b><i style="background:{_fg_color(v)}"></i>{v:.0f}</b>'
            f'<em>{T("fg_" + sentiment.band(v))}</em></div>'
            for k, v in res["prev"].items() if k != "1y" and v is not None)
        from_sc = st.session_state.get("fg_ang", -90.0) / 1.8 + 50
        gauge = _gauge_svg(sc)
        md(f'<div class="fg" style="--c:{_fg_color(sc)}"><div class="fg-g">{gauge}'
           f'<div class="fg-val"><b class="cnt sw{st.session_state["fg_flip"]}" style="--from:{from_sc:.0f};--to:{sc:.0f}">{sc:.0f}</b><span style="color:{_fg_color(sc)}">{T("fg_" + sentiment.band(sc))}</span></div></div>'
           f'<div class="fg-ends"><span>{T("fg_xfear")}</span><span>{T("fg_xgreed")}</span></div>'
           f'<div class="fg-prev">{prev}</div></div>')
        st.session_state["fg_src_txt"] = src          # เครดิต/ที่มา → แสดงท้ายหน้าหลัก


# ---------- กดการ์ดดัชนี → หน้าดูกราฟของตลาดนั้นแบบเต็มหน้า ----------
MKT = {"LA": ("LSX Composite", "pf_market_LA"), "US": ("S&amp;P 500", "pf_market_US"), "TH": ("SET", "pf_market_TH")}
RANGES = {"1M": 31, "3M": 92, "6M": 183, "1Y": 365, "3Y": 1096, "5Y": 1826, "MAX": None}   # จำนวนวัน


def _open_mkt(code):
    st.session_state.home_mkt_view = code


def _close_mkt():
    st.session_state.home_mkt_view = None


def _view_series(code):
    """ซีรีส์สำหรับหน้าดูกราฟตลาด: ไทย = ดัชนี SET (จุด) · อื่นๆ = เหมือน _index_series"""
    return data.set_index() if code == "TH" else _index_series(code)


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def _index_series(code):
    if code == "LA":
        s = lao.index_daily()
    else:
        s = data.load_daily(INDEX_US if code == "US" else INDEX_TH)["stock"]
    return None if s is None else s.dropna()


def _rgba(hex_color, a):
    h = hex_color.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})"


def _market_view(code):
    import plotly.graph_objects as go
    from views.stock import PLOT_CFG
    c = theme.tokens()
    name, mk = MKT[code]
    st.button(f":material/arrow_back: {T('back')}", key="mkt_back", on_click=_close_mkt)
    try:
        with st.spinner(t("loading")):
            full = _view_series(code)
    except Exception:
        full = None
    if full is None or len(full) < 5:
        st.info(T("no_series"))
        return
    last, prev = float(full.iloc[-1]), float(full.iloc[-2])
    day = last / prev - 1
    md(f'<div class="mkt-head">{_flag(code, "mkt-flag")}<div><div class="eyebrow">{t(mk)}</div>'
       f'<div role="heading" aria-level="1" class="mkt-name">{name}</div></div>'
       f'<div class="mkt-px"><div class="v">{num(last)}</div><div>{_pill(day)} <span class="muted">{t("today")}</span></div>'
       f'<div class="muted">{T("asof", d=full.index[-1].strftime("%d/%m/%Y"))}</div></div></div>')

    ranges = ["1M"] if code == "TH" else list(RANGES)       # SET: ข้อมูลรายวันฟรีมีแค่ ~1 เดือน
    keep(f"mkt_rng_{code}", ranges[-1] if code == "TH" else "1Y")
    rng = st.segmented_control("range", ranges, key=f"mkt_rng_{code}", label_visibility="collapsed") or ranges[0]
    n = RANGES[rng]
    s = full if n is None else full[full.index >= full.index[-1] - pd.Timedelta(days=n)]
    ret = float(s.iloc[-1] / s.iloc[0] - 1)
    col = c["good"] if ret >= 0 else c["bad"]
    with st.container(key="card_mktchart"):
        lo_y, hi_y = float(s.min()), float(s.max())
        pad = (hi_y - lo_y) * .08 or 1
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=s.index, y=[lo_y - pad] * len(s), mode="lines", line=dict(width=0),
                                 hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scatter(x=s.index, y=s.values, mode="lines", fill="tonexty", fillcolor=_rgba(col, .10),
                                 line=dict(color=col, width=2.2), name=name.replace("&amp;", "&"),
                                 hovertemplate="%{x|%d/%m/%Y}<br><b>%{y:,.2f}</b><extra></extra>"))
        theme.plot_layout(fig, height=440, legend=False)
        fig.update_layout(hovermode="x", margin=dict(l=58, r=16, t=16, b=34))
        fig.update_yaxes(range=[lo_y - pad, hi_y + pad])
        st.plotly_chart(fig, theme=None, config=PLOT_CFG, width="stretch")
    if code == "TH":
        md(f'<p class="muted" style="margin:.3rem 0 0">{T("th_note")}</p>')

    y1 = full[full.index >= full.index[-1] - pd.Timedelta(days=365)]
    hi, lo = float(y1.max()), float(y1.min())
    mdd = float((s / s.cummax() - 1).min())
    k1, k2, k3, k4 = st.columns(4) if code != "TH" else (*st.columns(2), None, None)
    with k1, st.container(key="card_mk_ret"):
        tone = "tone-good" if ret >= 0 else "tone-bad"
        tile(T("r_ret"), f'<span class="{tone}">{pct(ret, signed=True)}</span>', rng)
    if code != "TH":                      # SET: มีข้อมูลแค่ ~1 เดือน → ไม่แสดงสูง/ต่ำสุด 52 สัปดาห์ (จะเป็นค่าเท็จ)
        with k2, st.container(key="card_mk_hi"):
            tile(T("hi52"), num(hi), T("from_hi", p=pct(1 - last / hi)))
        with k3, st.container(key="card_mk_lo"):
            tile(T("lo52"), num(lo), T("from_lo", p=pct(last / lo - 1)))
    with (k4 if code != "TH" else k2), st.container(key="card_mk_mdd"):
        tile(T("mdd"), f'<span class="tone-bad">{pct(mdd)}</span>', rng)

    syms = _symbols(code)
    if syms:
        quotes = data.load_quotes(tuple(syms))
        with st.container(key="card_mkstocks"):
            md(f'<div class="card-title">{T("stocks_in")}</div>')
            body = "".join(_hot_row(x, quotes.get(x), c) for x in syms)
            md(f'<div class="tbl-wrap"><table class="tbl"><thead><tr><th>{t("col_name")}</th><th>{T("col_trend")}</th>'
               f'<th>{t("col_price")}</th><th>{t("col_change")}</th></tr></thead><tbody>{body}</tbody></table></div>')
            st.pills(t("open_stock"), syms, key="home_pick", on_change=_pick_popular)
    md(f'<p class="muted" style="margin-top:1.2rem">⚠️ {t("disclaimer")}</p>')


def render():
    c = theme.tokens()
    user = st.session_state.user
    keep("home_mkt", "ALL")
    if st.session_state.get("home_mkt_view") in MKT:          # กดการ์ดดัชนีไว้ → แสดงหน้ากราฟตลาดเต็มหน้า
        _market_view(st.session_state.home_mkt_view)
        return

    lao_syms = _lao_symbols()
    market = st.session_state.get("home_mkt") or "ALL"
    shown = _symbols(market)
    quotes = data.load_quotes(tuple([INDEX_US, INDEX_TH] + list(dict.fromkeys(
        BASE["US"] + BASE["TH"] + lao_syms + watch.get()))))
    if not quotes:
        st.info(t("no_data"))
    notify.price_moves(quotes, BASE["US"] + BASE["TH"] + lao_syms)   # แจ้งเตือนหุ้นขึ้น/ลงแรง (ถ้าเปิดไว้)

    # ---------- แถวบน: คำทักทายเล็ก + ช่องค้นหา ----------
    g, s = st.columns([3, 2], vertical_alignment="bottom")
    with g:
        md(f'<div class="hello"><div class="eyebrow">{t("welcome")}</div>'
           f'<div role="heading" aria-level="1" class="hello-name">{esc(user["username"])}</div></div>')
    with s:
        _search()

    # ---------- แถบตลาด ----------
    md(f'<div class="sec-title">{T("mkts")}</div>')
    _index_strip(c, quotes, lao_syms)

    # ---------- 3 แถว ซ้าย 3/5 | ขวา 2/5 — การ์ดในแต่ละแถวสูงเท่ากัน (CSS .st-key-dash_r*) ----------
    with st.container(key="dash_r1"):
        col_tbl, col_side = st.columns([3, 2])
        with col_tbl:
            with st.container(key="card_popular"):
                h1, h2 = st.columns([1, 2], vertical_alignment="center")
                h1.markdown(f'<div class="card-title">{T("hot")}</div>', unsafe_allow_html=True)
                h2.segmented_control(t("pf_market"), ["ALL", "US", "TH", "LA"], key="home_mkt", label_visibility="collapsed",
                                     format_func=lambda m: t("mkt_all") if m == "ALL" else t("pf_market_" + m))
                if market == "LA" and not lao_syms:
                    st.info(t("la_empty"))
                body = "".join(_hot_row(x, quotes.get(x), c) for x in shown)
                md(f'<div class="tbl-wrap"><table class="tbl"><thead><tr><th>{t("col_name")}</th><th>{T("col_trend")}</th>'
                   f'<th>{t("col_price")}</th><th>{t("col_change")}</th></tr></thead><tbody>{body}</tbody></table></div>')
                if shown:
                    st.pills(t("open_stock"), shown, key="home_pick", on_change=_pick_popular)
        with col_side:
            _fear_greed()
            _watchlist(quotes, c)

    with st.container(key="dash_r2"):
        h_l, h_r = st.columns([3, 2])
        with h_l:
            _heat()
        with h_r:
            _econ()

    with st.container(key="dash_r3"):
        n_l, n_r = st.columns([3, 2])
        with n_l:
            _news()
        with n_r:
            lv = quiz_core.load(user["id"])
            with st.container(key="card_level"):
                if lv:
                    md(f'<div class="tile"><div class="label">{T("my_level")}</div>'
                       f'<div class="value">{T("level_n", n=lv["level"])}</div>'
                       f'<div class="levels">{"".join(f"<i class=on></i>" if i < lv["level"] else "<i></i>" for i in range(5))}</div></div>')
                    st.button(T("see_plan"), key="home_plan", on_click=goto, args=("page_portfolio",), width="stretch")
                else:
                    md(f'<div class="tile"><div class="label">{T("my_level")}</div>'
                       f'<div class="value">{T("no_level")}</div><div class="sub">{T("no_level_s")}</div></div>')
                    st.button(T("do_quiz"), key="home_quiz", on_click=goto, args=("page_quiz",), width="stretch")
            with st.container(key="card_tools"):
                md(f'<div class="card-title">{T("tools")}</div>')
                for key, page, icon in (("rank", "page_ranking", "leaderboard"), ("dca", "page_dca", "savings"),
                                        ("goal", "page_goals", "flag")):
                    with st.container(key=f"tool_row_{key}"):
                        md(f'<div class="tool"><span class="ico material-symbols-rounded">{icon}</span>'
                           f'<div><div class="tool-n">{T("t_" + key)}</div><div class="muted">{T("t_" + key + "_s")}</div></div>'
                           f'<span class="ev-go material-symbols-rounded">chevron_right</span></div>')
                        st.button(T("t_" + key), key=f"tool_{key}", on_click=goto, args=(page,))
            with st.container(key="cardcta_learn"):
                md(f'<h3 style="margin:0 0 .3rem">{t("cta_title")}</h3><p class="muted">{t("cta_body")}</p>')
                st.button(t("cta_btn"), key="cta_learn", on_click=goto, args=("page_learn",))

    md(f'<p class="muted" style="margin-top:1.2rem">⚠️ {t("disclaimer")}</p>'
       f'<p class="muted fg-src">{T("foot_credits")} <a href="{econ.FED_URL}" target="_blank" rel="noopener">Fed</a> · '
       f'<a href="{econ.BLS_URL}" target="_blank" rel="noopener">BLS</a>'
       f'{"<br>" + T("foot_sent") + " " + st.session_state["fg_src_txt"] if st.session_state.get("fg_src_txt") else ""}</p>')


def _pick_popular():
    """กดเม็ดยาชื่อหุ้นใต้ตาราง → เปิดหน้าวิเคราะห์ของหุ้นนั้น"""
    if st.session_state.get("home_pick"):
        goto("page_valuation", st.session_state.home_pick)
        st.session_state.home_pick = None
