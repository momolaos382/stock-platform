# =====================================================
# login.py — หน้าเข้าสู่ระบบ และ สมัครสมาชิก (เต็มหน้าจอ)
#   ซ้าย = แผงภาพ (สีม่วงเข้มเสมอ) มีโลโก้ ปุ่มกลับหน้าเว็บ และข้อความสโลแกนที่สลับไปมา
#   ขวา = ฟอร์ม (สีตามธีม)  สลับ "เข้าสู่ระบบ / สมัคร" ด้วยลิงก์ใต้หัวข้อ (st.session_state.auth_view)
#   สมัครสำเร็จ → ขึ้นข้อความสำเร็จ + สลับไปหน้าเข้าสู่ระบบ + กรอกชื่อผู้ใช้/รหัสผ่านที่เพิ่งสร้างให้เลย
# =====================================================
import streamlit as st
from core import auth, brand
from core.i18n import t
from core.ui import md, esc

TXT = {
    "back": {"lo": "ກັບໄປໜ້າເວັບ", "en": "Back to website"},
    "h_login": {"lo": "ເຂົ້າສູ່ລະບົບ", "en": "Welcome back"},
    "h_reg": {"lo": "ສ້າງບັນຊີ", "en": "Create an account"},
    "have": {"lo": "ມີບັນຊີແລ້ວ?", "en": "Already have an account?"},
    "nohave": {"lo": "ຍັງບໍ່ມີບັນຊີ?", "en": "Don't have an account yet?"},
    "go_login": {"lo": "ເຂົ້າສູ່ລະບົບ", "en": "Log in"},
    "go_reg": {"lo": "ສ້າງບັນຊີຟຣີ", "en": "Create one free"},
    "agree": {"lo": "ຂ້ອຍເຂົ້າໃຈວ່ານີ້ເປັນເຄື່ອງມືຊ່ວຍຕັດສິນໃຈ ບໍ່ແມ່ນຄຳແນະນຳການລົງທຶນ",
              "en": "I understand this is a decision aid, not investment advice"},
    "agree_need": {"lo": "ກະລຸນາໝາຍຖືກໃນຊ່ອງຮັບຊາບກ່ອນສ້າງບັນຊີ", "en": "Please tick the box before creating an account"},
    "ok_created": {"lo": "ສ້າງບັນຊີສຳເລັດແລ້ວ! ກົດເຂົ້າສູ່ລະບົບໄດ້ເລີຍ", "en": "Account created! Just press Log in"},
    "pw_hint": {"lo": "ຢ່າງໜ້ອຍ 6 ຕົວອັກສອນ", "en": "At least 6 characters"},
    # 3 ฉากของแผงซ้าย: (ป้ายเล็ก, หัวข้อ, คำอธิบาย) — แต่ละฉากมีพื้นหลัง ภาพวาด ไอคอน และฟอนต์ของตัวเอง
    "scenes": {"lo": [("ຄວາມຊັດເຈນ", "ລົງທຶນ ດ້ວຍຄວາມຊັດເຈນ", "ຄະແນນຄຸນນະພາບ ແລະ ມູນຄ່າທີ່ເໝາະສົມ ໃນໜ້າດຽວ"),
                      ("ສາມຕະຫຼາດ", "ສາມຕະຫຼາດ ໃນມຸມມອງດຽວ", "ຮຸ້ນລາວ LSX, ສະຫະລັດ ແລະ ໄທ ທຽບກັນໄດ້ທັນທີ"),
                      ("ຄວາມສ່ຽງ", "ຮູ້ຄ່າ ຮູ້ສ່ຽງ ກ່ອນຕັດສິນໃຈ", "ວັດຄວາມຜັນຜວນ, VaR ແລະ ການຂາດທຶນສູງສຸດ ກ່ອນລົງທຶນ")],
               "en": [("Clarity", "Invest with clarity.", "Quality score and fair value, side by side."),
                      ("Three markets", "Three markets. One view.", "Lao LSX, US and Thai stocks, compared in seconds."),
                      ("Risk", "Know the value and the risk.", "Volatility, VaR and drawdown, before you commit.")]},
}


