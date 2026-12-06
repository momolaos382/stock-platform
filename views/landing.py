# =====================================================
# landing.py — หน้าแรก (ก่อนเข้าสู่ระบบ) แบบเว็บโบรกเกอร์:
#   แถบเมนูลอยด้านบน (ปุ่มเข้าสู่ระบบ / ลงทะเบียน) → ส่วนเปิด (hero) → ตัวเลขเด่น → ฟังก์ชัน
#   → จุดเด่นหุ้นลาว → วิธีใช้ → ปุ่มชวนสมัคร → ท้ายเว็บ
#
# แอนิเมชัน:
#   • ตอนโหลดหน้า: CSS keyframes (ทุกเบราว์เซอร์)
#   • ตอนเลื่อนหน้า: CSS "scroll-driven animation" (Chrome/Edge/Safari ใหม่)
#     เบราว์เซอร์ที่ไม่รองรับ → สคริปต์เล็กๆ ใช้ IntersectionObserver ใส่คลาส .in แทน
#     ถ้าสคริปต์ไม่ทำงานเลย เนื้อหาก็ยังแสดงครบ (แค่ไม่มีแอนิเมชัน)
#   • ผู้ใช้ที่ตั้ง "ลดการเคลื่อนไหว" ในระบบ → ปิดแอนิเมชันทั้งหมด
#
# ปุ่มต่างๆ เป็นปุ่ม Streamlit จริง (กดแล้วตั้ง st.session_state.auth_view → app.py แสดงหน้า login)
# ข้อความ 2 ภาษาอยู่ใน TEXT ด้านล่าง (เฉพาะหน้านี้)
# =====================================================
import csv
import json
import os
from datetime import date

import streamlit as st

from core import brand, heatmap
from core.i18n import t
from core.ui import esc, md

