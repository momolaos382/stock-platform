# =====================================================
# ai.py — ผู้ช่วย AI "Meridian AI" แบบปุ่มลอยมุมขวาล่าง (อยู่ทุกหน้า ไม่ต้องเลือกจากเมนู)
#   กดมาสคอต → หน้าต่างแชตเด้งขึ้น → ถามเป็นภาษาลาว/อังกฤษ
#   ระบบค้นเอกสารของแพลตฟอร์ม (Factsheet LSX, งบการเงิน, 10-K, บทเรียน) แล้วให้ LLM สรุปพร้อมอ้างอิง [1] [2]
#   ยังไม่ได้ตั้งคีย์ LLM → แสดงเฉพาะข้อความที่ค้นเจอ (ยังใช้งานได้ ไม่พัง)
#   เปิด-ปิดปุ่มลอยได้ในตั้งค่า > การแสดงผล (prefs["ai_fab"], ค่าเริ่มต้น = เปิด)
# ตรรกะการค้น/ตอบอยู่ใน core/rag.py · รูปมาสคอตอยู่ใน core/mascot.py
# =====================================================
import random
import re
import threading
import time

import streamlit as st

from core import auth, live, mascot, rag, tx
from core.ui import esc, md

TEXT = {
    "fab": {"lo": "ເປີດ Meridian AI", "en": "Open Meridian AI"},
    "hello": {"lo": "ຍິນດີຕ້ອນຮັບ. ຂ້ອຍແມ່ນ **Meridian AI** ຜູ້ຊ່ວຍວິເຄາະຮຸ້ນຂອງແພລດຟອມ.\n\nສອບຖາມໄດ້ກ່ຽວກັບ **ລາຄາຫຼ້າສຸດ** ຂອງຮຸ້ນສະຫະລັດ ໄທ ແລະ ລາວ, **ມູນຄ່າທີ່ເໝາະສົມ**, ງົບການເງິນ ແລະ ສັບການລົງທຶນ. ທຸກຄຳຕອບມີແຫຼ່ງອ້າງອີງ.",
              "en": "Welcome. I am **Meridian AI**, the platform's equity research assistant.\n\nAsk about **latest prices** of US, Thai and Lao stocks, **fair value**, financial statements and investing terms. Every answer cites its sources."},
    "sub": {"lo": "ຜູ້ຊ່ວຍວິເຄາະຮຸ້ນ", "en": "Your equity research assistant"},
    "eyebrow": {"lo": "ປ່ຽນຂໍ້ມູນໃຫ້ເປັນມຸມມອງ", "en": "Turn data into insight"},
    "hero1": {"lo": "ມື້ນີ້ຢາກວິເຄາະ", "en": "How can I help you"},
    "hero2": {"lo": "ຮຸ້ນໃດ?", "en": "today?"},
    "tease": {"lo": "ສອບຖາມ Meridian AI", "en": "Ask Meridian AI"},
    "ph": {"lo": "ພິມຄຳຖາມ...", "en": "Ask a question..."},
    "ex1": {"lo": "ລາຄາ NVIDIA ຕອນນີ້", "en": "NVIDIA price now"},
    "ex2": {"lo": "BCEL ແພງ ຫຼື ຖືກ?", "en": "Is BCEL cheap or expensive?"},
    "ex3": {"lo": "P/E ແມ່ນຫຍັງ?", "en": "What is P/E?"},
    "ex4": {"lo": "ລາຍໄດ້ຂອງ Apple", "en": "Apple revenue sources"},
    "online": {"lo": "ພ້ອມຕອບ · {p}", "en": "Online · {p}"},
    "offline": {"lo": "ໂໝດຄົ້ນເອກະສານ", "en": "Document search mode"},
    "thinking": {"lo": "ກຳລັງວິເຄາະຂໍ້ມູນ...", "en": "Analysing..."},
    "nohit": {"lo": "ຂ້ອຍບໍ່ພົບເອກະສານທີ່ກ່ຽວຂ້ອງ ລອງຖາມດ້ວຍຄຳອື່ນ ຫຼື ໃສ່ຊື່ຫຍໍ້ຮຸ້ນ ເຊັ່ນ BCEL",
              "en": "I couldn't find related documents. Try other words or a ticker such as BCEL"},
    "retonly": {"lo": "ນີ້ແມ່ນຂໍ້ຄວາມທີ່ກ່ຽວຂ້ອງທີ່ສຸດທີ່ຂ້ອຍພົບ:", "en": "Here are the most relevant passages I found:"},
    "llm_err": {"lo": "ເຊື່ອມ AI ບໍ່ສຳເລັດ ສະແດງຂໍ້ຄວາມທີ່ຄົ້ນພົບແທນ", "en": "Couldn't reach the AI, showing the retrieved passages instead"},
    "src": {"lo": "ແຫຼ່ງອ້າງອີງ", "en": "Sources"},
    "clear": {"lo": "ເລີ່ມໃໝ່", "en": "New chat"},
    "close": {"lo": "ປິດ", "en": "Close"},
    "full": {"lo": "ເຕັມຈໍ", "en": "Full screen"},
    "float": {"lo": "ໜ້າຕ່າງລອຍ", "en": "Floating window"},
    "depth": {"lo": "ຄຳຕອບ", "en": "Answer"},
    "d_short": {"lo": "ສັ້ນ", "en": "Brief"},
    "d_normal": {"lo": "ປົກກະຕິ", "en": "Standard"},
    "d_deep": {"lo": "ລະອຽດ", "en": "In-depth"},
    "dd_short": {"lo": "ຕອບໄວ ສະເພາະຕົວເລກສຳຄັນ", "en": "Fast, key figures only"},
    "dd_normal": {"lo": "ສົມດຸນ ເໝາະກັບການໃຊ້ທົ່ວໄປ", "en": "Balanced for everyday use"},
    "dd_deep": {"lo": "ວິເຄາະເປັນຫົວຂໍ້ ໃຊ້ໂມເດວໃຫຍ່ກວ່າ ຊ້າກວ່າ", "en": "Structured analysis, larger model, slower"},
    "stopped": {"lo": "ຢຸດການຕອບແລ້ວ", "en": "Stopped"},
    "stop": {"lo": "ຢຸດ", "en": "Stop"},
    "copy": {"lo": "ສຳເນົາ", "en": "Copy"},
    "copied": {"lo": "ສຳເນົາແລ້ວ", "en": "Copied"},
    "edit": {"lo": "ແກ້ໄຂ", "en": "Edit"},
    "resend": {"lo": "ສົ່ງໃໝ່", "en": "Send again"},
    "cancel": {"lo": "ຍົກເລີກ", "en": "Cancel"},
    "d_help": {"lo": "ສັ້ນ = ຕອບໄວ ສະເພາະຕົວເລກສຳຄັນ · ລະອຽດ = ວິເຄາະເປັນຫົວຂໍ້ ໃຊ້ໂມເດວໃຫຍ່ກວ່າ (ຊ້າກວ່າ ~20 ວິນາທີ)",
               "en": "Brief = fast, key figures only · In-depth = structured analysis with a larger model (slower, ~20 s)"},
    "note": {"lo": "ຕອບຈາກເອກະສານໃນລະບົບ ອາດຜິດພາດໄດ້ · ບໍ່ແມ່ນຄຳແນະນຳຊື້ຂາຍ",
             "en": "Answers come from platform documents and may be wrong · Not trading advice"},
}
T = tx.make(TEXT)
EXAMPLES = (("ex1", ":material/show_chart:"), ("ex2", ":material/balance:"),
            ("ex3", ":material/menu_book:"), ("ex4", ":material/donut_small:"))