def X(k):
    return TXT[k]["lo" if st.session_state.get("lang", "lo") == "lo" else "en"]


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@700&display=swap');
header[data-testid="stHeader"] { display: none !important; }
[data-testid="stMainBlockContainer"] { background: transparent !important; border: 0 !important; box-shadow: none !important;
  -webkit-backdrop-filter: none !important; backdrop-filter: none !important; border-radius: 0 !important;
  padding: 24px !important; margin: 0 !important; max-width: 100% !important; }
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] { gap: 0 !important; }   /* กล่อง <style> ที่ว่างเปล่าไม่ต้องกินช่องว่าง */
/* ---- หน้าต่างเต็มจอ ---- */
.st-key-auth_card { min-height: calc(100vh - 48px); border-radius: 28px; overflow: hidden; background: var(--surface);
  border: 1px solid var(--border); box-shadow: 0 30px 80px rgba(20,10,60,.18); padding: 0 !important; gap: 0 !important;
  animation: au-in .6s cubic-bezier(.2,.8,.2,1) both; }
.st-key-auth_card [data-testid="stHorizontalBlock"]:has(.au-art) { min-height: calc(100vh - 50px); gap: 0 !important; align-items: stretch; }
@keyframes au-in { from { opacity: 0; transform: translateY(18px); } to { opacity: 1; transform: none; } }
/* ---- แผงภาพซ้าย ---- */
.st-key-auth_card [data-testid="stColumn"]:first-child { position: relative; padding: 14px; }
.au-art { position: relative; overflow: hidden; border-radius: 20px; min-height: calc(100vh - 78px); color: #F3F3EE; display: flex;
  flex-direction: column; justify-content: space-between; padding: 30px 32px 34px; background: #0C0726; isolation: isolate; }
/* ---- 3 ฉาก ซ้อนกันเต็มแผง แล้วค่อยๆ สลับ (15 วินาที/รอบ, ฉากละ 5 วิ) ---- */
.au-scene { position: absolute; inset: 0; z-index: -1; opacity: 0; animation: au-scene 15s infinite; display: flex; flex-direction: column;
  justify-content: flex-end; padding: 100px 40px 84px; }
.au-scene.s2, .au-scene.s2 * { animation-delay: 5s; } .au-scene.s3, .au-scene.s3 * { animation-delay: 10s; }
@keyframes au-scene { 0% { opacity: 0; } 4%, 31% { opacity: 1; } 36%, 100% { opacity: 0; } }
.au-scene svg.bg { flex: 1 1 0; min-height: 0; width: 100%; max-height: 360px; margin-bottom: 18px; overflow: visible; }
.au-scene .ic { width: 54px; height: 54px; display: grid; place-items: center; margin-bottom: 20px; }
.au-scene .ic .material-symbols-rounded { font-size: 28px; }
.au-scene .k { font-size: .82rem; font-weight: 700; letter-spacing: .04em; text-transform: uppercase; margin-bottom: 10px; }
.au-scene .t { margin: 0 0 12px !important; line-height: 1.2 !important; }
.au-scene .d { margin: 0 !important; font-size: 1rem; max-width: 420px; line-height: 1.6; }
.au-scene .ic, .au-scene .k, .au-scene .t, .au-scene .d { animation: au-rise 15s infinite; }
.au-scene .k { animation-name: au-rise2; } .au-scene .t { animation-name: au-rise3; } .au-scene .d { animation-name: au-rise4; }
@keyframes au-rise  { 0% { opacity: 0; transform: translateY(22px); } 6%, 100% { opacity: 1; transform: none; } }
@keyframes au-rise2 { 0%, 1.5% { opacity: 0; transform: translateY(22px); } 7.5%, 100% { opacity: 1; transform: none; } }
@keyframes au-rise3 { 0%, 3% { opacity: 0; transform: translateY(26px); } 9%, 100% { opacity: 1; transform: none; } }
@keyframes au-rise4 { 0%, 4.5% { opacity: 0; transform: translateY(22px); } 10.5%, 100% { opacity: 1; transform: none; } }
/* ฉาก 1 — ม่วงเข้ม · กราฟเส้นขึ้น · ตัวหนาสมัยใหม่ */
.au-scene.s1 { background: radial-gradient(900px 600px at 85% -10%, #7B5CFF 0%, transparent 60%), linear-gradient(160deg, #1B1050, #0C0726 72%); }
.au-scene.s1 .ic { border-radius: 16px; background: #D4F25C; color: #15140F; }
.au-scene.s1 .k { color: #D4F25C; }
.stApp .au-scene.s1 .t { font-size: clamp(2rem, 3.2vw, 2.9rem) !important; font-weight: 800 !important; letter-spacing: -.02em; color: #fff !important; }
.au-scene.s1 .d { color: #CFC8F5 !important; }
.au-scene.s1 .ln { fill: none; stroke: #D4F25C; stroke-width: 3; stroke-linecap: round; stroke-dasharray: 1; stroke-dashoffset: 1; animation: au-draw 15s infinite; }
.au-scene.s1 .ar { fill: url(#au-g1); opacity: 0; animation: au-area 15s infinite; }
.au-scene.s1 .grid line { stroke: rgba(255,255,255,.07); }
.au-scene.s1 .pt { fill: #D4F25C; opacity: 0; animation: au-area 15s infinite; }
@keyframes au-draw { 0%, 3% { stroke-dashoffset: 1; } 22%, 100% { stroke-dashoffset: 0; } }
@keyframes au-area { 0%, 14% { opacity: 0; } 24%, 100% { opacity: 1; } }
/* ฉาก 2 — เขียวมรกตกลางคืน · วงกลม 3 ตลาดซ้อนกัน · ตัวอักษรมีเชิง (serif) */
.au-scene.s2 { background: radial-gradient(800px 560px at 15% 0%, #16A37F 0%, transparent 60%), linear-gradient(170deg, #06392F, #031A16 75%); }
.au-scene.s2 .ic { border-radius: 50%; border: 1.5px solid #8FF0CF; color: #8FF0CF; }
.au-scene.s2 .k { color: #8FF0CF; }
.stApp .au-scene.s2 .t, .stApp .au-scene.s2 .t * { font-family: inherit !important; font-style: normal;
  font-weight: 800 !important; font-size: clamp(2rem, 3.2vw, 2.9rem) !important; letter-spacing: -.03em; color: #F2FFF9 !important; }
.au-scene.s2 .d { color: #B5E6D6 !important; }
.au-scene.s2 .row rect { fill: rgba(255,255,255,.06); stroke: rgba(143,240,207,.18); stroke-width: 1; }
.au-scene.s2 .row text { font-size: 17px; font-weight: 800; letter-spacing: .1em; fill: #CFF7E8; }
.au-scene.s2 .row path { fill: none; stroke-width: 3.2; stroke-linecap: round; stroke-dasharray: 1; stroke-dashoffset: 1; animation: au-draw 15s infinite; }
.au-scene.s2 .row circle { opacity: 0; animation: au-area 15s infinite; }
.au-scene.s2 .r1 path { stroke: #8FF0CF; } .au-scene.s2 .r1 circle { fill: #8FF0CF; }
.au-scene.s2 .r2 path { stroke: #FFD27A; animation-delay: 5.6s; } .au-scene.s2 .r2 circle { fill: #FFD27A; animation-delay: 5.6s; }
.au-scene.s2 .r3 path { stroke: #B8AAFF; animation-delay: 6.2s; } .au-scene.s2 .r3 circle { fill: #B8AAFF; animation-delay: 6.2s; }
/* ภาษาลาว: ไม่ใช้ตัวเอียง/เชิง (ลาวไม่มีตัวเอียงจริง เบราว์เซอร์เอียงเทียมแล้วไม่สวย) ใช้ตัวหนาสะอาดแทน */
.stApp .au-art.lo .au-scene.s2 .t, .stApp .au-art.lo .au-scene.s2 .t * { font-family: 'Lao Local', 'Noto Sans Lao', sans-serif !important; font-style: normal; font-weight: 700 !important; letter-spacing: 0; }
/* ฉาก 3 — สีมะนาวสว่าง · มาตรวัดความเสี่ยง · ตัวอักษรหนาแน่นสีเข้ม */
.au-scene.s3 { background: radial-gradient(700px 500px at 100% 100%, #F5FFC8 0%, transparent 60%), linear-gradient(200deg, #D4F25C, #B6DB33 80%); }
.au-scene.s3 .ic { border-radius: 14px; background: #15140F; color: #D4F25C; }
.au-scene.s3 .k { color: #3D4A0E; }
.stApp .au-scene.s3 .t, .stApp .au-scene.s3 .t * { font-family: 'Space Grotesk', 'Lao Local', 'Noto Sans Lao', sans-serif !important; font-weight: 700 !important;
  font-size: clamp(2rem, 3.2vw, 2.9rem) !important; letter-spacing: -.035em; color: #15140F !important; }
.au-scene.s3 .d { color: #2F3A0A !important; }
.au-scene.s3 .gt { fill: none; stroke: rgba(21,20,15,.14); stroke-width: 22; stroke-linecap: round; }
.au-scene.s3 .gf { fill: none; stroke: #15140F; stroke-width: 22; stroke-linecap: round; stroke-dasharray: 0 100; animation: au-gauge 15s infinite; }
.au-scene.s3 .nd { transform-origin: 300px 300px; animation: au-needle 15s cubic-bezier(.3,1.6,.5,1) infinite; }
.au-scene.s3 .tk { stroke: rgba(21,20,15,.35); stroke-width: 2; }
@keyframes au-gauge { 0%, 4% { stroke-dasharray: 0 100; } 20%, 100% { stroke-dasharray: 38 100; } }
@keyframes au-needle { 0%, 4% { transform: rotate(-90deg); } 20%, 100% { transform: rotate(-21deg); } }
/* ฉาก 3 พื้นสว่าง → โลโก้/ปุ่ม/จุดเปลี่ยนเป็นสีเข้มช่วงนั้น */
.au-logo, .au-cap { position: relative; z-index: 2; }
.au-logo { display: flex; align-items: center; gap: 12px; }
.au-logoimg { height: 36px; width: auto; display: block; }
.au-name { font-weight: 800; font-size: 1.15rem; color: #F3F3EE; display: flex; flex-direction: column; line-height: 1.05; animation: au-ink 15s infinite; }
.au-name small { font-size: .62rem; font-weight: 600; letter-spacing: .16em; text-transform: uppercase; color: inherit; opacity: .7; margin-top: 2px; }
.au-logoimg { animation: au-inv 15s infinite; }
@keyframes au-ink { 0%, 66% { color: #F3F3EE; } 70%, 97% { color: #15140F; } 100% { color: #F3F3EE; } }
@keyframes au-inv { 0%, 66% { filter: none; } 70%, 97% { filter: invert(1) brightness(.15); } 100% { filter: none; } }
.au-cap { display: flex; justify-content: flex-start; padding-left: 8px; }
.au-dots { display: flex; gap: 8px; }
.au-dots i { width: 30px; height: 4px; border-radius: 4px; background: rgba(255,255,255,.28); position: relative; overflow: hidden; animation: au-dotbg 15s infinite; }
.au-dots i::after { content: ""; position: absolute; inset: 0; background: #fff; transform: scaleX(0); transform-origin: left; animation: au-dot 15s linear infinite; }
.au-dots i:nth-child(2)::after { animation-delay: 5s; } .au-dots i:nth-child(3)::after { animation-delay: 10s; }
.au-dots i:nth-child(3)::after { background: #15140F; }
@keyframes au-dot { 0% { transform: scaleX(0); } 33% { transform: scaleX(1); } 33.1%, 100% { transform: scaleX(0); } }
@keyframes au-dotbg { 0%, 66% { background: rgba(255,255,255,.28); } 70%, 97% { background: rgba(21,20,15,.18); } 100% { background: rgba(255,255,255,.28); } }
/* ปุ่มกลับหน้าเว็บ (ลอยมุมขวาบนของแผงภาพ) */
.st-key-auth_back { position: absolute; top: 40px; right: 40px; z-index: 5; width: auto !important; }
.st-key-auth_back button { min-height: 36px; border-radius: 999px !important; padding: 0 16px !important; border: 0 !important;
  background: var(--au-bb, rgba(255,255,255,.16)) !important; -webkit-backdrop-filter: blur(8px); backdrop-filter: blur(8px); }
.st-key-auth_back button p { color: #fff !important; font-weight: 600; font-size: .85rem; }
.st-key-auth_back button:hover { filter: brightness(1.15); }
.st-key-auth_back button { animation: au-backbg 15s infinite; }
@keyframes au-backbg { 0%, 68% { --au-bb: rgba(255,255,255,.16); } 69%, 97% { --au-bb: rgba(21,20,15,.82); } 98%, 100% { --au-bb: rgba(255,255,255,.16); } }
/* ---- ฟอร์มขวา ---- */
.st-key-auth_form { justify-content: center; max-width: 470px; width: 100%; margin: 0 auto; padding: 56px 24px !important; gap: .55rem !important; min-height: calc(100vh - 50px); }
.au-h { font-size: clamp(2rem, 3.4vw, 2.7rem) !important; font-weight: 800 !important; letter-spacing: -.025em; line-height: 1.15 !important;
  margin: 0 0 10px !important; padding: 0 !important; color: var(--ink) !important; }
.st-key-auth_sub { align-items: center !important; gap: 6px !important; margin-bottom: 14px; }
.st-key-auth_sub > div { width: auto !important; flex: 0 0 auto; }
.au-s { color: var(--muted) !important; margin: 0 !important; font-size: .95rem; }
.st-key-auth_sub button { padding: 0 !important; min-height: 0 !important; height: auto !important; border: 0 !important; background: transparent !important; }
.st-key-auth_sub button p { color: var(--accent) !important; font-weight: 700; text-decoration: underline; text-underline-offset: 3px; font-size: .95rem; }
/* ---- ช่องกรอก: บังคับสีตัวอักษรให้ชัดทั้ง 2 ธีม (รวมตอนเบราว์เซอร์เติมอัตโนมัติ) ---- */
.st-key-auth_card [data-testid="stTextInputRootElement"] { background: var(--surface2) !important; border: 1.5px solid var(--border) !important;
  border-radius: 12px !important; min-height: 50px; transition: border-color .2s, box-shadow .2s; }
.st-key-auth_card [data-testid="stTextInputRootElement"]:focus-within { border-color: var(--accent) !important;
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 26%, transparent); }
.st-key-auth_card [data-baseweb="input"], .st-key-auth_card [data-baseweb="base-input"] { background: transparent !important; }
.st-key-auth_card input { color: var(--ink) !important; -webkit-text-fill-color: var(--ink) !important; caret-color: var(--ink) !important;
  background: transparent !important; font-size: 1rem !important; }
.st-key-auth_card input::placeholder { color: var(--muted) !important; -webkit-text-fill-color: var(--muted) !important; opacity: .8; }
.st-key-auth_card input:-webkit-autofill, .st-key-auth_card input:-webkit-autofill:hover, .st-key-auth_card input:-webkit-autofill:focus {
  -webkit-text-fill-color: var(--ink) !important; caret-color: var(--ink) !important;
  -webkit-box-shadow: 0 0 0 1000px var(--surface2) inset !important; box-shadow: 0 0 0 1000px var(--surface2) inset !important;
  transition: background-color 9999s ease-out 0s; }
.st-key-auth_card [data-testid="stTextInputRootElement"] button { color: var(--muted) !important; background: transparent !important; }
.st-key-auth_card [data-testid="stWidgetLabel"] p, .st-key-auth_card label p { color: var(--ink) !important; font-weight: 700; font-size: .9rem; }
.st-key-auth_card [data-testid="stCheckbox"] label p { font-weight: 500; font-size: .85rem; color: var(--muted) !important; }
.st-key-auth_card [data-testid="stFormSubmitButton"] button { min-height: 52px; border-radius: 12px !important; font-weight: 800; border: 0 !important;
  background: var(--btn) !important; color: var(--btn-ink) !important; transition: transform .2s, box-shadow .2s; }
.st-key-auth_card [data-testid="stFormSubmitButton"] button p { color: var(--btn-ink) !important; font-size: 1rem; }
.st-key-auth_card [data-testid="stFormSubmitButton"] button:hover { transform: translateY(-2px); box-shadow: 0 12px 28px rgba(80,50,200,.3); }
.st-key-auth_card [data-testid="stAlert"] { border-radius: 12px; }
.au-ok { display: flex; gap: 10px; align-items: center; padding: 12px 14px; border-radius: 12px; margin-bottom: 8px; font-weight: 700;
  background: color-mix(in srgb, var(--good) 18%, transparent); border: 1px solid color-mix(in srgb, var(--good) 55%, transparent); color: var(--ink); }
.au-ok::before { content: "✓"; flex: 0 0 auto; width: 24px; height: 24px; border-radius: 50%; display: grid; place-items: center;
  background: var(--good); color: #0B1A12; font-size: .8rem; }
.au-note { color: var(--muted) !important; font-size: .78rem; margin-top: 10px !important; }
/* ปุ่มภาษา/ธีม (มุมขวาบนของหน้าต่าง) */
.st-key-login_tools { top: 44px !important; right: 46px !important; }
@media (max-width: 860px) {
  [data-testid="stMainBlockContainer"] { padding: 12px !important; }
  .st-key-auth_card, .st-key-auth_card [data-testid="stHorizontalBlock"]:has(.au-art) { min-height: 0; }
  .st-key-auth_card [data-testid="stColumn"]:first-child { padding: 10px 10px 0; }
  .au-art { min-height: 300px; padding: 22px 22px 24px; } .au-scene { padding: 84px 24px 56px; } .au-scene svg.bg { max-height: 150px; } .au-scene .ic { width: 44px; height: 44px; margin-bottom: 12px; } .au-scene .d { display: none; }
  .st-key-auth_back { top: 28px; right: 26px; }
  .st-key-auth_form { min-height: 0; padding: 30px 22px 36px !important; }
  .st-key-login_tools { top: 18px !important; right: 16px !important; }
}
@media (prefers-reduced-motion: reduce) { .au-art *, .st-key-auth_card, .st-key-auth_back button { animation: none !important; }
  .au-scene.s1, .au-scene.s1 * { opacity: 1 !important; } .au-scene.s1 .ln { stroke-dashoffset: 0; } }
</style>
"""

# ภาพวาดพื้นหลังของแต่ละฉาก (SVG วาดเอง — ไม่ต้องโหลดรูป, คมทุกขนาดจอ)
ART1 = """<svg class="bg" viewBox="0 140 600 400" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
<defs><linearGradient id="au-g1" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#D4F25C" stop-opacity=".18"/><stop offset="1" stop-color="#D4F25C" stop-opacity="0"/></linearGradient></defs>
<g class="grid"><line x1="0" y1="200" x2="600" y2="200"/><line x1="0" y1="300" x2="600" y2="300"/><line x1="0" y1="400" x2="600" y2="400"/><line x1="0" y1="500" x2="600" y2="500"/></g>
<path class="ar" d="M0,520 C60,500 90,470 140,480 S220,420 260,430 S330,350 380,360 S450,260 500,250 S570,190 600,170 L600,540 L0,540Z"/>
<path class="ln" pathLength="1" d="M0,520 C60,500 90,470 140,480 S220,420 260,430 S330,350 380,360 S450,260 500,250 S570,190 600,170"/>
<circle class="pt" cx="500" cy="250" r="9"/><circle class="pt" cx="500" cy="250" r="22" fill-opacity=".25"/>
</svg>"""
ART2 = """<svg class="bg" viewBox="0 0 480 300" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
<g class="row r1"><rect x="0" y="0" width="480" height="84" rx="20"/><text x="26" y="50">LSX</text><path pathLength="1" d="M120,62 C160,60 180,40 220,46 S290,22 330,30 S410,16 450,20"/><circle cx="450" cy="20" r="6"/></g>
<g class="row r2"><rect x="0" y="108" width="480" height="84" rx="20"/><text x="26" y="158">US</text><path pathLength="1" d="M120,176 C160,170 190,176 230,152 S300,150 340,132 S410,134 450,120"/><circle cx="450" cy="120" r="6"/></g>
<g class="row r3"><rect x="0" y="216" width="480" height="84" rx="20"/><text x="26" y="266">SET</text><path pathLength="1" d="M120,270 C160,272 190,250 230,256 S300,236 340,244 S410,226 450,222"/><circle cx="450" cy="222" r="6"/></g>
</svg>"""
ART3 = """<svg class="bg" viewBox="40 50 520 290" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
<g class="tk"><line x1="80" y1="300" x2="110" y2="300"/><line x1="300" y1="80" x2="300" y2="110"/><line x1="520" y1="300" x2="490" y2="300"/>
<line x1="144" y1="144" x2="165" y2="165"/><line x1="456" y1="144" x2="435" y2="165"/></g>
<path class="gt" pathLength="100" d="M130,300 A170,170 0 0 1 470,300"/>
<path class="gf" pathLength="100" d="M130,300 A170,170 0 0 1 470,300"/>
<g class="nd"><line x1="300" y1="300" x2="300" y2="160" stroke="#15140F" stroke-width="6" stroke-linecap="round"/></g>
<circle cx="300" cy="300" r="16" fill="#15140F"/>
</svg>"""
SCENE_ICON = ("insights", "travel_explore", "speed")


def _back():
    st.session_state.auth_view = None      # กลับไปหน้าแรก (landing)


def _set(view):
    st.session_state.auth_view = view


def _do_login():
    user = auth.login(st.session_state.get("lg_user", ""), st.session_state.get("lg_pw", ""))
    if user:
        st.session_state.user = user          # จำผู้ใช้ไว้ในเซสชัน
        st.session_state.auth_view = None     # ออกจากระบบภายหลัง → กลับหน้าแรก
        for k in ("lg_user", "lg_pw"):
            st.session_state.pop(k, None)
    else:
        st.session_state.auth_error = t("login_fail")


def _do_register():
    u = st.session_state.get("rg_user", "").strip()
    pw, pw2 = st.session_state.get("rg_pw", ""), st.session_state.get("rg_pw2", "")
    if not u or not pw:
        st.session_state.auth_error = t("fill_all")
    elif len(pw) < 6:
        st.session_state.auth_error = t("pw_short")
    elif pw != pw2:
        st.session_state.auth_error = t("pw_mismatch")
    elif not st.session_state.get("rg_agree"):
        st.session_state.auth_error = X("agree_need")
    elif auth.register(u, pw):
        # สำเร็จ: สลับไปหน้าเข้าสู่ระบบ + กรอกข้อมูลที่เพิ่งสร้างให้
        st.session_state.lg_user, st.session_state.lg_pw = u, pw
        st.session_state.auth_notice = X("ok_created")
        st.session_state.auth_view = "login"
        for k in ("rg_user", "rg_pw", "rg_pw2", "rg_agree"):
            st.session_state.pop(k, None)
    else:
        st.session_state.auth_error = t("user_exists")


def render():
    md(CSS)
    view = st.session_state.get("auth_view") or "login"

    with st.container(key="auth_card"):
        side, form = st.columns([1, 1], gap="small")
        with side:
            scenes = "".join(
                f'<div class="au-scene s{i + 1}">{art}<div class="ic" aria-hidden="true"><span class="material-symbols-rounded">{ic}</span></div>'
                f'<div class="k">{esc(k)}</div><div class="t" role="heading" aria-level="2">{esc(tt)}</div><p class="d">{esc(d)}</p></div>'
                for i, ((k, tt, d), art, ic) in enumerate(zip(X("scenes"), (ART1, ART2, ART3), SCENE_ICON)))
            md(f'<div class="au-art {"lo" if st.session_state.get("lang", "lo") == "lo" else "en"}">{scenes}'
               f'<div class="au-logo">{brand.img("icon", "white", "au-logoimg")}'
               f'<span class="au-name">{brand.SHORT}<small>{brand.SUB}</small></span></div>'
               f'<div class="au-cap"><div class="au-dots"><i></i><i></i><i></i></div></div></div>')
            st.button(f'{X("back")}  →', key="auth_back", on_click=_back)

        with form.container(key="auth_form"):
            md(f'<div class="au-h">{esc(X("h_login") if view == "login" else X("h_reg"))}</div>')
            with st.container(key="auth_sub", horizontal=True, vertical_alignment="center"):
                md(f'<p class="au-s">{esc(X("nohave") if view == "login" else X("have"))}</p>')
                st.button(X("go_reg") if view == "login" else X("go_login"), key="auth_switch",
                          on_click=_set, args=("register" if view == "login" else "login",), type="tertiary")

            notice = st.session_state.pop("auth_notice", None)
            if notice:
                md(f'<div class="au-ok">{esc(notice)}</div>')
            err = st.session_state.pop("auth_error", None)
            if err:
                st.error(err)

            if view == "login":
                with st.form("login_form", border=False):
                    st.text_input(t("username"), key="lg_user", autocomplete="username")
                    st.text_input(t("password"), type="password", key="lg_pw", autocomplete="current-password")
                    st.form_submit_button(t("login"), on_click=_do_login, width="stretch")
            else:
                with st.form("register_form", border=False):
                    st.text_input(t("username"), key="rg_user", autocomplete="username")
                    st.text_input(t("password"), type="password", key="rg_pw", autocomplete="new-password", help=X("pw_hint"))
                    st.text_input(t("password2"), type="password", key="rg_pw2", autocomplete="new-password")
                    st.checkbox(X("agree"), key="rg_agree")
                    st.form_submit_button(t("register"), on_click=_do_register, width="stretch")
            md(f'<p class="au-note">⚠️ {esc(t("disclaimer"))}</p>')