ROOT = os.path.dirname(os.path.dirname(__file__))
LAO_CODES = ["BCEL", "EDL-GEN", "JDB", "LALCO", "LAT", "LCS", "LCTC", "MHTL", "PCD", "PTL", "SVN", "VCL"]
US_CODES = ["AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "TSLA", "JPM", "KO"]
TH_CODES = ["PTT", "CPALL", "KBANK", "AOT", "ADVANC", "SCB"]

TEXT = {
    "nav_features": {"lo": "ຟັງຊັນ", "en": "Features"},
    "nav_lao": {"lo": "ຮຸ້ນລາວ", "en": "Lao stocks"},
    "nav_how": {"lo": "ວິທີໃຊ້", "en": "How it works"},
    "signin": {"lo": "ເຂົ້າສູ່ລະບົບ", "en": "Sign in"},
    "signup": {"lo": "ລົງທະບຽນ", "en": "Sign up"},
    "signup_free": {"lo": "ລົງທະບຽນຟຣີ", "en": "Create free account"},
    "hero_pill": {"lo": "ຮອງຮັບຮຸ້ນລາວ LSX ຄົບ 12 ບໍລິສັດ", "en": "All 12 LSX-listed Lao stocks"},
    "hero_h1a": {"lo": "ລົງທຶນ", "en": "Invest"},
    "hero_h1b": {"lo": "ດ້ວຍຄວາມຊັດເຈນ", "en": "with clarity."},
    "hero_sub": {"lo": "ວິເຄາະຄຸນນະພາບ, ມູນຄ່າທີ່ເໝາະສົມ ແລະ ຄວາມສ່ຽງ ຂອງຮຸ້ນລາວ, ສະຫະລັດ ແລະ ໄທ ໃນບ່ອນດຽວ — ເປັນພາສາລາວ ແລະ ໃຊ້ຟຣີ.",
                 "en": "Quality scores, fair value and risk for Lao, US and Thai stocks in one place — in Lao or English, and free."},
    "hero_trust": {"lo": "ຟຣີ 100%  ·  ບໍ່ຕ້ອງໃຊ້ບັດ  ·  ໃຊ້ໄດ້ທຸກອຸປະກອນ", "en": "100% free  ·  No card needed  ·  Works on any device"},
    "mock_score": {"lo": "ຄະແນນຄຸນນະພາບ", "en": "Quality score"},
    "mock_fair": {"lo": "ມູນຄ່າທີ່ເໝາະສົມ", "en": "Fair value"},
    "mock_index": {"lo": "ດັດຊະນີ LSX Composite", "en": "LSX Composite index"},
    "mock_note": {"lo": "ຕົວຢ່າງໜ້າຈໍ · ຂໍ້ມູນດັດຊະນີຈິງຈາກ LSX", "en": "Sample screen · real LSX index data"},
    "hm_title": {"lo": "ແຜນທີ່ຄວາມຮ້ອນຮຸ້ນລາວ", "en": "Lao stock heatmap"},
    "hm_sub": {"lo": "ລາຄາຂຶ້ນ-ລົງລາຍວັນ ຂອງທັງ 12 ຮຸ້ນ LSX", "en": "Daily moves of all 12 LSX stocks"},
    "hm_replay": {"lo": "ຍ້ອນຫຼັງ {n} ວັນເຮັດການ", "en": "Replay of the last {n} trading days"},
    "hm_last": {"lo": "ມື້ຫຼ້າສຸດ", "en": "Latest day"},
    "hm_note": {"lo": "ຂໍ້ມູນຈິງຈາກ LSX · ບໍ່ແມ່ນລາຄາສົດ", "en": "Real LSX data · not live prices"},
    "hm_kicker": {"lo": "ຕະຫຼາດຫຼັກຊັບລາວ", "en": "Market pulse"},
    "hm_h2": {"lo": "ເບິ່ງຮຸ້ນລາວທັງ 12 ຕົວ ໃນພາບດຽວ", "en": "All 12 Lao stocks at a glance"},
    "hm_lead": {"lo": "ແຕ່ລະຊ່ອງແມ່ນຮຸ້ນໜຶ່ງຕົວ. ສີບອກວ່າລາຄາມື້ນັ້ນຂຶ້ນ ຫຼື ລົງ ແລະ ຫຼາຍສໍ່າໃດ — ຫຼິ້ນຍ້ອນຫຼັງທີລະມື້ ຈາກຂໍ້ມູນຈິງຂອງ LSX.",
                "en": "Each tile is one stock. Its colour shows whether the price rose or fell that day, and by how much — replayed day by day from real LSX data."},
    "hm_up": {"lo": "ຂຶ້ນ", "en": "Up"},
    "hm_dn": {"lo": "ລົງ", "en": "Down"},
    "hm_fl": {"lo": "ບໍ່ປ່ຽນ", "en": "Unchanged"},
    "hm_scale": {"lo": "ຂະໜາດການປ່ຽນແປງລາຍວັນ", "en": "Size of the daily move"},
    "strip": {"lo": "ຮຸ້ນທີ່ຮອງຮັບ", "en": "Supported stocks"},
    "st_markets": {"lo": "ຕະຫຼາດ: ລາວ, ສະຫະລັດ, ໄທ", "en": "markets: Laos, US, Thailand"},
    "st_lao": {"lo": "ຮຸ້ນລາວ ວິເຄາະຄົບທຸກຕົວ", "en": "Lao stocks, fully analysed"},
    "st_factors": {"lo": "ປັດໄຈ ໃນຄະແນນຄຸນນະພາບ", "en": "factors in the quality score"},
    "st_cost": {"lo": "ກີບ — ບໍ່ມີຄ່າໃຊ້ຈ່າຍ", "en": "kip — no cost at all"},
    "f_kicker": {"lo": "ຟັງຊັນ", "en": "Features"},
    "f_h2": {"lo": "ທຸກເຄື່ອງມືທີ່ນັກລົງທຶນຕ້ອງການ", "en": "Everything an investor needs"},
    "f_sub": {"lo": "ຈາກການຄັດເລືອກຮຸ້ນ ຈົນເຖິງການຈັດພອດ — ອອກແບບໃຫ້ເຂົ້າໃຈງ່າຍ ເຖິງວ່າຈະເລີ່ມລົງທຶນເປັນເທື່ອທຳອິດ",
              "en": "From picking a stock to building a portfolio — designed to make sense even on day one"},
    "f1_h": {"lo": "ຄະແນນຄຸນນະພາບ ແລະ ມູນຄ່າທີ່ເໝາະສົມ", "en": "Quality score & fair value"},
    "f1_p": {"lo": "ຄະແນນ 0–10 ຈາກ 5 ປັດໄຈ ແລະ ມູນຄ່າຕາມສູດ Graham ບອກວ່າລາຄາຕອນນີ້ ຖືກ ຫຼື ແພງ",
             "en": "A 0–10 score from 5 factors plus a Graham fair value tells you whether today's price is cheap or expensive"},
    "f1_b": {"lo": ["ໂອກາດເຕີບໂຕ", "ຜົນງານຫຼ້າສຸດ", "ຄວາມແຂງແກ່ນທາງການເງິນ", "ຜົນຕອບແທນຜູ້ຖືຮຸ້ນ", "ຄວາມໄດ້ປຽບການແຂ່ງຂັນ"],
             "en": ["Growth", "Recent results", "Financial strength", "Shareholder returns", "Competitive edge"]},
    "f2_h": {"lo": "ວັດຄວາມສ່ຽງ", "en": "Risk check"},
    "f2_p": {"lo": "Volatility, Beta, VaR 95% ແລະ ການຂາດທຶນສູງສຸດ — ຮູ້ກ່ອນວ່າອາດຂາດທຶນໄດ້ເທົ່າໃດ",
             "en": "Volatility, beta, 95% VaR and max drawdown — know how much you could lose before you buy"},
    "f3_h": {"lo": "ແບບປະເມີນ + ຈັດສັນພອດ", "en": "Risk quiz + portfolio"},
    "f3_p": {"lo": "ຕອບ 10 ຄຳຖາມ ຮູ້ລະດັບຄວາມສ່ຽງຂອງຕົນ ແລ້ວຈັດນ້ຳໜັກພອດແບບ Markowitz",
             "en": "Answer 10 questions to find your risk level, then weight a portfolio the Markowitz way"},
    "f4_h": {"lo": "ງົບການເງິນ ແລະ ໂຄງສ້າງລາຍໄດ້", "en": "Financials & revenue mix"},
    "f4_p": {"lo": "ລາຍໄດ້ແຍກຕາມສິນຄ້າ ແລະ ພາກພື້ນ ຈາກລາຍງານ 10-K ພ້ອມແຜນພາບເສັ້ນທາງຂອງເງິນ",
             "en": "Revenue by product and region from 10-K filings, plus a money-flow chart"},
    "f5_h": {"lo": "ຂໍ້ມູນບໍລິສັດ ແລະ ຂ່າວ", "en": "Company profile & news"},
    "f5_p": {"lo": "ຜູ້ບໍລິຫານ, ຜູ້ຖືຮຸ້ນລາຍໃຫຍ່ ແລະ ຂ່າວລ່າສຸດ ໃນໜ້າດຽວ",
             "en": "Executives, major shareholders and the latest news on one page"},
    "f6_h": {"lo": "ຄວາມຮູ້ການລົງທຶນ ເປັນພາສາລາວ", "en": "Investing lessons, in Lao"},
    "f6_p": {"lo": "ບົດຮຽນທີ່ເຂົ້າໃຈງ່າຍ, ສັນຍານເຕືອນການຫຼອກລວງ ແລະ ເຄື່ອງຄິດໄລ່ດອກເບ້ຍທົບຕົ້ນ",
             "en": "Plain-language lessons, scam warning signs and a compound-interest calculator"},
    "f6_tags": {"lo": ["ພື້ນຖານຮຸ້ນ", "ອ່ານງົບການເງິນ", "ລະວັງການຫຼອກລວງ", "ດອກເບ້ຍທົບຕົ້ນ"],
                "en": ["Stock basics", "Reading financials", "Spotting scams", "Compound interest"]},
    "l_kicker": {"lo": "ຈຸດເດັ່ນ", "en": "Highlight"},
    "l_h2": {"lo": "ຮຸ້ນລາວ ທີ່ເວັບອື່ນບໍ່ມີ", "en": "Lao stocks other platforms skip"},
    "l_items": {"lo": ["ລາຄາ ແລະ ດັດຊະນີ ຈາກ LSX ອັບເດດເອງທຸກ 6 ຊົ່ວໂມງ",
                       "ອ່ານ Factsheet PDF ອັດຕະໂນມັດ → ງົບການເງິນ ແລະ ໂປຣໄຟລ໌ບໍລິສັດ",
                       "ມູນຄ່າທີ່ເໝາະສົມເປັນເງິນກີບ ດ້ວຍອັດຕາອ້າງອິງ 10%",
                       "ປັບລາຄາຫຼັງແຕກຮຸ້ນໃຫ້ເອງ — ກາຟບໍ່ກະໂດດ"],
                "en": ["Prices and the index from LSX, refreshed every 6 hours",
                       "Factsheet PDFs read automatically → financials and company profiles",
                       "Fair value in kip using a 10% reference yield",
                       "Prices adjusted for stock splits — no fake jumps in the chart"]},
    "l_1y": {"lo": "1 ປີ", "en": "1 year"},
    "l_asof": {"lo": "ຂໍ້ມູນເຖິງ", "en": "as of"},
    "g_kicker": {"lo": "ເປົ້າໝາຍຊີວິດ", "en": "Life goals"},
    "g_h2": {"lo": "ເລີ່ມຈາກຝັນ ແລ້ວວາງແຜນໃຫ້ເປັນຈິງ", "en": "Start with the dream, then plan it into reality"},
    "g_sub": {"lo": "ບໍ່ວ່າຈະເປັນກະສຽນອາຍຸສະບາຍ, ການສຶກສາຂອງລູກ ຫຼື ຄວາມຝັນສ່ວນຕົວ — ໃຊ້ເຄື່ອງມືຈຳລອງຂອງພວກເຮົາເບິ່ງວ່າຕ້ອງອອມເດືອນລະເທົ່າໃດ",
              "en": "Comfortable retirement, your child's education or a personal dream — use our simulators to see how much to set aside each month"},
    "g1_h": {"lo": "ວາງແຜນເປົ້າໝາຍ", "en": "Plan your goals"},
    "g1_p": {"lo": "ບອກເປົ້າໝາຍ ແລະ ເວລາ ລະບົບຄິດເງິນອອມຕໍ່ເດືອນໃຫ້", "en": "Set a goal and a deadline; we work out the monthly saving"},
    "g2_h": {"lo": "ກະສຽນອາຍຸຢ່າງສະບາຍ", "en": "Retire comfortably"},
    "g2_p": {"lo": "ຄິດເງິນກ້ອນທີ່ຕ້ອງມີ ລວມເງິນເຟີ້ແລ້ວ", "en": "Estimate the nest egg you need, inflation included"},
    "g3_h": {"lo": "ການສຶກສາຂອງລູກ", "en": "Your child's education"},
    "g3_p": {"lo": "ກຽມຄ່າຮຽນລ່ວງໜ້າ ຕັ້ງແຕ່ລູກຍັງນ້ອຍ", "en": "Prepare tuition early, while your child is still young"},
    "g4_h": {"lo": "ເລີ່ມລົງທຶນຄັ້ງທຳອິດ", "en": "Your first investment"},
    "g4_p": {"lo": "ຈຳລອງ DCA ດ້ວຍເງິນນ້ອຍໆ ກ່ອນລົງທຶນຈິງ", "en": "Try DCA with small amounts before investing for real"},
    "g_cta": {"lo": "ລອງວາງແຜນຟຣີ →", "en": "Try the planner free →"},
    "h_kicker": {"lo": "ວິທີໃຊ້", "en": "How it works"},
    "h_h2": {"lo": "ເລີ່ມໄດ້ໃນ 3 ຂັ້ນຕອນ", "en": "Up and running in 3 steps"},
    "h1_h": {"lo": "ລົງທະບຽນ", "en": "Sign up"},
    "h1_p": {"lo": "ສ້າງບັນຊີຟຣີ ໃຊ້ພຽງຊື່ຜູ້ໃຊ້ ແລະ ລະຫັດຜ່ານ", "en": "Create a free account with just a username and password"},
    "h2_h": {"lo": "ເລືອກຮຸ້ນ", "en": "Pick a stock"},
    "h2_p": {"lo": "ພິມຊື່ຫຍໍ້ ເຊັ່ນ BCEL, AAPL ຫຼື PTT.BK", "en": "Type a ticker such as BCEL, AAPL or PTT.BK"},
    "h3_h": {"lo": "ອ່ານຜົນ ແລ້ວຕັດສິນໃຈ", "en": "Read it, then decide"},
    "h3_p": {"lo": "ເບິ່ງຄະແນນ, ມູນຄ່າ ແລະ ຄວາມສ່ຽງ ໃນໜ້າດຽວ", "en": "See the score, fair value and risk on one screen"},
    "cta_h2": {"lo": "ພ້ອມລົງທຶນຢ່າງມີຫຼັກການແລ້ວບໍ?", "en": "Ready to invest with reason?"},
    "cta_p": {"lo": "ສ້າງບັນຊີຟຣີ ໃຊ້ເວລາບໍ່ເຖິງ 1 ນາທີ", "en": "A free account takes less than a minute"},
    "foot_project": {"lo": "ໂຄງການຈົບຊັ້ນປະລິນຍາຕີ · ສະຖາບັນເຕັກໂນໂລຊີການສື່ສານຂໍ້ມູນຂ່າວສານ",
                     "en": "Bachelor's graduation project · Institute of Information and Communication Technology"},
    "foot_data": {"lo": "ແຫຼ່ງຂໍ້ມູນ: LSX, Yahoo Finance, SEC EDGAR · ຮູບພາບ: Unsplash", "en": "Data: LSX, Yahoo Finance, SEC EDGAR · Photos: Unsplash"},
}


def L(key):
    """ข้อความของหน้านี้ตามภาษาที่เลือก"""
    return TEXT[key][st.session_state.get("lang", "lo")]


# ---------- ข้อมูลจริง: ดัชนี LSX Composite จากไฟล์ในโปรเจกต์ (ใช้วาดกราฟใน hero + ส่วนหุ้นลาว) ----------
@st.cache_data(ttl=3600, show_spinner=False)
def _lsx_index():
    path = os.path.join(ROOT, "data", "lao", "_index.csv")
    try:
        with open(path, encoding="utf-8") as f:
            rows = [(r["date"], float(r["close"])) for r in csv.DictReader(f) if r.get("close")]
    except (OSError, ValueError, KeyError):
        return None
    if len(rows) < 30:
        return None
    last_d, last_v = rows[-1]
    year_ago = date.fromisoformat(last_d).replace(year=date.fromisoformat(last_d).year - 1).isoformat()
    base = next((v for d, v in rows if d >= year_ago), rows[0][1])
    tail = rows[-500:]                                  # ~2 ปีล่าสุด
    step = max(1, len(tail) // 90)
    vals = [v for _, v in tail[::step]] + [last_v]
    return {"vals": vals, "last": last_v, "date": last_d, "chg": (last_v / base - 1) * 100}



def _paths(vals, w, h, pad=4):
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1
    pts = [(pad + i * (w - 2 * pad) / (len(vals) - 1), pad + (hi - v) / span * (h - 2 * pad)) for i, v in enumerate(vals)]
    line = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = line + f" L{pts[-1][0]:.1f},{h} L{pts[0][0]:.1f},{h} Z"
    return line, area


def _go(view):
    st.session_state.auth_view = view


def _flip_lang():
    st.session_state.lang_pref = "English" if st.session_state.lang_pref == "ລາວ" else "ລາວ"


def _flip_dark():
    st.session_state.dark_pref = not st.session_state.dark_pref


def _html(s):
    # ใส่ HTML ผ่าน st.markdown (st.html ตัด <svg> ทิ้ง) — ตัดบรรทัดว่าง/ย่อหน้าออก ไม่ให้ markdown แปลงเป็นบล็อกโค้ด
    md("\n".join(line.strip() for line in s.splitlines() if line.strip()))


# =====================================================
# CSS ของหน้านี้ (ใช้ตัวแปรสีจาก theme.py: --ink --muted --surface --border --lime --violet ...)
# =====================================================
CSS = """
<style>
/* ---- เปลี่ยนแผ่นเนื้อหาให้เต็มจอ ไม่มีกรอบ (หน้า landing เท่านั้น) ---- */
header[data-testid="stHeader"] { display: none !important; }
[data-testid="stMainBlockContainer"] { background: transparent !important; border: 0 !important; box-shadow: none !important;
  -webkit-backdrop-filter: none !important; backdrop-filter: none !important; border-radius: 0 !important;
  padding: 0 0 1rem !important; margin: 0 auto !important; max-width: 100% !important; }
[data-testid="stMain"] { scroll-behavior: smooth; }
.lp-wrap { max-width: 1200px; margin: 0 auto; padding: 0 28px; }
.lp-sec { scroll-margin-top: 84px; }
.lp-kicker { display: inline-flex; align-items: center; gap: 8px; font-size: .78rem; font-weight: 700; letter-spacing: .08em;
  text-transform: uppercase; color: var(--accent); }
.lp-kicker::before { content: ""; width: 22px; height: 2px; border-radius: 2px; background: currentColor; }
.lp-h2 { font-size: clamp(1.8rem, 3.6vw, 2.9rem) !important; font-weight: 800 !important; letter-spacing: -.025em !important;
  line-height: 1.2 !important; margin: .5rem 0 .6rem !important; padding: 0 !important; color: var(--ink) !important; }
.lp-lead { color: var(--muted) !important; font-size: 1.08rem; max-width: 640px; margin: 0 !important; }
.lp-grad { background: linear-gradient(100deg, var(--accent) 0%, var(--violet) 55%, var(--accent) 100%); background-size: 200% auto;
  -webkit-background-clip: text; background-clip: text; color: transparent !important; animation: lp-shine 6s linear infinite; }
/* ---- แถบเมนูลอยด้านบน ---- */
.st-key-lp_nav { position: fixed; top: 0; left: 0; right: 0; z-index: 1000; height: 68px; flex-wrap: nowrap !important;
  align-items: center !important; gap: 10px !important; padding: 0 max(20px, calc((100vw - 1200px) / 2 + 28px));
  background: color-mix(in srgb, var(--bg) 70%, transparent); -webkit-backdrop-filter: blur(18px) saturate(1.4);
  backdrop-filter: blur(18px) saturate(1.4); border-bottom: 1px solid color-mix(in srgb, var(--border) 70%, transparent);
  animation: lp-drop .7s cubic-bezier(.2,.8,.2,1) both; }
.st-key-lp_nav > div:first-child { flex: 1 1 auto !important; min-width: 0; width: auto !important; }
.st-key-lp_nav > div { width: auto !important; flex: 0 0 auto; }
.lp-brand { display: flex; align-items: center; gap: 28px; }
.lp-logo { display: flex; align-items: center; gap: 10px; text-decoration: none !important; color: var(--ink) !important; }
.lp-logo .mk { width: 36px; height: 36px; border-radius: 11px; background: var(--lime); color: var(--lime-ink); display: grid;
  place-items: center; font-weight: 800; font-size: .9rem; box-shadow: 0 6px 20px rgba(212,242,92,.35); }
.lp-logo .lg-icon { height: 34px; width: auto; display: block; }
.lp-logo .lg-name { font-weight: 800; font-size: 1.12rem; letter-spacing: -.01em; line-height: 1.05; display: flex; flex-direction: column; }
.lp-logo .lg-name small { font-size: .62rem; font-weight: 600; letter-spacing: .16em; text-transform: uppercase; color: var(--muted); margin-top: 2px; }
.lp-links { display: flex; gap: 22px; }
.lp-links a { color: var(--muted) !important; text-decoration: none !important; font-size: .92rem; font-weight: 600; transition: color .2s; }
.lp-links a:hover { color: var(--ink) !important; }
.st-key-lp_nav button { min-height: 40px; height: 40px; border-radius: 999px !important; font-weight: 700; padding: 0 18px !important; }
.st-key-lp_lang button, .st-key-lp_dark button { width: 40px; padding: 0 !important; background: transparent !important;
  border: 1px solid var(--border) !important; color: var(--ink) !important; }
.st-key-lp_lang button p { font-size: .78rem; font-weight: 800; }
.st-key-lp_login button { background: transparent !important; border: 1px solid var(--border) !important; color: var(--ink) !important; }
.st-key-lp_login button:hover, .st-key-lp_lang button:hover, .st-key-lp_dark button:hover { border-color: var(--ink) !important; }
.st-key-lp_register button, .st-key-lp_cta_start button, .st-key-lp_cta_final button, .st-key-lp_cta_goals button {
  background: var(--lime) !important; color: var(--lime-ink) !important; border: 0 !important;
  box-shadow: 0 8px 26px rgba(212,242,92,.32); transition: transform .2s, box-shadow .2s !important; }
.st-key-lp_register button p, .st-key-lp_cta_start button p, .st-key-lp_cta_final button p, .st-key-lp_cta_goals button p { color: var(--lime-ink) !important; }
.st-key-lp_register button:hover, .st-key-lp_cta_start button:hover, .st-key-lp_cta_final button:hover, .st-key-lp_cta_goals button:hover {
  transform: translateY(-2px); box-shadow: 0 14px 34px rgba(212,242,92,.45); }
/* ---- ส่วนเปิด (hero) ---- */
.st-key-lp_hero { position: relative; max-width: 1200px; margin: 0 auto; padding: 128px 28px 40px; overflow: visible; }
.st-key-lp_hero::before, .st-key-lp_hero::after { content: ""; position: absolute; border-radius: 50%; filter: blur(70px); z-index: 0;
  pointer-events: none; opacity: .55; }
.st-key-lp_hero::before { width: 420px; height: 420px; top: 40px; right: 4%; background: var(--violet); animation: lp-float 14s ease-in-out infinite; }
.st-key-lp_hero::after { width: 340px; height: 340px; bottom: -40px; left: -6%; background: var(--lime); opacity: .28;
  animation: lp-float 18s ease-in-out infinite reverse; }
.st-key-lp_hero > div { position: relative; z-index: 1; }
.lp-pill { display: inline-flex; align-items: center; gap: 8px; padding: 6px 14px 6px 6px; border-radius: 999px;
  border: 1px solid var(--border); background: color-mix(in srgb, var(--surface) 70%, transparent); font-size: .85rem;
  font-weight: 600; color: var(--ink); animation: lp-up .8s .05s cubic-bezier(.2,.8,.2,1) both; }
.lp-pill b { background: var(--lime); color: var(--lime-ink); border-radius: 999px; padding: 2px 9px; font-size: .72rem; font-weight: 800; }
.lp-h1 { font-size: clamp(2.4rem, 5.6vw, 4.4rem) !important; font-weight: 800 !important; letter-spacing: -.035em !important;
  line-height: 1.12 !important; margin: 22px 0 18px !important; padding: 0 !important; color: var(--ink) !important; }
.lp-h1 span { display: block; animation: lp-up .9s cubic-bezier(.2,.8,.2,1) both; }
.lp-h1 span:nth-child(1) { animation-delay: .12s; }
.lp-h1 span:nth-child(2) { animation-delay: .24s; }
.lp-sub { font-size: 1.15rem; color: var(--muted) !important; max-width: 560px; margin: 0 0 6px !important;
  animation: lp-up .9s .36s cubic-bezier(.2,.8,.2,1) both; }
.st-key-lp_hero_cta { gap: 12px !important; margin-top: 18px; animation: lp-up .9s .48s cubic-bezier(.2,.8,.2,1) both; }
.st-key-lp_hero_cta button { min-height: 52px; height: 52px; padding: 0 28px !important; border-radius: 999px !important; font-weight: 800; }
.st-key-lp_hero_cta button p { font-size: 1.02rem !important; }
.st-key-lp_cta_login button { background: transparent !important; border: 1px solid var(--border) !important; color: var(--ink) !important; }
.st-key-lp_cta_login button:hover { border-color: var(--ink) !important; }
.lp-trust { color: var(--muted) !important; font-size: .88rem; margin-top: 4px !important; animation: lp-up .9s .6s both; }
/* ---- แผนที่ความร้อน LSX (เคลื่อนไหวย้อนหลังทีละวัน) ---- */
.lp-hmsec { display: grid; grid-template-columns: minmax(0, .9fr) minmax(0, 1.3fr); gap: 56px; align-items: center; padding-top: 96px; }
.hm-copy .lp-lead { font-size: 1.02rem; }
.hm-stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin: 28px 0 22px; }
.hm-stats > div { border-radius: 18px; padding: 14px 16px; background: color-mix(in srgb, var(--surface) 82%, transparent); border: 1px solid var(--border); }
.hm-stats b { display: block; font-size: 1.9rem; font-weight: 800; letter-spacing: -.02em; line-height: 1.1; color: var(--ink); font-variant-numeric: tabular-nums; }
.hm-stats span { display: inline-flex; align-items: center; gap: 7px; font-size: .82rem; font-weight: 600; color: var(--muted); }
.hm-stats span::before { content: ""; width: 9px; height: 9px; border-radius: 3px; }
.hm-stats .up span::before { background: var(--good); } .hm-stats .dn span::before { background: var(--bad); }
.hm-stats .fl span::before { background: var(--border); }
.hm-scale .k { font-size: .78rem; font-weight: 700; color: var(--muted); margin-bottom: 8px; }
.hm-scale .bar { height: 10px; border-radius: 10px; background: linear-gradient(90deg,
  color-mix(in srgb, var(--bad) 52%, var(--surface2)), color-mix(in srgb, var(--bad) 12%, var(--surface2)) 42%, var(--surface2) 50%,
  color-mix(in srgb, var(--good) 12%, var(--surface2)) 58%, color-mix(in srgb, var(--good) 52%, var(--surface2))); border: 1px solid var(--border); }
.hm-scale .ticks { display: flex; justify-content: space-between; font-size: .72rem; font-weight: 600; color: var(--muted); margin-top: 6px; font-variant-numeric: tabular-nums; }
@media (max-width: 1023px) { .lp-hmsec { grid-template-columns: 1fr; gap: 32px; padding-top: 72px; } }
/* หน้าจอตัวอย่าง (mockup) */
.lp-mock { position: relative; margin: 10px 0 20px; animation: lp-pop 1.1s .3s cubic-bezier(.2,.8,.2,1) both; perspective: 1200px; }
.lp-win { position: relative; border-radius: 22px; background: color-mix(in srgb, var(--surface) 88%, transparent);
  border: 1px solid var(--border); box-shadow: 0 40px 90px rgba(0,0,0,.35); padding: 16px 18px 18px;
  transform: rotateY(-7deg) rotateX(4deg); transition: transform .6s cubic-bezier(.2,.8,.2,1); }
.lp-mock:hover .lp-win { transform: rotateY(0) rotateX(0); }
.lp-bar { display: flex; align-items: center; gap: 7px; margin-bottom: 14px; }
.lp-bar i { width: 10px; height: 10px; border-radius: 50%; background: var(--border); }
.lp-bar i:nth-child(1) { background: #FF6B6B; } .lp-bar i:nth-child(2) { background: #FFC24D; } .lp-bar i:nth-child(3) { background: #4FD8A0; }
.lp-bar span { margin-left: 10px; font-size: .74rem; color: var(--muted); font-weight: 600; }
.lp-row { display: flex; justify-content: space-between; align-items: flex-end; gap: 10px; }
.lp-tk { font-size: .78rem; color: var(--muted); font-weight: 700; }
.lp-nm { font-size: 1.05rem; font-weight: 800; color: var(--ink); }
.lp-px { font-size: 1.5rem; font-weight: 800; color: var(--ink); letter-spacing: -.02em; }
.lp-chg { font-size: .8rem; font-weight: 700; color: var(--good); text-align: right; }
.lp-chg.dn { color: var(--bad); }
.lp-chart { margin: 10px -4px 6px; }
.lp-chart svg { width: 100%; height: 130px; display: block; overflow: visible; }
.lp-line { fill: none; stroke: var(--accent); stroke-width: 2.4; stroke-linecap: round; stroke-linejoin: round;
  stroke-dasharray: 1; stroke-dashoffset: 1; animation: lp-draw 2.4s .7s cubic-bezier(.6,.1,.2,1) forwards; }
.lp-area { fill: url(#lpg); opacity: 0; animation: lp-fade 1.2s 1.6s forwards; }
.lp-cards { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.lp-card { border-radius: 16px; padding: 12px 14px; background: var(--surface2); }
.lp-card .k { font-size: .74rem; color: var(--muted); font-weight: 600; }
.lp-card .v { font-size: 1.35rem; font-weight: 800; color: var(--ink); letter-spacing: -.02em; }
.lp-card.lime { background: var(--lime); } .lp-card.lime .k, .lp-card.lime .v { color: var(--lime-ink); }
.lp-ring { display: flex; align-items: center; gap: 12px; }
.lp-ring svg { width: 54px; height: 54px; transform: rotate(-90deg); flex: 0 0 auto; }
.lp-ring circle { fill: none; stroke-width: 7; }
.lp-ring .tr { stroke: var(--border); }
.lp-ring .fg { stroke: var(--violet); stroke-linecap: round; stroke-dasharray: 0 100; animation: lp-ring 1.6s 1s cubic-bezier(.2,.8,.2,1) forwards; }
.lp-chip { position: absolute; display: flex; align-items: center; gap: 8px; padding: 9px 13px; border-radius: 14px;
  background: var(--surface); border: 1px solid var(--border); box-shadow: 0 16px 40px rgba(0,0,0,.25);
  font-size: .8rem; font-weight: 700; color: var(--ink); white-space: nowrap; }
.lp-chip .dot { width: 26px; height: 26px; border-radius: 9px; display: grid; place-items: center; font-size: .72rem; font-weight: 800; }
.lp-chip.c1 { top: 47%; left: -38px; animation: lp-bob 5s ease-in-out infinite, lp-fade .8s 1.4s both; }
.lp-chip.c1 .dot { background: var(--violet); color: var(--violet-ink); }
.lp-chip.c2 { bottom: 16%; right: -26px; animation: lp-bob 6s 1s ease-in-out infinite, lp-fade .8s 1.7s both; }
.lp-chip.c2 .dot { background: var(--lime); color: var(--lime-ink); }
.lp-note { font-size: .72rem; color: var(--muted) !important; text-align: right; margin: 8px 6px 0 !important; }
/* ---- แถบรายชื่อหุ้นเลื่อนวน ---- */
.lp-strip { border-block: 1px solid var(--border); padding: 16px 0; overflow: hidden; position: relative;
  -webkit-mask-image: linear-gradient(90deg, transparent, #000 10%, #000 90%, transparent);
  mask-image: linear-gradient(90deg, transparent, #000 10%, #000 90%, transparent); }
.lp-track { display: flex; gap: 12px; width: max-content; animation: lp-marquee 46s linear infinite; }
.lp-strip:hover .lp-track { animation-play-state: paused; }
.lp-tick { display: inline-flex; align-items: center; gap: 8px; padding: 8px 14px; border-radius: 999px;
  background: var(--surface2); border: 1px solid var(--border); font-size: .86rem; font-weight: 700; color: var(--ink); }
.lp-tick em { font-style: normal; font-size: .66rem; font-weight: 800; padding: 2px 7px; border-radius: 999px; }
.lp-tick em.lo { background: var(--lime); color: var(--lime-ink); }
.lp-tick em.us { background: var(--violet); color: var(--violet-ink); }
.lp-tick em.th { background: var(--tint-cream); color: var(--ink); }
/* ---- ตัวเลขเด่น ---- */
@property --n { syntax: "<integer>"; inherits: false; initial-value: 0; }
.lp-stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; padding: 64px 0 24px; }
.lp-stat { padding: 22px 24px; border-radius: 22px; background: color-mix(in srgb, var(--surface) 75%, transparent); border: 1px solid var(--border); }
.lp-stat b { --n: var(--to); counter-reset: n var(--n); display: block; font-size: clamp(2.4rem, 4.4vw, 3.4rem); font-weight: 800;
  letter-spacing: -.03em; line-height: 1.1; color: var(--ink); }
.lp-stat b::after { content: counter(n); }
.lp-stat span { color: var(--muted); font-size: .95rem; font-weight: 600; }
.lp-stat:nth-child(2) { background: var(--lime); border-color: transparent; }
.lp-stat:nth-child(2) b, .lp-stat:nth-child(2) span { color: var(--lime-ink); }
/* ---- ฟังก์ชัน (bento grid) ---- */
.lp-head { padding: 72px 0 30px; }
.lp-bento { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
.lp-f { position: relative; overflow: hidden; border-radius: 26px; padding: 26px; background: color-mix(in srgb, var(--surface) 82%, transparent);
  border: 1px solid var(--border); transition: transform .35s cubic-bezier(.2,.8,.2,1), border-color .35s, box-shadow .35s; }
.lp-f::before { content: ""; position: absolute; inset: 0; background: radial-gradient(420px 220px at 100% 0%, var(--tint-lav), transparent 70%);
  opacity: 0; transition: opacity .35s; pointer-events: none; }
.lp-f:hover { transform: translateY(-6px); border-color: color-mix(in srgb, var(--accent) 45%, var(--border)); box-shadow: 0 26px 60px rgba(0,0,0,.22); }
.lp-f:hover::before { opacity: 1; }
.lp-f.w2 { grid-column: span 2; } .lp-f.w3 { grid-column: span 3; }
.lp-ic { width: 46px; height: 46px; border-radius: 14px; display: grid; place-items: center; background: var(--lime); color: var(--lime-ink);
  margin-bottom: 16px; }
.lp-ic.v { background: var(--violet); color: var(--violet-ink); }
.lp-ic .material-symbols-rounded { font-size: 24px; }
.lp-f .lp-h3 { font-size: 1.22rem !important; font-weight: 800 !important; margin: 0 0 6px !important; padding: 0 !important; color: var(--ink) !important; }
.lp-f p { color: var(--muted) !important; font-size: .95rem; margin: 0 !important; }
.lp-viz { margin-top: 20px; }
.lp-bars { display: grid; gap: 10px; }
.lp-bars div { display: grid; grid-template-columns: 170px 1fr 34px; align-items: center; gap: 12px; font-size: .84rem; color: var(--ink); font-weight: 600; }
.lp-bars i { height: 9px; border-radius: 9px; background: var(--border); position: relative; overflow: hidden; }
.lp-bars i::after { content: ""; position: absolute; inset: 0; width: var(--w); border-radius: 9px;
  background: linear-gradient(90deg, var(--violet), var(--accent)); transform-origin: left; animation: lp-grow 1.4s cubic-bezier(.2,.8,.2,1) both; }
.lp-bars b { text-align: right; font-size: .82rem; }
.lp-gauge { position: relative; width: 180px; height: 96px; margin: 0 auto; }
.lp-gauge svg { width: 180px; height: 96px; }
.lp-gauge .tr { fill: none; stroke: var(--border); stroke-width: 14; stroke-linecap: round; }
.lp-gauge .fg { fill: none; stroke: url(#lpgg); stroke-width: 14; stroke-linecap: round; stroke-dasharray: 0 100; animation: lp-gauge 1.8s .3s cubic-bezier(.2,.8,.2,1) forwards; }
.lp-gauge b { position: absolute; left: 0; right: 0; bottom: 0; text-align: center; font-size: 1.3rem; font-weight: 800; color: var(--ink); }
.lp-donut { width: 132px; height: 132px; border-radius: 50%; margin: 0 auto;
  background: conic-gradient(var(--lime) 0 38%, var(--violet) 38% 64%, var(--series3) 64% 84%, var(--series4) 84% 100%);
  -webkit-mask: radial-gradient(circle, transparent 50%, #000 51%); mask: radial-gradient(circle, transparent 50%, #000 51%);
  animation: lp-spin 1.6s cubic-bezier(.2,.8,.2,1) both; }
.lp-cols { display: flex; align-items: flex-end; gap: 10px; height: 110px; padding: 0 6px; }
.lp-cols i { flex: 1; border-radius: 10px 10px 4px 4px; height: var(--h); background: linear-gradient(180deg, var(--violet), color-mix(in srgb, var(--violet) 30%, transparent));
  transform-origin: bottom; animation: lp-rise-y 1.2s cubic-bezier(.2,.8,.2,1) both; }
.lp-cols i:nth-child(odd) { background: linear-gradient(180deg, var(--accent), color-mix(in srgb, var(--accent) 25%, transparent)); }
.lp-news { display: grid; gap: 10px; }
.lp-news div { display: flex; gap: 12px; align-items: center; }
.lp-news i { width: 44px; height: 34px; border-radius: 9px; background: var(--surface2); flex: 0 0 auto; }
.lp-news span { display: block; height: 8px; border-radius: 8px; background: var(--border); }
.lp-news span + span { margin-top: 6px; width: 60%; opacity: .6; }
.lp-news p { flex: 1; margin: 0 !important; }
.lp-learn { display: flex; justify-content: space-between; align-items: center; gap: 28px; flex-wrap: wrap; }
.lp-learn > div:first-child { flex: 1 1 360px; }
.lp-tags { display: flex; flex-wrap: wrap; gap: 10px; flex: 1 1 380px; justify-content: flex-end; }
.lp-tags span { padding: 10px 16px; border-radius: 999px; background: var(--surface2); border: 1px solid var(--border); font-weight: 700;
  font-size: .9rem; color: var(--ink); transition: background .25s, color .25s, transform .25s; }
.lp-tags span:hover { background: var(--lime); color: var(--lime-ink); transform: translateY(-2px); }
/* ---- จุดเด่นหุ้นลาว (แถบสีเข้มเสมอ) ---- */
.lp-lao { margin-top: 80px; border-radius: 34px; padding: 56px 52px; background:
  radial-gradient(600px 300px at 100% 0%, rgba(169,155,255,.28), transparent 65%),
  radial-gradient(500px 300px at 0% 100%, rgba(212,242,92,.14), transparent 65%), #111113;
  display: grid; grid-template-columns: 1.05fr 1fr; gap: 44px; align-items: center; color: #F3F3EE; }
.lp-lao .lp-h2 { color: #F3F3EE !important; }
.lp-lao .lp-kicker { color: #D4F25C; }
.lp-ul { list-style: none; padding: 0 !important; margin: 22px 0 0 !important; display: grid; gap: 14px; }
.lp-ul li { display: flex; gap: 12px; align-items: flex-start; color: #DADBD4 !important; font-size: 1rem; margin: 0 !important; }
.lp-ul li::before { content: "✓"; flex: 0 0 auto; width: 24px; height: 24px; border-radius: 8px; display: grid; place-items: center;
  background: #D4F25C; color: #121310; font-weight: 800; font-size: .8rem; margin-top: 2px; }
.lp-idx { border-radius: 24px; padding: 22px 22px 16px; background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.1); }
.lp-idx .k { color: #9B9CA3; font-size: .82rem; font-weight: 600; }
.lp-idx .v { font-size: 2.3rem; font-weight: 800; letter-spacing: -.03em; color: #F3F3EE; line-height: 1.2; }
.lp-idx .c { font-weight: 700; font-size: .9rem; }
.lp-idx svg { width: 100%; height: 110px; display: block; margin-top: 8px; }
.lp-idx .ln { fill: none; stroke: #D4F25C; stroke-width: 2.2; stroke-linejoin: round; }
.lp-codes { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-top: 16px; }
.lp-codes span { text-align: center; padding: 9px 4px; border-radius: 12px; background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.08);
  font-size: .8rem; font-weight: 800; color: #F3F3EE; transition: background .25s, color .25s; }
.lp-codes span:hover { background: #D4F25C; color: #121310; }
/* ---- เป้าหมายชีวิต: สไลด์โชว์ภาพเต็มแนวนอน เลื่อนเองทีละภาพแล้ววนกลับ (CSS ล้วน) ----
   ราง (track) มี 5 ช่อง = 4 ภาพ + ภาพแรกซ้ำท้าย → เลื่อนถึงช่องสุดท้ายแล้วกลับ 0 ได้เนียน ไม่เห็นรอยต่อ */
.lp-show { position: relative; overflow: hidden; cursor: grab; touch-action: pan-y; user-select: none; -webkit-user-select: none; outline: none; border-radius: 30px; aspect-ratio: 20 / 9; min-height: 380px; max-height: 600px; width: 100%; background: #111113; }
.lp-strack { display: flex; gap: 0 !important; width: 500%; height: 100%; will-change: transform; }
.lp-show.drag { cursor: grabbing; }
.lp-slide img { -webkit-user-drag: none; pointer-events: none; }
.lp-slide { position: relative; flex: 0 0 20%; height: 100%; overflow: hidden; isolation: isolate; }
.lp-slide img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; z-index: -2; animation: lp-kb 30s ease-in-out infinite alternate; }
@keyframes lp-kb { from { transform: scale(1.02); } to { transform: scale(1.1); } }
.lp-slide::after { content: ""; position: absolute; inset: 0; z-index: -1; background: linear-gradient(90deg, rgba(10,10,14,.86) 0%, rgba(10,10,14,.55) 34%, transparent 62%); }
.lp-slide.r::after { background: linear-gradient(270deg, rgba(10,10,14,.86) 0%, rgba(10,10,14,.55) 34%, transparent 62%); }
.lp-slide.b::after { background: linear-gradient(0deg, rgba(10,10,14,.88) 0%, rgba(10,10,14,.45) 32%, transparent 55%); }
.lp-slide .cap { position: absolute; top: 0; bottom: 0; left: 0; width: min(46%, 520px); padding: 48px 52px; display: flex; flex-direction: column; justify-content: center; color: #fff; }
.lp-slide.r .cap { left: auto; right: 0; }
.lp-slide.b .cap { top: auto; width: 100%; max-width: 760px; padding: 0 52px 58px; }
.lp-slide .tag { align-self: flex-start; padding: 6px 14px; border-radius: 999px; background: #D4F25C; color: #121310; font-weight: 800; font-size: .8rem; margin-bottom: 18px; }
.lp-slide .num { font-size: .82rem; font-weight: 700; letter-spacing: .14em; color: rgba(255,255,255,.6); margin-bottom: 8px; }
.lp-slide .lp-h3 { color: #fff !important; font-size: clamp(1.6rem, 3vw, 2.5rem) !important; font-weight: 800 !important; line-height: 1.25 !important;
  margin: 0 0 12px !important; padding: 0 !important; letter-spacing: -.01em; }
.lp-slide p { color: rgba(255,255,255,.86) !important; font-size: 1.05rem; margin: 0 !important; line-height: 1.6; }
.lp-sdots { position: absolute; left: 50%; bottom: 10px; transform: translateX(-50%); display: flex; gap: 4px; z-index: 3; }
.lp-dot { all: unset; box-sizing: border-box; cursor: pointer; padding: 12px 3px; }
.lp-dot::before { content: ""; display: block; width: 36px; height: 3px; border-radius: 3px; background: rgba(255,255,255,.32); transition: background .2s; }
.lp-dot:hover::before { background: rgba(255,255,255,.55); }
.lp-dot { position: relative; } .lp-dot::after { content: ""; position: absolute; left: 3px; top: 12px; height: 3px; width: 36px; border-radius: 3px; background: #D4F25C; transform: scaleX(0); transform-origin: left; }
.lp-dot.on::after { animation: lp-sdot 6s linear forwards; }
.lp-show.paused .lp-dot.on::after { animation-play-state: paused; }
@keyframes lp-sdot { from { transform: scaleX(0); } to { transform: scaleX(1); } }
/* ปุ่มหยุด/เล่น: ขีดเล็กๆ มุมขวาล่าง ไม่เด่น */
.lp-pp { all: unset; cursor: pointer; position: absolute; right: 14px; bottom: 6px; width: 34px; height: 34px; z-index: 3; opacity: .72; transition: opacity .2s; }
.lp-pp:hover, .lp-pp:focus-visible { opacity: 1; }
.lp-pp::before, .lp-pp::after { content: ""; position: absolute; top: 11px; width: 3px; height: 12px; border-radius: 2px; background: #fff; }
.lp-pp::before { left: 12px; } .lp-pp::after { left: 19px; }
.lp-show.paused .lp-pp::before { left: 13px; top: 10px; width: 0; height: 0; border-radius: 0; background: none; border-style: solid; border-width: 7px 0 7px 12px; border-color: transparent transparent transparent #fff; }
.lp-show.paused .lp-pp::after { display: none; }
/* ---- วิธีใช้ ---- */
.lp-steps { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; position: relative; }
.lp-step { position: relative; border-radius: 24px; padding: 26px; border: 1px solid var(--border); background: color-mix(in srgb, var(--surface) 82%, transparent); }
.lp-step .n { width: 44px; height: 44px; border-radius: 50%; display: grid; place-items: center; font-weight: 800; background: var(--ink); color: var(--bg); margin-bottom: 16px; }
.lp-step:nth-child(3) .n { background: var(--lime); color: var(--lime-ink); }
.lp-step .lp-h3 { font-size: 1.15rem !important; font-weight: 800 !important; margin: 0 0 6px !important; padding: 0 !important; color: var(--ink) !important; }
.lp-step p { color: var(--muted) !important; margin: 0 !important; }
.lp-step:not(:last-child)::after { content: ""; position: absolute; top: 48px; right: -17px; width: 18px; height: 2px; background: var(--border); }
/* ---- ปุ่มชวนสมัครท้ายหน้า ---- */
.st-key-lp_final { max-width: 1144px; margin: 88px auto 0; border-radius: 34px; padding: 56px 28px 60px !important; text-align: center;
  background: radial-gradient(500px 260px at 50% 0%, color-mix(in srgb, var(--violet) 45%, transparent), transparent 70%), var(--surface2);
  border: 1px solid var(--border); align-items: center; }
.st-key-lp_final > div { width: auto !important; }
.st-key-lp_final .lp-h2 { margin-top: 0 !important; }
.st-key-lp_final .lp-lead { margin: 0 auto !important; text-align: center; }
.st-key-lp_final .lp-h2 { text-align: center; }
.st-key-lp_goal_cta { padding: 40px 0 8px !important; }
.st-key-lp_cta_final button, .st-key-lp_cta_goals button { min-height: 54px; height: 54px; padding: 0 34px !important; border-radius: 999px !important; font-weight: 800; }
.lp-foot { padding: 40px 0 10px; display: flex; flex-wrap: wrap; justify-content: space-between; gap: 14px; color: var(--muted) !important; font-size: .85rem; }
.lp-foot p { margin: 0 !important; color: var(--muted) !important; }
.lp-foot .warn { flex-basis: 100%; padding-top: 14px; border-top: 1px solid var(--border); }
/* ---- แอนิเมชัน ---- */
@keyframes lp-up { from { opacity: 0; transform: translateY(26px); } to { opacity: 1; transform: none; } }
@keyframes lp-drop { from { opacity: 0; transform: translateY(-100%); } to { opacity: 1; transform: none; } }
@keyframes lp-pop { from { opacity: 0; transform: translateY(40px) scale(.96); } to { opacity: 1; transform: none; } }
@keyframes lp-fade { from { opacity: 0; } to { opacity: 1; } }
@keyframes lp-draw { to { stroke-dashoffset: 0; } }
@keyframes lp-ring { to { stroke-dasharray: 68 100; } }
@keyframes lp-gauge { to { stroke-dasharray: 62 100; } }
@keyframes lp-float { 0%, 100% { transform: translate(0, 0); } 50% { transform: translate(-30px, 26px); } }
@keyframes lp-bob { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-10px); } }
@keyframes lp-shine { to { background-position: 200% center; } }
@keyframes lp-marquee { to { transform: translateX(-50%); } }
@keyframes lp-grow { from { transform: scaleX(0); } }
@keyframes lp-rise-y { from { transform: scaleY(0); } }
@keyframes lp-spin { from { transform: rotate(-120deg) scale(.6); opacity: 0; } }
@keyframes lp-count { from { --n: 0; } }
@keyframes lp-rev { from { opacity: 0; transform: translateY(46px); } to { opacity: 1; transform: none; } }
/* เลื่อนหน้าแล้วค่อยๆ ปรากฏ: เบราว์เซอร์ที่รองรับ scroll-driven animation */
@supports (animation-timeline: view()) {
  .rv { animation: lp-rev linear both; animation-timeline: view(); animation-range: entry 0% cover 26%; }
  .rv .lp-bars i::after, .rv .lp-cols i, .rv .lp-donut, .rv .lp-gauge .fg { animation-timeline: view(); animation-range: entry 20% cover 45%;
    animation-duration: auto; animation-delay: 0s; animation-timing-function: linear; }
  .lp-stat b { animation: lp-count linear both; animation-timeline: view(); animation-range: entry 10% cover 40%; }
}
/* เบราว์เซอร์ที่ไม่รองรับ: สคริปต์ใส่ html.lp-js และ .in ให้เมื่อเลื่อนมาถึง */
.lp-js .rv:not(.in) { opacity: 0; transform: translateY(46px); }
.lp-js .rv:not(.in) * { animation-play-state: paused !important; }
.lp-js .rv.in { animation: lp-rev .9s cubic-bezier(.2,.8,.2,1) both; }
.lp-js .rv.in .lp-stat b, .lp-js .lp-stats.rv.in b { animation: lp-count 1.6s .2s ease-out both; }
/* ---- หน้าจอเล็ก ---- */
@media (max-width: 980px) {
  .lp-links { display: none; }
  .lp-bento, .lp-steps { grid-template-columns: 1fr 1fr; }
  .lp-slide .cap { width: 60%; padding: 36px; }
  .lp-f.w3 { grid-column: span 2; }
  .lp-lao { grid-template-columns: 1fr; padding: 40px 28px; }
  .lp-stats { grid-template-columns: 1fr 1fr; }
  .lp-chip.c1 { left: -8px; } .lp-chip.c2 { right: -8px; }
  .lp-step:not(:last-child)::after { display: none; }
}
@media (max-width: 640px) {
  .lp-wrap { padding: 0 16px; }
  .st-key-lp_nav { padding: 0 14px; gap: 6px !important; }
  .st-key-lp_login { display: none !important; }
  .st-key-lp_nav button { padding: 0 14px !important; }
  .st-key-lp_lang button, .st-key-lp_dark button { padding: 0 !important; width: 38px; }
  .lp-logo .lg-name small { display: none; }
  .st-key-lp_hero { padding: 104px 16px 24px; }
  .lp-bento, .lp-steps { grid-template-columns: 1fr; }
  .lp-show { aspect-ratio: auto; height: 460px; border-radius: 22px; }
  .lp-slide::after, .lp-slide.r::after, .lp-slide.b::after { background: linear-gradient(0deg, rgba(10,10,14,.9) 0%, rgba(10,10,14,.5) 45%, transparent 75%); }
  .lp-slide .cap, .lp-slide.r .cap, .lp-slide.b .cap { top: auto; left: 0; right: 0; width: 100%; max-width: none; padding: 22px 22px 46px; }
  .lp-slide .tag { margin-bottom: 10px; } .lp-slide p { font-size: .92rem; }
  .lp-f.w2, .lp-f.w3 { grid-column: auto; }
  .lp-bars div { grid-template-columns: 1fr 70px 30px; }
  .lp-win { transform: none; }
  .lp-chip { display: none; }
  .lp-stats { gap: 10px; padding-top: 40px; }
  .lp-stat { padding: 16px; }
  .lp-lao { border-radius: 26px; padding: 32px 20px; margin-top: 56px; }
  .lp-codes { grid-template-columns: repeat(3, 1fr); }
  .st-key-lp_final { margin: 56px 16px 0; padding: 40px 18px 44px !important; border-radius: 26px; }
  .lp-tags { justify-content: flex-start; }
}
@media (prefers-reduced-motion: reduce) {
  .stApp *, .stApp *::before, .stApp *::after { animation: none !important; transition: none !important; }
  .lp-line { stroke-dashoffset: 0; } .lp-area { opacity: 1; }
  .lp-ring .fg { stroke-dasharray: 68 100; } .lp-gauge .fg { stroke-dasharray: 62 100; }
}
</style>
"""

SLIDER_JS = """
<script>
(function () {
  if (window.__lpSlider) return; window.__lpSlider = true;
  var N = 4, EVERY = 6000;
  function setup(box) {
    if (box.__lp) return; box.__lp = true;
    var track = box.querySelector('.lp-strack'), dots = box.querySelectorAll('.lp-dot'), pp = box.querySelector('.lp-pp');
    var idx = 0, timer = null, drag = null;
    var paused = !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
    function pos(i, anim) { track.style.transition = anim ? 'transform .8s cubic-bezier(.65,0,.35,1)' : 'none'; track.style.transform = 'translateX(' + (-i * 20) + '%)'; }
    function mark(i) { for (var k = 0; k < dots.length; k++) { dots[k].classList.remove('on'); if (k === i % N) { void dots[k].offsetWidth; dots[k].classList.add('on'); } } }
    function schedule() { clearTimeout(timer); if (!paused) timer = setTimeout(function () { if (!box.isConnected) return; go(idx + 1); }, EVERY); }
    function go(i) {
      if (i < 0) { pos(N, false); void track.offsetWidth; i = N - 1; }
      idx = i; pos(i, true); mark(i); schedule();
      if (i === N) setTimeout(function () { if (idx === N) { idx = 0; pos(0, false); } }, 900);
    }
    for (var k = 0; k < dots.length; k++) (function (n) { dots[n].addEventListener('click', function (e) { e.stopPropagation(); go(n); }); })(k);
    pp.addEventListener('click', function (e) { e.stopPropagation(); paused = !paused; box.classList.toggle('paused', paused); schedule(); });
    pp.addEventListener('pointerdown', function (e) { e.stopPropagation(); });
    box.querySelector('.lp-sdots').addEventListener('pointerdown', function (e) { e.stopPropagation(); });
    box.addEventListener('pointerdown', function (e) {
      if (e.button) return;
      if (idx === N) { idx = 0; pos(0, false); }
      clearTimeout(timer); drag = { x: e.clientX, dx: 0, w: box.offsetWidth };
      box.classList.add('drag'); try { box.setPointerCapture(e.pointerId); } catch (x) {}
    });
    box.addEventListener('pointermove', function (e) {
      if (!drag) return; drag.dx = e.clientX - drag.x;
      track.style.transition = 'none'; track.style.transform = 'translateX(calc(' + (-idx * 20) + '% + ' + drag.dx + 'px))';
    });
    function end() {
      if (!drag) return; var d = drag; drag = null; box.classList.remove('drag');
      if (d.dx < -d.w * 0.15) go(idx + 1); else if (d.dx > d.w * 0.15) go(idx - 1); else go(idx);
    }
    box.addEventListener('pointerup', end); box.addEventListener('pointercancel', end);
    box.addEventListener('keydown', function (e) { if (e.key === 'ArrowRight') go(idx + 1); else if (e.key === 'ArrowLeft') go(idx - 1); });
    pos(0, false); mark(0); if (paused) box.classList.add('paused'); schedule();
  }
  function scan() { document.querySelectorAll('.lp-show').forEach(setup); }
  scan(); new MutationObserver(scan).observe(document.body, { childList: true, subtree: true });
})();
</script>
"""

# เบราว์เซอร์ที่ยังไม่รองรับ scroll-driven animation (เช่น Firefox) → ใช้ IntersectionObserver แทน
REVEAL_JS = """
<script>
(function () {
  if (window.__lpReveal) return; window.__lpReveal = true;
  if (window.CSS && CSS.supports && CSS.supports('animation-timeline: view()')) return;
  if (!('IntersectionObserver' in window)) return;
  document.documentElement.classList.add('lp-js');
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
  }, { threshold: 0.12 });
  function scan() { document.querySelectorAll('.rv:not(.in)').forEach(function (el) { io.observe(el); }); }
  scan(); new MutationObserver(scan).observe(document.body, { childList: true, subtree: true });
})();
</script>
"""


def _icon(name, violet=False):
    return f'<div class="lp-ic{" v" if violet else ""}"><span class="material-symbols-rounded">{name}</span></div>'


def render():
    lang = st.session_state.get("lang", "lo")
    md(CSS)   # <style> ต้องใส่ผ่าน st.markdown (st.html ตัด <style> ออกเมื่อไม่มีเนื้อหาอื่น)
    st.html(REVEAL_JS, unsafe_allow_javascript=True)
    st.html(SLIDER_JS, unsafe_allow_javascript=True)
    st.html(heatmap.JS, unsafe_allow_javascript=True)
    md(f"<style>{heatmap.CSS}</style>")
    idx = _lsx_index()

    # ---------- แถบเมนูลอยด้านบน ----------
    with st.container(key="lp_nav", horizontal=True, vertical_alignment="center"):
        _html(f'<div class="lp-brand"><a class="lp-logo" href="#lp-top">{brand.img("icon", None, "lg-icon")}<span class="lg-name">{brand.SHORT}<small>{brand.SUB}</small></span></a>'
                f'<nav class="lp-links"><a href="#lp-features">{L("nav_features")}</a><a href="#lp-lao">{L("nav_lao")}</a>'
                f'<a href="#lp-goals">{L("g_kicker")}</a><a href="#lp-how">{L("nav_how")}</a></nav></div>')
        st.button("EN" if lang == "lo" else "ລາວ", key="lp_lang", on_click=_flip_lang, help=t("language"))
        st.button(":material/light_mode:" if st.session_state.dark_pref else ":material/dark_mode:", key="lp_dark",
                  on_click=_flip_dark, help=t("dark_mode"))
        st.button(L("signin"), key="lp_login", on_click=_go, args=("login",))
        st.button(L("signup"), key="lp_register", on_click=_go, args=("register",))

    # ---------- ส่วนเปิด (hero) ----------
    with st.container(key="lp_hero"):
        left, right = st.columns([1.08, 1], gap="large", vertical_alignment="center")
        with left:
            _html(f'<div id="lp-top" class="lp-sec"></div><div class="lp-pill"><b>LSX</b>{L("hero_pill")}</div>'
                    f'<div role="heading" aria-level="1" class="lp-h1"><span>{L("hero_h1a")}</span><span class="lp-grad">{L("hero_h1b")}</span></div>'
                    f'<p class="lp-sub">{L("hero_sub")}</p>')
            with st.container(key="lp_hero_cta", horizontal=True):
                st.button(f'{L("signup_free")}  →', key="lp_cta_start", on_click=_go, args=("register",))
                st.button(L("signin"), key="lp_cta_login", on_click=_go, args=("login",))
            _html(f'<p class="lp-trust">{L("hero_trust")}</p>')
        with right:
            chart = ""
            if idx:
                line, area = _paths(idx["vals"], 400, 130)
                chart = (f'<div class="lp-row" style="margin-top:14px"><div><div class="lp-tk">{L("mock_index")}</div>'
                         f'<div class="lp-px">{idx["last"]:,.2f}</div></div>'
                         f'<div class="lp-chg{" dn" if idx["chg"] < 0 else ""}">{idx["chg"]:+.1f}%<br>'
                         f'<span style="color:var(--muted);font-weight:600">{L("l_1y")}</span></div></div>'
                         f'<div class="lp-chart"><svg viewBox="0 0 400 130" preserveAspectRatio="none">'
                         f'<defs><linearGradient id="lpg" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="var(--accent)" stop-opacity=".32"/>'
                         f'<stop offset="1" stop-color="var(--accent)" stop-opacity="0"/></linearGradient></defs>'
                         f'<path class="lp-area" d="{area}"/><path class="lp-line" pathLength="1" d="{line}"/></svg></div>')
            _html(f'''
<div class="lp-mock">
  <div class="lp-win">
    <div class="lp-bar"><i></i><i></i><i></i><span>meridian · BCEL.LSX</span></div>
    <div class="lp-row"><div><div class="lp-tk">BCEL · LSX</div><div class="lp-nm">Banque Pour Le Commerce Exterieur Lao</div></div>
      <div class="lp-px">₭4,060</div></div>
    {chart}
    <div class="lp-cards">
      <div class="lp-card"><div class="lp-ring"><svg viewBox="0 0 80 80"><circle class="tr" cx="40" cy="40" r="32" pathLength="100"/>
        <circle class="fg" cx="40" cy="40" r="32" pathLength="100"/></svg>
        <div><div class="k">{L("mock_score")}</div><div class="v">6.79<small style="font-size:.8rem;color:var(--muted)"> /10</small></div></div></div></div>
      <div class="lp-card lime"><div class="k">{L("mock_fair")}</div><div class="v">₭10,226</div></div>
    </div>
  </div>
  <div class="lp-chip c1"><span class="dot">β</span>Beta 0.74</div>
  <div class="lp-chip c2"><span class="dot">%</span>VaR 95% · 2.3%</div>
  <p class="lp-note">{L("mock_note")}</p>
</div>''')

    # ---------- แถบรายชื่อหุ้น (เลื่อนวนไม่สิ้นสุด: ใส่ซ้ำ 2 ชุดแล้วเลื่อนครึ่งหนึ่ง) ----------
    ticks = ([(c, "lo", "LSX") for c in LAO_CODES] + [(c, "us", "US") for c in US_CODES] + [(c, "th", "SET") for c in TH_CODES])
    one = "".join(f'<span class="lp-tick">{c}<em class="{k}">{m}</em></span>' for c, k, m in ticks)
    _html(f'<div class="lp-strip" aria-label="{L("strip")}"><div class="lp-track">{one}{one}</div></div>')

    # ---------- ตัวเลขเด่น ----------
    _html(f'''
<div class="lp-wrap"><div class="lp-stats rv">
  <div class="lp-stat"><b style="--to:3"></b><span>{L("st_markets")}</span></div>
  <div class="lp-stat"><b style="--to:12"></b><span>{L("st_lao")}</span></div>
  <div class="lp-stat"><b style="--to:5"></b><span>{L("st_factors")}</span></div>
  <div class="lp-stat"><b style="--to:0"></b><span>{L("st_cost")}</span></div>
</div></div>''')

    # ---------- ฟังก์ชัน ----------
    bars = "".join(f'<div><span>{n}</span><i style="--w:{w}%"></i><b>{w}</b></div>'
                   for n, w in zip(L("f1_b"), (86, 87, 86, 57, 100)))
    cols = "".join(f'<i style="--h:{h}%;animation-delay:{i * .08:.2f}s"></i>' for i, h in enumerate((38, 52, 47, 66, 72, 88, 80, 96)))
    tags = "".join(f"<span>{x}</span>" for x in L("f6_tags"))
    _html(f'''
<div class="lp-wrap lp-sec" id="lp-features">
  <div class="lp-head rv"><div class="lp-kicker">{L("f_kicker")}</div><div role="heading" aria-level="2" class="lp-h2">{L("f_h2")}</div><p class="lp-lead">{L("f_sub")}</p></div>
  <div class="lp-bento">
    <div class="lp-f w2 rv">{_icon("insights")}<div role="heading" aria-level="3" class="lp-h3">{L("f1_h")}</div><p>{L("f1_p")}</p><div class="lp-viz lp-bars">{bars}</div></div>
    <div class="lp-f rv">{_icon("shield", True)}<div role="heading" aria-level="3" class="lp-h3">{L("f2_h")}</div><p>{L("f2_p")}</p>
      <div class="lp-viz lp-gauge"><svg viewBox="0 0 180 96"><defs><linearGradient id="lpgg" x1="0" x2="1">
        <stop offset="0" stop-color="#4FD8A0"/><stop offset=".55" stop-color="#FFC24D"/><stop offset="1" stop-color="#FF7A7A"/></linearGradient></defs>
        <path class="tr" d="M14,88 A76,76 0 0 1 166,88" pathLength="100"/><path class="fg" d="M14,88 A76,76 0 0 1 166,88" pathLength="100"/></svg><b>VaR 95%</b></div></div>
    <div class="lp-f rv">{_icon("pie_chart")}<div role="heading" aria-level="3" class="lp-h3">{L("f3_h")}</div><p>{L("f3_p")}</p><div class="lp-viz"><div class="lp-donut"></div></div></div>
    <div class="lp-f rv">{_icon("bar_chart", True)}<div role="heading" aria-level="3" class="lp-h3">{L("f4_h")}</div><p>{L("f4_p")}</p><div class="lp-viz lp-cols">{cols}</div></div>
    <div class="lp-f rv">{_icon("newspaper")}<div role="heading" aria-level="3" class="lp-h3">{L("f5_h")}</div><p>{L("f5_p")}</p>
      <div class="lp-viz lp-news"><div><i></i><p><span></span><span></span></p></div><div><i></i><p><span></span><span></span></p></div>
      <div><i></i><p><span></span><span></span></p></div></div></div>
    <div class="lp-f w3 rv"><div class="lp-learn"><div>{_icon("school", True)}<div role="heading" aria-level="3" class="lp-h3">{L("f6_h")}</div><p>{L("f6_p")}</p></div>
      <div class="lp-tags">{tags}</div></div></div>
  </div>
</div>''')

    # ---------- แผนที่ความร้อน LSX: ซ้าย = หัวข้อ + ตัวนับ ขึ้น/ลง/ไม่เปลี่ยน + แถบสี, ขวา = การ์ดแผนที่ ----------
    hm = heatmap.data()
    if hm:
        tiles, data_attr = heatmap.tiles_html(hm), heatmap.data_attr(hm)
        _html(f'''
<div class="lp-wrap lp-sec" id="lp-heat">
  <div class="lp-hmsec rv" data-hm="{data_attr}" data-last="{esc(L("hm_last"))}">
    <div class="hm-copy">
      <div class="lp-kicker">{L("hm_kicker")}</div>
      <div role="heading" aria-level="2" class="lp-h2">{L("hm_h2")}</div>
      <p class="lp-lead">{L("hm_lead")}</p>
      <div class="hm-stats" aria-live="off">
        <div class="up"><b class="hm-up">0</b><span>{L("hm_up")}</span></div>
        <div class="dn"><b class="hm-dn">0</b><span>{L("hm_dn")}</span></div>
        <div class="fl"><b class="hm-fl">0</b><span>{L("hm_fl")}</span></div>
      </div>
      <div class="hm-scale"><div class="k">{L("hm_scale")}</div><div class="bar"></div>
        <div class="ticks"><span>−5%</span><span>0</span><span>+5%</span></div></div>
    </div>
    <div class="lp-heat">
      <div class="hm-head"><div><div class="hm-title">{L("hm_title")}</div><div class="hm-sub">{L("hm_sub")}</div></div>
        <div class="hm-date"><i></i><span class="hm-d">–</span></div></div>
      <div class="hm-grid">{tiles}</div>
      <div class="hm-foot"><div class="hm-prog"><i></i></div><span>{L("hm_replay").format(n=len(hm["days"]))} · {L("hm_note")}</span></div>
    </div>
  </div>
</div>''')

    # ---------- จุดเด่นหุ้นลาว ----------
    items = "".join(f"<li>{x}</li>" for x in L("l_items"))
    codes = "".join(f"<span>{c}</span>" for c in LAO_CODES)
    idx_card = ""
    if idx:
        line, _ = _paths(idx["vals"], 400, 110)
        d = date.fromisoformat(idx["date"]).strftime("%d/%m/%Y")
        color = "#5BE3A4" if idx["chg"] >= 0 else "#FF7A7A"
        idx_card = (f'<div class="k">LSX Composite · {L("l_asof")} {d}</div><div class="v">{idx["last"]:,.2f}</div>'
                    f'<div class="c" style="color:{color}">{idx["chg"]:+.1f}% · {L("l_1y")}</div>'
                    f'<svg viewBox="0 0 400 110" preserveAspectRatio="none"><path class="ln" d="{line}"/></svg>')
    _html(f'''
<div class="lp-wrap lp-sec" id="lp-lao"><div class="lp-lao rv">
  <div><div class="lp-kicker">{L("l_kicker")}</div><div role="heading" aria-level="2" class="lp-h2">{L("l_h2")}</div><ul class="lp-ul">{items}</ul></div>
  <div><div class="lp-idx">{idx_card}</div><div class="lp-codes">{codes}</div></div>
</div></div>''')

    # ---------- เป้าหมายชีวิต (รูปคนจาก Unsplash ในโฟลเดอร์ static/photos) ----------
    tags_g = {"lo": ("ແຜນການເງິນ", "ກະສຽນອາຍຸ", "ຄອບຄົວ", "ເລີ່ມຕົ້ນ"), "en": ("Planning", "Retirement", "Family", "First step")}[lang]
    # (ไฟล์ภาพ, คีย์ข้อความ, ด้านที่วางข้อความ: "" = ซ้าย / "r" = ขวา / "b" = ล่าง — วางฝั่งตรงข้ามกับหน้าคนในภาพ)
    goals = list(zip(("plan", "retire", "edu", "young"), ("g1", "g2", "g3", "g4"), ("", "b", "", ""), tags_g))
    def slide(n, img, k, side, tag, clone=False):
        hide = ' aria-hidden="true"' if clone else ""
        return (f'<div class="lp-slide {side}"{hide}><img src="/app/static/photos/{img}.jpg" alt="{"" if clone else esc(L(k + "_h"))}" loading="{"lazy" if n else "eager"}">'
                f'<div class="cap"><span class="tag">{tag}</span><div class="num">0{n + 1} / 04</div>'
                f'<div role="heading" aria-level="3" class="lp-h3">{L(k + "_h")}</div><p>{L(k + "_p")}</p></div></div>')
    dots = "".join(f'<button class="lp-dot" type="button" data-i="{i}" aria-label="{i + 1}/4"></button>' for i in range(4))
    slides = "".join(slide(n, *g) for n, g in enumerate(goals)) + slide(0, *goals[0], clone=True)
    _html(f'''
<div class="lp-wrap lp-sec" id="lp-goals" style="margin-top:88px">
  <div class="lp-head rv"><div class="lp-kicker">{L("g_kicker")}</div><div role="heading" aria-level="2" class="lp-h2">{L("g_h2")}</div><p class="lp-lead">{L("g_sub")}</p></div>
  <div class="lp-show rv" tabindex="0" role="group" aria-roledescription="carousel" aria-label="{L("g_kicker")}"><div class="lp-strack">{slides}</div><div class="lp-sdots">{dots}</div><button class="lp-pp" type="button" aria-label="Pause / Play"></button></div>
</div>''')
    with st.container(key="lp_goal_cta", horizontal=True, horizontal_alignment="center"):
        st.button(L("g_cta"), key="lp_cta_goals", on_click=_go, args=("register",))

    # ---------- วิธีใช้ ----------
    steps = "".join(f'<div class="lp-step rv" style="animation-delay:{i * .1:.1f}s"><div class="n">{i + 1}</div>'
                    f'<div role="heading" aria-level="3" class="lp-h3">{L(f"h{i + 1}_h")}</div><p>{L(f"h{i + 1}_p")}</p></div>' for i in range(3))
    _html(f'''
<div class="lp-wrap lp-sec" id="lp-how">
  <div class="lp-head rv"><div class="lp-kicker">{L("h_kicker")}</div><div role="heading" aria-level="2" class="lp-h2">{L("h_h2")}</div></div>
  <div class="lp-steps">{steps}</div>
</div>''')

    # ---------- ปุ่มชวนสมัคร ----------
    with st.container(key="lp_final"):
        _html(f'<div role="heading" aria-level="2" class="lp-h2">{L("cta_h2")}</div><p class="lp-lead">{L("cta_p")}</p>')
        st.button(f'{L("signup_free")}  →', key="lp_cta_final", on_click=_go, args=("register",))

    # ---------- ท้ายเว็บ ----------
    _html(f'''
<div class="lp-wrap"><div class="lp-foot">
  <p><b style="color:var(--ink)">{brand.NAME}</b> · {L("foot_project")}</p><p>{L("foot_data")}</p>
  <p class="warn">⚠️ {esc(t("disclaimer"))}</p>
</div></div>''')