# คำถามแนะนำ: สุ่มจากคลังนี้ทุกครั้งที่เปิดหน้าต่าง / เริ่มแชตใหม่ (ลาว, อังกฤษ, ไอคอน)
POOL = (
    ("ລາຄາ NVIDIA ຕອນນີ້", "NVIDIA price now", "show_chart"),
    ("BCEL ແພງ ຫຼື ຖືກ?", "Is BCEL cheap or expensive?", "balance"),
    ("P/E ແມ່ນຫຍັງ?", "What is P/E?", "menu_book"),
    ("ລາຍໄດ້ຂອງ Apple", "Apple revenue sources", "donut_small"),
    ("ມູນຄ່າທີ່ເໝາະສົມແບບ Graham ແມ່ນຫຍັງ?", "Explain Graham fair value simply", "calculate"),
    ("ສ່ວນເຜື່ອຄວາມປອດໄພ ແມ່ນຫຍັງ?", "What is margin of safety?", "shield"),
    ("ປຽບທຽບມູນຄ່າ KBANK.BK ກັບ BCEL.LSX", "Compare KBANK.BK and BCEL.LSX valuation", "compare_arrows"),
    ("ຄວາມສ່ຽງຂອງຮຸ້ນ Tesla", "Tesla stock risks", "warning"),
    ("ເງິນປັນຜົນ (Dividend Yield) ແມ່ນຫຍັງ?", "What is dividend yield?", "payments"),
    ("DCA ຊ່ວຍຫຼຸດຄວາມສ່ຽງໄດ້ແນວໃດ?", "How does DCA reduce risk?", "savings"),
    ("ຮຸ້ນລາວໂຕໃດ P/E ຕ່ຳສຸດ?", "Which Lao stock has the lowest P/E?", "trending_down"),
    ("ຄະແນນຄຸນນະພາບຂອງ Microsoft", "Microsoft business quality score", "workspace_premium"),
    ("Beta ແລະ VaR ແມ່ນຫຍັງ?", "What are Beta and VaR?", "query_stats"),
    ("ROE ບອກຫຍັງພວກເຮົາ?", "What does ROE tell me?", "percent"),
    ("PTT.BK ຕອນນີ້ແພງບໍ?", "Is PTT.BK expensive now?", "local_gas_station"),
    ("ການກະຈາຍການລົງທຶນ ແມ່ນຫຍັງ?", "What is diversification?", "pie_chart"),
    ("ດັດຊະນີ Fear & Greed ແມ່ນຫຍັງ?", "Explain the Fear & Greed index", "speed"),
    ("ລາຄາ ແລະ P/E ຂອງ Coca-Cola (KO)", "Coca-Cola (KO) price and P/E", "local_cafe"),
)


def _new_chips():
    prev = set(st.session_state.get("ai_chip_ids", []))
    ids = list(range(len(POOL)))
    random.shuffle(ids)
    st.session_state.ai_chip_ids = ([i for i in ids if i not in prev] + ids)[:4]


def _ask(q: str):
    hist = [(m["q"], m["a"]) for m in st.session_state.ai_chat[-3:] if m.get("a")]
    depth = st.session_state.get("ai_depth", "normal")
    try:
        hits = live.context(q)                 # ข้อมูลสดของหุ้นที่ถูกถามถึง (ถ้ามี) มาก่อนเอกสาร
    except Exception:
        hits = []
    hits += rag.retrieve(q, k=5 - len(hits) if hits else 5)
    st.session_state.ai_busy = q               # ถ้าผู้ใช้กดหยุด ข้อความนี้จะถูกบันทึกเป็น "หยุดแล้ว"
    box: dict = {}

    def run():
        try:
            box["a"] = rag.answer(q, hits, hist, depth)
        except Exception:
            box["err"] = True

    th = threading.Thread(target=run, daemon=True)
    th.start()
    ph = st.empty()
    while th.is_alive():                       # เรียก st ทุกรอบ เพื่อให้ปุ่มหยุดตัดการทำงานได้ทันที
        time.sleep(0.12)
        ph.empty()
    st.session_state.ai_busy = None
    st.session_state.ai_chat.append({"q": q, "a": box.get("a"), "hits": hits, "err": bool(box.get("err"))})


def _stop():
    q = st.session_state.pop("ai_busy", None)
    if q:
        st.session_state.ai_chat.append({"q": q, "a": None, "hits": [], "err": False, "stopped": True})


def _edit_start(i):
    st.session_state.ai_edit = i
    st.session_state.ai_edit_txt = st.session_state.ai_chat[i]["q"]


def _edit_cancel():
    st.session_state.ai_edit = None


def _edit_send():
    i = st.session_state.ai_edit
    txt = (st.session_state.get("ai_edit_txt") or "").strip()
    st.session_state.ai_edit = None
    if txt and i is not None:
        st.session_state.ai_chat = st.session_state.ai_chat[:i]    # ตัดบทสนทนาตั้งแต่ข้อความนี้เป็นต้นไป แล้วถามใหม่
        st.session_state.ai_q = txt


def _pending(q: str):
    st.session_state.ai_q = q


def _clear():
    st.session_state.ai_chat = []
    _new_chips()


def _open():
    st.session_state.ai_open = True
    _new_chips()


def _close():
    st.session_state.ai_open = False


def _save(**kw):
    """จำค่าที่ผู้ใช้เลือก (โหมดหน้าต่าง / ความละเอียดคำตอบ) ไว้กับบัญชี"""
    user, prof = st.session_state.get("user"), st.session_state.get("profile")
    if user and prof:
        prof["prefs"].update(kw)
        auth.save_prefs(user["id"], prof["prefs"])


def _set_mode(m):
    st.session_state.ai_mode = m
    if m == "float":                                # ย่อกลับ: ภาพย่อเล่นไปแล้วฝั่งเบราว์เซอร์ ไม่ต้องขยายซ้ำ
        st.session_state._ai_swap = True
    _save(ai_mode=m)


def _pick(v):
    st.session_state.ai_depth = v
    _save(ai_depth=v)


def _bot(text_md: str = "", html: str = ""):
    """ฟองข้อความของผู้ช่วย: ไอคอนเล็ก + ข้อความ"""
    st.session_state._ai_n += 1
    n = st.session_state._ai_n
    with st.container(horizontal=True, gap="small", key=f"ai_bot_{n}"):
        md(f'<div class="ai-av">{mascot.svg(28, "b")}</div>')
        with st.container(key=f"ai_bub_{n}"):
            if text_md:
                st.markdown(text_md, unsafe_allow_html=True)
            if html:
                md(html)


def _sources(hits, open_=False):
    rows = "".join(f'<div class="ai-src"><b>[{i}]</b> {esc(h["src"])}'
                   f'<div class="ai-src-t">{esc(h["text"][:420])}</div></div>' for i, h in enumerate(hits, 1))
    return f'<details class="ai-det"{" open" if open_ else ""}><summary>{T("src")} ({len(hits)})</summary>{rows}</details>'


COPY_JS = """<script>
if (!window.__aiCopy) { window.__aiCopy = true;
  document.addEventListener('click', function (e) {
    var b = e.target.closest('.ai-cp'); if (!b) return;
    var t = b.getAttribute('data-t') || '';
    var done = function () { b.classList.add('ok'); setTimeout(function () { b.classList.remove('ok'); }, 1400); };
    if (navigator.clipboard && window.isSecureContext) { navigator.clipboard.writeText(t).then(done); }
    else { var a = document.createElement('textarea'); a.value = t; document.body.appendChild(a); a.select();
           try { document.execCommand('copy'); done(); } catch (x) {} a.remove(); }
  }); }
</script>"""
def _mask(path: str, w: float = 1.8) -> str:
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='{w}' "
           f"stroke-linecap='round' stroke-linejoin='round'>{path}</svg>")
    return "url(\"data:image/svg+xml;utf8," + svg.replace("#", "%23") + "\")"


MASK_COPY = _mask("<rect x='9' y='9' width='11' height='11' rx='3'/><path d='M5 15V6a2 2 0 0 1 2-2h8'/>")
MASK_OK = _mask("<path d='M5 12.5l4.5 4.5L19 7.5'/>", 2.4)


LEAVE_JS = """<script>
if (!window.__aiLeave) { window.__aiLeave = true;
  document.addEventListener('click', function (e) {
    var b = e.target.closest('.st-key-ai_close button, .st-key-ai_mode_btn button');
    if (!b || b.__go) return;
    var w = b.closest('[class*="st-key-ai_win_"]'); if (!w) return;
    var closing = !!b.closest('.st-key-ai_close');
    var full = w.className.indexOf('st-key-ai_win_full') > -1;
    if (!closing && !full) return;                      // float -> full ไม่ต้องเล่นภาพก่อน (ขยายอยู่แล้ว)
    e.preventDefault(); e.stopPropagation(); e.stopImmediatePropagation();
    w.classList.add(closing ? 'ai-leave-close' : 'ai-leave-shrink');
    setTimeout(function () { b.__go = true; b.click(); }, 470);
  }, true);
}
</script>"""


def _user_msg(m: dict, i: int):
    """ฟองคำถามของผู้ใช้ + ปุ่มคัดลอก/แก้ไข ที่โผล่ตอนเอาเมาส์ชี้"""
    with st.container(key=f"ai_msg_{i}"):
        if st.session_state.get("ai_edit") == i:
            with st.container(key="ai_edit_wrap"):
                st.text_area(T("edit"), key="ai_edit_txt", label_visibility="collapsed", height=110)
                with st.container(horizontal=True, gap="small", horizontal_alignment="right"):
                    st.button(T("cancel"), key="ai_edit_x", on_click=_edit_cancel)
                    st.button(T("resend"), key="ai_edit_ok", type="primary", on_click=_edit_send)
            return
        md(f'<div class="ai-me"><span>{esc(m["q"])}</span></div>')
        with st.container(key=f"ai_tb_{i}", horizontal=True, gap="small", horizontal_alignment="right", wrap=False):
            st.html(f'<button class="ai-cp" data-t="{esc(m["q"])}" title="{T("copy")}">'
                    f'<i class="a"></i><i class="b"></i></button>' + (COPY_JS if i == 0 else ""), width="content",
                    unsafe_allow_javascript=True)
            st.button(":material/edit:", key=f"ai_edit_{i}", on_click=_edit_start, args=(i,), help=T("edit"))


def _show(m: dict, i: int = 0):
    _user_msg(m, i)
    if m.get("stopped"):
        _bot(f'<span class="ai-stopped">{T("stopped")}</span>')
        return
    if not m["hits"] and not m["a"]:
        _bot(T("nohit"))
        return
    if m["a"]:
        ans = esc(m["a"]).replace("&quot;", '"').replace("&#x27;", "'")
        ans = re.sub(r"\[(\d+)\]", r"<sup>[\1]</sup>", ans)       # ตัวเลขอ้างอิงเป็นตัวยก
        _bot(ans, _sources(m["hits"]) if m["hits"] else "")
    else:
        _bot(T("llm_err") if m["err"] else T("retonly"), _sources(m["hits"], open_=True))


def _panel():
    pv = rag.provider()
    status = {"claude": "Claude", "gemini": "Gemini"}.get(pv, T("offline"))
    with st.container(key="ai_head", horizontal=True, vertical_alignment="center", wrap=False):
        md(f'<div class="ai-head"><div class="ai-head-av">{mascot.svg(40, "h")}</div><div class="ai-head-t">'
           f'<div class="ai-name">{mascot.NAME}</div></div></div>')
        with st.container(key="ai_head_r", horizontal=True, vertical_alignment="center", gap="small", wrap=False):
            md(f'<div class="ai-pill"><i class="{"on" if pv else "off"}"></i>{status}</div>')
            if st.session_state.ai_chat:
                st.button(":material/refresh:", key="ai_clear", on_click=_clear, help=T("clear"))
            full = st.session_state.ai_mode == "full"
            st.button(":material/close_fullscreen:" if full else ":material/open_in_full:", key="ai_mode_btn",
                      on_click=_set_mode, args=("float" if full else "full",), help=T("float" if full else "full"))
            st.button(":material/close:", key="ai_close", on_click=_close, help=T("close"))

    st.html(LEAVE_JS, unsafe_allow_javascript=True)
    st.session_state._ai_n = 0
    pending = "ai_q" in st.session_state
    with st.container(key="ai_stop_wrap"):                  # ปุ่มหยุด ซ้อนทับปุ่มส่งขณะ AI กำลังคิด (ว่างเปล่าถ้าไม่ได้คิด)
        if pending:
            st.button(":material/stop:", key="ai_stop", on_click=_stop, help=T("stop"))
    with st.container(height=420, key="ai_body", autoscroll=True):
        if not st.session_state.ai_chat and not pending:
            md(f'<div class="ai-hero"><div class="ai-eyebrow {st.session_state.get("lang", "lo")}">{T("eyebrow")}</div>'
               f'<div class="ai-h1">{T("hero1")} <em>{T("hero2")}</em></div></div>')
            if not st.session_state.get("ai_chip_ids"):
                _new_chips()
            en = st.session_state.get("lang", "lo") == "en"
            with st.container(key="ai_chips"):
                for n, idx in enumerate(st.session_state.ai_chip_ids):
                    lo, e, icon = POOL[idx]
                    txt = e if en else lo
                    st.button(txt, key=f"ai_chip_{n}", icon=f":material/{icon}:", on_click=_pending, args=(txt,), width="stretch")
        for i, m in enumerate(st.session_state.ai_chat):
            _show(m, i)
        q = st.session_state.pop("ai_q", None)
        if q:
            md(f'<div class="ai-me"><span>{esc(q)}</span></div>'
               f'<div class="ai-typing"><div class="ai-av">{mascot.svg(28, "t")}</div>'
               f'<div class="ai-dots"><i></i><i></i><i></i><span>{T("thinking")}</span></div></div>')
            _ask(q)
            st.rerun()

    q = st.chat_input(T("ph"), key="ai_input")
    if q and q.strip():
        st.session_state.ai_q = q.strip()
        st.rerun()
    # ตัวเลือกความละเอียดคำตอบ: ปุ่มเล็กซ่อนอยู่ในช่องพิมพ์ (ซ้ายมือ) กดแล้วเปิดเมนู — เหมือนตัวเลือกโมเดลของแชต AI ทั่วไป
    with st.container(key="ai_depth_wrap"):
        with st.popover(T("d_" + st.session_state.ai_depth), key="ai_depth_pop"):
            with st.container(key="ai_pick_wrap"):
                for k in ("short", "normal", "deep"):
                    on = st.session_state.ai_depth == k
                    st.button(f"**{T('d_' + k)}**  \n{T('dd_' + k)}", key=f"ai_pick_{k}_{'on' if on else 'off'}",
                              on_click=_pick, args=(k,), width="stretch")
    md(f'<div class="ai-note">{T("note")}</div>')


# สีของหน้าต่างแก้ว (สว่าง / มืด) — ใส่เป็นตัวแปร CSS แล้วใช้ร่วมกันด้านล่าง
GLASS = {
    "light": dict(win="rgba(250,249,243,.74)", line="rgba(255,255,255,.9)", stage="rgba(255,255,255,.42)",
                  card="rgba(255,255,255,.80)", cardline="rgba(255,255,255,.95)", ink="#121310", muted="#74756C",
                  aur=".9", shadow="rgba(18,19,16,.20)", chip="rgba(255,255,255,.62)", field="rgba(255,255,255,.88)",
                  act="#5C7A08", act2="#9DB92B", bub="linear-gradient(135deg,#2B2C27,#121310)", bubink="#FFFFFF", tint="18,19,16",
                  a1="rgba(212,242,92,.50)", a2="rgba(176,224,200,.62)", a3="rgba(255,232,190,.65)", a4="rgba(205,218,232,.50)"),
    "dark": dict(win="rgba(30,30,36,.70)", line="rgba(255,255,255,.12)", stage="rgba(255,255,255,.04)",
                 card="rgba(44,44,52,.78)", cardline="rgba(255,255,255,.10)", ink="#F3F3EE", muted="#A2A3AB",
                 aur=".55", shadow="rgba(0,0,0,.55)", chip="rgba(255,255,255,.06)", field="rgba(255,255,255,.08)",
                 act="#D4F25C", act2="#B7D645", bub="linear-gradient(135deg,#E3F88A,#D4F25C)", bubink="#121310", tint="212,242,92",
                 a1="rgba(212,242,92,.30)", a2="rgba(90,160,130,.38)", a3="rgba(200,160,100,.26)", a4="rgba(110,130,170,.32)"),
}

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500&family=Noto+Serif+Lao:wght@400;500&display=swap');
:root { --g-win:%(win)s; --g-line:%(line)s; --g-stage:%(stage)s; --g-card:%(card)s; --g-cardline:%(cardline)s;
  --g-ink:%(ink)s; --g-muted:%(muted)s; --g-aur:%(aur)s; --g-shadow:%(shadow)s; --g-chip:%(chip)s; --g-field:%(field)s;
  --g-violet: %(act)s; --g-act: %(act)s; --g-act2: %(act2)s; --g-bub: %(bub)s; --g-bubink: %(bubink)s; --g-tint: %(tint)s;
  --g-a1: %(a1)s; --g-a2: %(a2)s; --g-a3: %(a3)s; --g-a4: %(a4)s; --g-ease: cubic-bezier(.22,1,.36,1); }

/* ---------- ปุ่มลอย ---------- */
.st-key-ai_fab { position: fixed; right: 24px; bottom: 22px; z-index: 999990; width: auto !important; }
.st-key-ai_fab button {
  width: 60px; height: 60px; min-height: 0; padding: 0; border-radius: 50%%;
  border: 0 !important; background: url("%(uri)s") center/100%% no-repeat !important;
  box-shadow: 0 14px 34px rgba(20,16,60,.32), 0 0 0 1px rgba(255,255,255,.12);
  transition: transform .45s var(--g-ease), box-shadow .45s var(--g-ease);
  animation: aihalo 4.5s ease-in-out infinite;
}
.st-key-ai_fab button:hover { transform: translateY(-2px) scale(1.06); }
.st-key-ai_fab button:active { transform: scale(.96); }
.st-key-ai_fab button > * { display: none !important; }
@keyframes aihalo { 0%%,100%% { box-shadow: 0 14px 34px rgba(20,16,60,.32), 0 0 0 1px rgba(255,255,255,.12), 0 0 0 0 rgba(155,140,255,.0) }
  50%% { box-shadow: 0 14px 34px rgba(20,16,60,.32), 0 0 0 1px rgba(255,255,255,.12), 0 0 0 9px rgba(155,140,255,.16) } }
.st-key-ai_fab::before { content: "%(tease)s"; position: absolute; right: 74px; bottom: 13px; white-space: nowrap;
  background: var(--g-win); color: var(--g-ink); font-weight: 600; font-size: .92rem; padding: 10px 17px;
  border-radius: 999px; border: 1px solid var(--g-line); box-shadow: 0 10px 30px var(--g-shadow);
  backdrop-filter: blur(18px) saturate(180%%); -webkit-backdrop-filter: blur(18px) saturate(180%%);
  pointer-events: none; opacity: 0; animation: aitease 8s var(--g-ease) 1.5s 1 forwards; }
@keyframes aitease { 0%% { opacity: 0; transform: translateX(10px) } 10%%, 86%% { opacity: 1; transform: none } 100%% { opacity: 0; transform: translateX(6px) } }

/* ---------- หน้าต่างแก้ว (Liquid Glass) ---------- */
[class*="st-key-ai_win_"] {
  position: fixed !important; z-index: 999991; display: flex; flex-direction: column; gap: 0 !important;
  padding: 0 !important; border-radius: 34px !important; overflow: hidden !important; isolation: isolate;
  background: var(--g-win) !important; border: 1px solid var(--g-line) !important;
  backdrop-filter: blur(30px) saturate(190%%); -webkit-backdrop-filter: blur(30px) saturate(190%%);
  box-shadow: 0 40px 90px -20px var(--g-shadow), 0 2px 0 rgba(255,255,255,.5) inset !important;
}
/* หน้าต่างลอย: มุมขวาล่างตรงกับปุ่มวงกลมพอดี → ดูเหมือนปุ่มขยายตัวเป็นหน้าต่าง */
.st-key-ai_win_float { right: 24px; bottom: 22px; width: 500px !important; max-width: calc(100vw - 32px);
  --ai-h: min(760px, calc(100vh - 44px)); height: var(--ai-h);
  animation: aigrow .75s cubic-bezier(.65,0,.25,1) both; }
@keyframes aigrow {
  0%%   { clip-path: circle(30px at calc(100%% - 30px) calc(100%% - 30px)); }
  100%% { clip-path: circle(150%% at calc(100%% - 30px) calc(100%% - 30px)); } }
/* เต็มจอ: ขยายจากมุมขวาล่างเหมือนกัน แต่เต็มพื้นที่ */
.st-key-ai_win_full { inset: 16px; width: auto !important; --ai-h: calc(100vh - 32px); height: var(--ai-h);
  border-radius: 30px !important; animation: aigrowfull .8s cubic-bezier(.65,0,.25,1) both; }
/* ปิด/ย่อ: เล่นย้อนกลับ (คลาสถูกใส่โดยสคริปต์ก่อนสั่งปิดจริง) */
[class*="st-key-ai_win_"].ai-leave-close { animation: aiclose .47s cubic-bezier(.65,0,.25,1) both !important; }
.st-key-ai_win_full.ai-leave-close { animation-name: aiclosefull !important; }
.st-key-ai_win_full.ai-leave-shrink { animation: aishrink .47s cubic-bezier(.65,0,.25,1) both !important; }
@keyframes aiclose { 0%% { clip-path: circle(150%% at calc(100%% - 30px) calc(100%% - 30px)); }
  100%% { clip-path: circle(30px at calc(100%% - 30px) calc(100%% - 30px)); } }
@keyframes aiclosefull { 0%% { clip-path: circle(160%% at calc(100%% - 38px) calc(100%% - 36px)); }
  100%% { clip-path: circle(30px at calc(100%% - 38px) calc(100%% - 36px)); } }
@keyframes aishrink { 0%% { clip-path: inset(0 0 0 0 round 30px); }
  100%% { clip-path: inset(calc(100%% - min(760px, 100vh - 44px) - 6px) 8px 6px calc(100%% - 508px) round 34px); } }
@keyframes aisettle { from { opacity: .0; transform: scale(.985); } to { opacity: 1; transform: none; } }
@keyframes aigrowfull {
  0%%   { clip-path: circle(30px at calc(100%% - 38px) calc(100%% - 36px)); }
  100%% { clip-path: circle(160%% at calc(100%% - 38px) calc(100%% - 36px)); } }
.st-key-ai_win_full .st-key-ai_body,
.st-key-ai_win_full [data-testid="stChatInput"] { max-width: 860px; margin-left: auto !important; margin-right: auto !important;
  width: calc(100%% - 24px) !important; }
.st-key-ai_win_full .ai-h1 { font-size: 3rem; }
.st-key-ai_win_full .st-key-ai_chips { grid-template-columns: repeat(4, 1fr); }
@media (max-width: 900px) { .st-key-ai_win_full .st-key-ai_chips { grid-template-columns: repeat(2, 1fr); } }
[class*="st-key-ai_win_"] > * { animation: aifade .5s var(--g-ease) .12s both; }
@keyframes aifade { from { opacity: 0 } to { opacity: 1 } }
/* แสงออโรราพาสเทลเคลื่อนไหวช้าๆ ด้านหลัง */
[class*="st-key-ai_win_"]::before {
  content: ""; position: absolute; inset: -30%%; z-index: -1; opacity: var(--g-aur); pointer-events: none;
  background:
    radial-gradient(22%% 18%% at 30%% 64%%, var(--g-a2) 0%%, transparent 72%%),
    radial-gradient(24%% 20%% at 72%% 70%%, var(--g-a1) 0%%, transparent 72%%),
    radial-gradient(20%% 17%% at 74%% 40%%, var(--g-a3) 0%%, transparent 72%%),
    radial-gradient(22%% 18%% at 48%% 80%%, var(--g-a4) 0%%, transparent 72%%),
    radial-gradient(18%% 15%% at 34%% 42%%, var(--g-a1) 0%%, transparent 72%%);
  filter: blur(22px); animation: aiaurora 22s ease-in-out infinite alternate;
}
@keyframes aiaurora { 0%% { transform: translate(0,0) rotate(0) } 50%% { transform: translate(4%%,-3%%) rotate(8deg) } 100%% { transform: translate(-4%%,3%%) rotate(-6deg) } }
[class*="st-key-ai_win_"] [data-testid="stVerticalBlock"] { gap: 0; }

/* หัวหน้าต่าง */
.st-key-ai_head { padding: 18px 16px 14px 20px; background: transparent; border-bottom: 1px solid var(--g-line); gap: 10px !important; align-items: center; }
.st-key-ai_head, .st-key-ai_head_r, .st-key-ai_head [data-testid="stHorizontalBlock"] { overflow: visible !important; scrollbar-width: none; }
.st-key-ai_head::-webkit-scrollbar, .st-key-ai_head_r::-webkit-scrollbar { display: none; }
.st-key-ai_head > div:first-child { flex: 1 1 0; min-width: 0 !important; width: auto !important; overflow: visible; }
.st-key-ai_head_r > * { flex: 0 0 auto !important; }
.st-key-ai_head_r { z-index: 2; background: transparent; }
@media (max-width: 640px) { .ai-pill { display: none; } .ai-sub { display: none; } }
.ai-head-t { min-width: 0; }
.ai-name, .ai-sub { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ai-head { display: flex; align-items: center; gap: 11px; min-width: 0; }
.ai-head-av { width: 40px; height: 40px; flex: 0 0 40px; display: grid; place-items: center; border-radius: 50%%; box-shadow: 0 8px 20px rgba(20,16,60,.22); }
.ai-head-av svg { display: block; }
.ai-name { color: var(--g-ink) !important; font-weight: 750; font-size: 1.22rem; letter-spacing: -.01em; line-height: 1.15; }
.ai-sub { color: var(--g-muted) !important; font-size: .88rem; margin-top: 2px; }
.st-key-ai_head_r { width: auto !important; flex: 0 0 auto; margin-left: auto; gap: 6px !important; align-items: center; flex-wrap: nowrap !important; }
.ai-pill { display: inline-flex; align-items: center; gap: 6px; padding: 0 11px; height: 30px; line-height: 1; border-radius: 999px; font-size: .84rem; font-weight: 650;
  color: var(--g-act); background: rgba(var(--g-tint),.12); border: 1px solid rgba(var(--g-tint),.22); white-space: nowrap; }
.ai-pill i { width: 6px; height: 6px; border-radius: 50%%; background: #3CCB7F; box-shadow: 0 0 0 3px rgba(60,203,127,.2); }
.ai-pill i.off { background: #F2A33A; box-shadow: 0 0 0 3px rgba(242,163,58,.2); }
.st-key-ai_clear, .st-key-ai_mode_btn, .st-key-ai_close { width: auto !important; }
.st-key-ai_clear button, .st-key-ai_mode_btn button, .st-key-ai_close button { width: 34px; height: 34px; min-height: 0; padding: 0; border-radius: 50%% !important;
  background: var(--g-chip) !important; border: 1px solid var(--g-line) !important; transition: transform .35s var(--g-ease); }
.st-key-ai_clear button:hover { transform: rotate(-90deg); }
.st-key-ai_mode_btn button:hover, .st-key-ai_close button:hover { transform: scale(1.08); }
.st-key-ai_clear button *, .st-key-ai_mode_btn button *, .st-key-ai_close button * { color: var(--g-ink) !important; }

/* เวทีกลาง (การ์ดแก้วด้านใน) */
.st-key-ai_body { margin: 0; width: 100%% !important; border-radius: 0 !important; padding: 14px 18px 8px;
  background: transparent !important; border: 0 !important; box-shadow: none !important; scrollbar-width: thin;
  height: calc(var(--ai-h) - 208px) !important; max-height: none; }
div:has(> .st-key-ai_body) { flex: 0 0 auto !important; height: calc(var(--ai-h) - 208px) !important; }
.st-key-ai_body [data-testid="stVerticalBlock"] { gap: 28px; }

/* หน้าว่าง: หัวข้อใหญ่ตัวเชิง + การ์ดคำถาม */
.ai-hero { padding: 22px 6px 8px; animation: aiin .7s var(--g-ease) both; }
.ai-eyebrow { font-size: .78rem; letter-spacing: .26em; text-transform: uppercase; font-weight: 600; color: var(--g-muted); margin-bottom: 14px; }
.ai-h1 { font-family: "Fraunces", "Noto Serif Lao", Georgia, serif !important; font-weight: 400; font-size: 2.3rem; line-height: 1.15;
  letter-spacing: -.02em; color: var(--g-ink) !important; }
.ai-h1 em { font-style: normal; background: linear-gradient(90deg,var(--g-act),var(--g-act2)); -webkit-background-clip: text;
  background-clip: text; color: transparent !important; }
.ai-eyebrow.lo { letter-spacing: .02em; font-size: .9rem; }
.st-key-ai_chips { display: grid !important; grid-template-columns: 1fr 1fr; gap: 9px !important; margin-top: 6px; animation: aiin .8s var(--g-ease) .08s both; }
.st-key-ai_chips { grid-auto-rows: 1fr; }
.st-key-ai_chips { align-items: stretch; }
.st-key-ai_chips > div, .st-key-ai_chips > div > div, .st-key-ai_chips [data-testid="stButton"] { width: auto !important; height: 100%%; display: flex; flex: 1 1 auto; }
.st-key-ai_chips [data-testid="stButton"] { width: 100%% !important; }
.st-key-ai_chips button { height: 100%% !important; min-height: 62px !important; align-items: center; }
.st-key-ai_chips button { justify-content: flex-start !important; text-align: left; min-height: 0 !important; padding: 11px 13px !important;
  border-radius: 16px !important; background: var(--g-chip) !important; border: 1px solid var(--g-line) !important;
  box-shadow: 0 6px 18px -8px var(--g-shadow); backdrop-filter: blur(12px); transition: transform .4s var(--g-ease), box-shadow .4s var(--g-ease), background .3s; }
.st-key-ai_chips button:hover { transform: translateY(-2px); background: var(--g-card) !important; box-shadow: 0 14px 28px -10px var(--g-shadow); }
.st-key-ai_chips button > div, .st-key-ai_chips button [data-testid="stMarkdownContainer"] { justify-content: flex-start !important; text-align: left !important; }
.st-key-ai_chips button p { font-size: .95rem !important; line-height: 1.4 !important; font-weight: 550; color: var(--g-ink) !important; }
.st-key-ai_chips button [data-testid="stIconMaterial"] { color: var(--g-violet) !important; font-size: 1.2rem; }

/* ข้อความ */
@keyframes aiin { from { opacity: 0; transform: translateY(10px); filter: blur(4px) } to { opacity: 1; transform: none; filter: none } }
.ai-av { flex: 0 0 28px; width: 28px; height: 28px; margin-top: 4px; }
.ai-av svg { width: 28px; height: 28px; display: block; }
[class*="st-key-ai_bot_"] { flex-wrap: nowrap !important; align-items: flex-start; gap: 10px !important; animation: aiin .6s var(--g-ease) both; }
[class*="st-key-ai_bot_"] > div:first-child { flex: 0 0 28px; width: 28px !important; }
[class*="st-key-ai_bub_"] { background: transparent; border: 0; border-radius: 0; padding: 8px 0 0; width: auto !important;
  flex: 1 1 auto; min-width: 0; box-shadow: none; }
[class*="st-key-ai_bub_"] [data-testid="stVerticalBlock"] { gap: 6px; }
[class*="st-key-ai_bub_"] p, [class*="st-key-ai_bub_"] li, [class*="st-key-ai_bub_"] strong, [class*="st-key-ai_bub_"] span { color: var(--g-ink) !important; }
[class*="st-key-ai_bub_"] p, [class*="st-key-ai_bub_"] li { font-size: 1rem; line-height: 1.75; }
[class*="st-key-ai_bub_"] li::marker { color: var(--g-violet); }
[class*="st-key-ai_bub_"] sup { color: var(--g-violet) !important; font-weight: 700; }
.ai-me { display: flex; justify-content: flex-end; margin: 0 0 0 44px; padding: 12px 0 38px; animation: aiin .5s var(--g-ease) both; }
.ai-me span { background: var(--g-bub); color: var(--g-bubink); padding: 10px 15px;
  border-radius: 20px 20px 6px 20px; font-size: 1rem; line-height: 1.6; box-shadow: 0 12px 26px -10px rgba(18,19,16,.55),
  inset 0 1px 0 rgba(255,255,255,.35); }
.ai-typing { display: flex; gap: 10px; align-items: center; animation: aiin .5s var(--g-ease) both; }
.ai-dots { padding: 8px 0; display: flex; gap: 5px; align-items: center; }
.ai-dots i { width: 7px; height: 7px; border-radius: 50%%; background: var(--g-act); animation: aidot 1.3s infinite var(--g-ease); }
.ai-dots i:nth-child(2) { animation-delay: .16s; } .ai-dots i:nth-child(3) { animation-delay: .32s; }
.ai-dots span { margin-left: 7px; font-size: .9rem; color: var(--g-muted); }
@keyframes aidot { 0%%, 80%%, 100%% { transform: translateY(0) scale(.85); opacity: .45 } 40%% { transform: translateY(-5px) scale(1); opacity: 1 } }
.ai-det { margin-top: 6px; font-size: .88rem; }
.ai-det summary { cursor: pointer; color: var(--g-muted); font-weight: 600; list-style: none; }
.ai-det summary::before { content: "◇ "; color: var(--g-violet); }
.ai-src { margin: 7px 0; padding: 9px 12px; font-size: .86rem; line-height: 1.55; background: var(--g-chip); border-radius: 12px; color: var(--g-ink); border: 1px solid var(--g-line); }
.ai-src-t { color: var(--g-muted); margin-top: 3px; white-space: pre-wrap; max-height: 110px; overflow: auto; }

/* ช่องพิมพ์: แคปซูลแก้ว + ปุ่มส่งกลมสีม่วง */
[class*="st-key-ai_win_"] [data-testid="stChatInput"] { margin: 8px 12px 0; width: auto; }
[class*="st-key-ai_win_"] [data-testid="stChatInput"] > div {
  background: var(--g-field) !important; border: 1px solid var(--g-line) !important; border-radius: 999px !important;
  box-shadow: 0 12px 30px -14px var(--g-shadow), inset 0 1px 0 rgba(255,255,255,.6); padding-left: 8px;
  backdrop-filter: blur(16px); transition: box-shadow .4s var(--g-ease); }
[class*="st-key-ai_win_"] [data-testid="stChatInput"] > div:focus-within {
  box-shadow: 0 0 0 4px rgba(var(--g-tint),.16), 0 12px 30px -14px var(--g-shadow); border-color: rgba(var(--g-tint),.45) !important; }
[class*="st-key-ai_win_"] [data-testid="stChatInput"] textarea { color: var(--g-ink) !important; }
[class*="st-key-ai_win_"] [data-testid="stChatInput"] textarea::placeholder { color: var(--g-muted) !important; opacity: 1 !important; }
[class*="st-key-ai_win_"] [data-testid="stChatInputSubmitButton"] {
  width: 38px; height: 38px; border-radius: 50%% !important; background: var(--g-bub) !important;
  box-shadow: 0 8px 18px -6px rgba(18,19,16,.6); transition: transform .35s var(--g-ease); }
[class*="st-key-ai_win_"] [data-testid="stChatInputSubmitButton"]:hover { transform: scale(1.08); }
[class*="st-key-ai_win_"] [data-testid="stChatInputSubmitButton"] * { color: var(--g-bubink) !important; }
/* ปุ่มคัดลอก/แก้ไข ใต้ข้อความของเรา */
[class*="st-key-ai_msg_"] { gap: 0 !important; }
[class*="st-key-ai_tb_"] { margin: -30px 2px 0 0; justify-content: flex-end; opacity: 0; transform: translateY(-4px);
  transition: opacity .25s var(--g-ease), transform .25s var(--g-ease); width: 100%% !important; padding-bottom: 28px; pointer-events: none; }
[class*="st-key-ai_msg_"]:hover [class*="st-key-ai_tb_"], [class*="st-key-ai_tb_"]:focus-within { opacity: 1; transform: none; pointer-events: auto; }
.ai-cp, [class*="st-key-ai_tb_"] button { width: 30px !important; height: 30px !important; min-height: 0 !important; padding: 0 !important;
  display: grid; place-items: center; border-radius: 9px !important; border: 0 !important; background: transparent !important;
  color: var(--g-muted) !important; cursor: pointer; transition: background .2s, color .2s; }
.ai-cp { appearance: none; position: relative; }
.ai-cp:hover, [class*="st-key-ai_tb_"] button:hover { background: rgba(var(--g-tint),.14) !important; color: var(--g-act) !important; }
.ai-cp i { display: grid; place-items: center; font-style: normal; grid-area: 1/1; }
.ai-cp i::before { content: ""; width: 17px; height: 17px; background: currentColor; -webkit-mask: %(mcopy)s center/contain no-repeat; mask: %(mcopy)s center/contain no-repeat; }
.ai-cp i.b::before { -webkit-mask: %(mok)s center/contain no-repeat; mask: %(mok)s center/contain no-repeat; }
.ai-cp i.b { display: none; } .ai-cp.ok i.a { display: none; } .ai-cp.ok i.b { display: grid; color: #1FA971; }
[class*="st-key-ai_tb_"] [data-testid="stIconMaterial"] { font-size: 1.15rem !important; }
[class*="st-key-ai_tb_"] [data-testid="stHtml"], [class*="st-key-ai_tb_"] .stHtml { width: auto !important; }
.ai-stopped { color: var(--g-muted); font-style: italic; font-size: .92rem; }
/* แก้ไขข้อความ */
.st-key-ai_edit_wrap { margin: 6px 0 4px 44px; width: calc(100%% - 44px) !important; box-sizing: border-box; overflow: hidden; padding: 10px; border-radius: 20px; background: var(--g-field); border: 1px solid var(--g-line); }
.st-key-ai_edit_wrap textarea { background: transparent !important; border: 0 !important; box-shadow: none !important; font-size: 1rem !important;
  color: var(--g-ink) !important; }
.st-key-ai_edit_wrap button { border-radius: 999px !important; min-height: 0 !important; padding: 6px 16px !important; }
/* ปุ่มหยุด ทับตำแหน่งปุ่มส่ง */
div:has(> .st-key-ai_stop_wrap) { position: absolute; inset: 0; z-index: 60; pointer-events: none; height: auto !important; width: auto !important; }
.st-key-ai_stop_wrap { pointer-events: auto; }
.st-key-ai_stop_wrap { position: absolute; right: 30px; bottom: 73px; width: auto !important; z-index: 100000 !important; }
.st-key-ai_win_full .st-key-ai_stop_wrap { right: calc((100%% - min(884px, 100%%)) / 2 + 30px); }
.st-key-ai_stop_wrap button { width: 38px !important; height: 38px !important; min-height: 0 !important; padding: 0 !important; border-radius: 50%% !important;
  background: var(--g-bub) !important; border: 0 !important; color: var(--g-bubink) !important;
  box-shadow: 0 8px 18px -6px rgba(18,19,16,.7); animation: aipulse 1.6s ease-in-out infinite; }
[class*="st-key-ai_win_"]:has(.st-key-ai_stop) [data-testid="stChatInputSubmitButton"] { visibility: hidden !important; pointer-events: none; }
.st-key-ai_stop_wrap button * { color: var(--g-bubink) !important; } .st-key-ai_stop_wrap [data-testid="stIconMaterial"] { font-size: 1.3rem !important; }
@keyframes aipulse { 50%% { box-shadow: 0 0 0 7px rgba(var(--g-tint),.18), 0 8px 18px -6px rgba(18,19,16,.7); } }
/* ปุ่มเลือกความละเอียด: ซ่อนอยู่ซ้ายในช่องพิมพ์ */
[class*="st-key-ai_win_"] [data-testid="stChatInput"] textarea { padding-left: 8px !important; padding-right: 128px !important; font-size: 1rem !important; }
.st-key-ai_depth_wrap { position: relative; height: 0; overflow: visible; width: calc(100%% - 24px); margin: 0 12px; z-index: 3; }
.st-key-ai_depth_wrap [data-testid="stPopover"] { position: absolute; right: 66px; top: -53px; width: auto; }
.st-key-ai_depth_wrap button { height: 36px; min-height: 0 !important; padding: 0 12px 0 14px !important; border-radius: 999px !important;
  background: rgba(120,120,140,.10) !important; border: 0 !important; box-shadow: none !important; outline: none !important;
  color: var(--g-ink) !important; transition: background .25s var(--g-ease); }
.st-key-ai_depth_wrap button:hover, .st-key-ai_depth_wrap button:focus, .st-key-ai_depth_wrap button:focus-visible { background: rgba(var(--g-tint),.16) !important;
  outline: none !important; box-shadow: none !important; }
.st-key-ai_depth_wrap button * { color: var(--g-ink) !important; font-size: .92rem !important; font-weight: 600; letter-spacing: .005em; }
.st-key-ai_depth_wrap button [data-testid="stIconMaterial"] { font-size: 1.1rem !important; color: var(--g-muted) !important; }
/* เมนูที่เปิดออกมา */
[data-baseweb="popover"]:has(.st-key-ai_pick_wrap) { z-index: 1000060 !important; }
div[data-testid="stPopoverBody"]:has(.st-key-ai_pick_wrap) { top: -26px !important; }
div[data-testid="stPopoverBody"]:has(.st-key-ai_pick_wrap) { min-width: 300px; padding: 6px !important; border-radius: 20px !important;
  background: var(--g-win) !important; border: 1px solid var(--g-line) !important; backdrop-filter: blur(26px) saturate(180%%);
  -webkit-backdrop-filter: blur(26px) saturate(180%%); box-shadow: 0 24px 60px -16px var(--g-shadow) !important; }
.st-key-ai_pick_wrap [data-testid="stVerticalBlock"] { gap: 2px; }
.st-key-ai_pick_wrap button { justify-content: flex-start !important; text-align: left; border: 0 !important; background: transparent !important;
  border-radius: 14px !important; padding: 9px 12px !important; min-height: 0 !important; height: auto !important; }
.st-key-ai_pick_wrap button:hover { background: rgba(var(--g-tint),.10) !important; }
.st-key-ai_pick_wrap button p { text-align: left; line-height: 1.4 !important; font-size: .9rem !important; color: var(--g-muted) !important; margin: 0; }
.st-key-ai_pick_wrap button p strong { font-size: 1rem; color: var(--g-ink) !important; }
.st-key-ai_pick_wrap button > div, .st-key-ai_pick_wrap button span, .st-key-ai_pick_wrap button [data-testid="stMarkdownContainer"] {
  width: 100%%; justify-content: flex-start !important; text-align: left !important; }
[class*="st-key-ai_pick_"][class*="_on"] button { background: rgba(var(--g-tint),.14) !important; }
[class*="st-key-ai_pick_"][class*="_on"] button p strong::after { content: " ✓"; color: var(--g-act); }
.st-key-ai_win_full .st-key-ai_depth_wrap { max-width: 860px; width: calc(100%% - 24px); margin: 0 auto; }
/* กันสไตล์ทั่วไปของธีม (ปุ่ม/ช่องข้อความ) ไม่ให้ทับดีไซน์ของหน้าต่างนี้ */
.stApp [class*="st-key-ai_win_"] textarea { background: transparent !important; border: 0 !important; border-radius: 0 !important;
  box-shadow: none !important; color: var(--g-ink) !important; }
.stApp [class*="st-key-ai_win_"] .st-key-ai_clear button, .stApp [class*="st-key-ai_win_"] .st-key-ai_mode_btn button,
.stApp [class*="st-key-ai_win_"] .st-key-ai_close button { width: 32px !important; height: 32px !important; min-height: 0 !important;
  padding: 0 !important; display: grid; place-items: center; border-radius: 50%% !important; background: var(--g-chip) !important;
  border: 1px solid var(--g-line) !important; }
.stApp [class*="st-key-ai_win_"] .st-key-ai_chips button { padding: 11px 13px !important; border-radius: 16px !important; }
.ai-note { font-size: .78rem; color: var(--g-muted); text-align: center; padding: 8px 16px 14px; }
@media (prefers-reduced-motion: reduce) {
  .st-key-ai_fab button, [class*="st-key-ai_win_"], [class*="st-key-ai_win_"]::before, [class*="st-key-ai_win_"] > *,
  .ai-hero, .st-key-ai_chips, [class*="st-key-ai_bot_"], .ai-me, .ai-typing, .ai-dots i { animation: none !important; } }
@media (max-width: 640px) { .st-key-ai_win_float { right: 8px; bottom: 8px; max-width: calc(100vw - 16px); --ai-h: calc(100vh - 16px); }
  .st-key-ai_fab { right: 14px; bottom: 14px; } .st-key-ai_fab button { width: 54px; height: 54px; } .ai-h1 { font-size: 1.9rem; } }
</style>"""


def render_fab():
    """วาดปุ่มลอย หรือหน้าต่างแชต (เรียกจาก app.py ทุกหน้า ถ้าผู้ใช้เปิดไว้ในตั้งค่า)
    ปิดอยู่ → ปุ่มวงกลมมุมขวาล่าง · เปิด → หน้าต่างขยายออกจากปุ่มนั้น (ลอย หรือ เต็มจอ)"""
    prefs = (st.session_state.get("profile") or {}).get("prefs", {})
    st.session_state.setdefault("ai_chat", [])
    st.session_state.setdefault("ai_open", False)
    st.session_state.setdefault("ai_mode", prefs.get("ai_mode", "float"))
    st.session_state.setdefault("ai_depth", prefs.get("ai_depth", "normal"))
    g = GLASS["dark" if st.session_state.get("theme") == "dark" else "light"]
    if st.session_state.pop("_ai_swap", False):
        md("<style>[class*='st-key-ai_win_'] { animation: aisettle .3s var(--g-ease) both !important; }</style>")
    md(CSS % {**g, "uri": mascot.uri(), "mcopy": MASK_COPY, "mok": MASK_OK, "tease": T("tease").replace('"', "")})
    if not st.session_state.ai_open:
        with st.container(key="ai_fab"):
            st.button(mascot.NAME, key="ai_fab_btn", on_click=_open, help=T("fab"))
    else:
        with st.container(key=f"ai_win_{st.session_state.ai_mode}"):
            _panel()
