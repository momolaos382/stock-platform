# =====================================================
# heatmap.py — แผนที่ความร้อนหุ้นลาว (LSX) 12 ตัว ใช้ร่วมกันทั้งหน้าแรก (landing) และหน้าหลักหลังล็อกอิน
#   data()        : % เปลี่ยนแปลงรายวันย้อนหลัง DAYS วันทำการ (ข้อมูลจริงจากไฟล์ราคา)
#   tiles_html()  : ช่องสี่เหลี่ยมของหุ้นแต่ละตัว (BCEL / EDL-GEN ช่องใหญ่)
#   card_html()   : การ์ดแผนที่ครบชุด (หัว + ตาราง + แถบความคืบหน้า)
#   CSS / JS      : หน้าตา + สคริปต์เล่นย้อนหลังทีละวัน (ใส่ครั้งเดียวต่อหน้า)
# =====================================================
import json

import streamlit as st

from core import tx
from core.ui import esc

DAYS = 24
SPAN = {"BCEL": (2, 2), "EDL-GEN": (2, 1)}       # (คอลัมน์, แถว) บนตาราง 4 คอลัมน์
ORDER = ("BCEL", "EDL-GEN", "JDB", "LAT")

TEXT = {
    "title": {"lo": "ແຜນທີ່ຄວາມຮ້ອນຮຸ້ນລາວ", "en": "Lao stock heatmap"},
    "sub": {"lo": "ລາຄາຂຶ້ນ-ລົງລາຍວັນ ຂອງທັງ 12 ຮຸ້ນ LSX", "en": "Daily moves of all 12 LSX stocks"},
    "last": {"lo": "ມື້ຫຼ້າສຸດ", "en": "Latest day"},
    "replay": {"lo": "ຍ້ອນຫຼັງ {n} ວັນເຮັດການ", "en": "Replay of the last {n} trading days"},
    "note": {"lo": "ຂໍ້ມູນຈິງຈາກ LSX · ບໍ່ແມ່ນລາຄາສົດ", "en": "Real LSX data · not live prices"},
}
T = tx.make(TEXT)


@st.cache_data(ttl=3600, show_spinner=False)
def data():
    try:
        import pandas as pd
        from core import lao
        uni = lao.universe()
        px = pd.DataFrame({lao.code_of(s): lao.daily(s) for s in uni}).sort_index().ffill()
        ch = (px.pct_change() * 100).tail(DAYS).fillna(0)
    except Exception:
        return None
    if len(ch) < 5:
        return None
    return {"days": [d.strftime("%d/%m/%Y") for d in ch.index],
            "chg": {c: [round(float(v), 2) for v in ch[c]] for c in ch.columns},
            "names": {lao.code_of(s): v[0] for s, v in uni.items()}}


def tiles_html(hm) -> str:
    order = list(ORDER) + [c for c in hm["chg"] if c not in ORDER]
    out = ""
    for c in order:
        cs, rs = SPAN.get(c, (1, 1))
        big = " big" if cs * rs > 1 else ""
        out += (f'<div class="hm-t{big}" data-c="{esc(c)}" style="grid-column:span {cs};grid-row:span {rs}">'
                f'<div><div class="c">{esc(c)}</div><div class="n">{esc(hm["names"].get(c, ""))}</div></div>'
                f'<div class="p">0.00%</div></div>')
    return out


def data_attr(hm) -> str:
    return esc(json.dumps({"days": hm["days"], "chg": hm["chg"]}, separators=(",", ":")))


def card_html(hm, cls="") -> str:
    """การ์ดแผนที่ครบชุด ห่อด้วยตัวที่มี data-hm (สคริปต์จะหาเจอเอง)"""
    return (f'<div class="{cls}" data-hm="{data_attr(hm)}" data-last="{esc(T("last"))}"><div class="lp-heat">'
            f'<div class="hm-head"><div><div class="hm-title">{T("title")}</div><div class="hm-sub">{T("sub")}</div></div>'
            f'<div class="hm-date"><i></i><span class="hm-d">–</span></div></div>'
            f'<div class="hm-grid">{tiles_html(hm)}</div>'
            f'<div class="hm-foot"><div class="hm-prog"><i></i></div><span>{T("replay", n=len(hm["days"]))} · {T("note")}</span></div>'
            f'</div></div>')


CSS = """
.lp-heat { border-radius: 26px; background: color-mix(in srgb, var(--surface) 88%, transparent); border: 1px solid var(--border);
  box-shadow: 0 30px 80px rgba(20,20,40,.14); padding: 20px; }
.hm-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; margin-bottom: 12px; }
.hm-title { font-weight: 800; font-size: 1.05rem; color: var(--ink); line-height: 1.3; }
.hm-sub { font-size: .8rem; color: var(--muted); }
.hm-date { display: inline-flex; align-items: center; gap: 7px; padding: 5px 11px; border-radius: 999px; background: var(--surface2);
  border: 1px solid var(--border); font-size: .76rem; font-weight: 700; color: var(--ink); white-space: nowrap; font-variant-numeric: tabular-nums; }
.hm-date i { width: 7px; height: 7px; border-radius: 50%; background: var(--accent); animation: lp-blink 1.4s ease-in-out infinite; }
.hm-date.last i { background: var(--good); }
@keyframes lp-blink { 50% { opacity: .25; transform: scale(.7); } }
.hm-grid { display: grid; grid-template-columns: repeat(4, 1fr); grid-auto-rows: 74px; gap: 6px; grid-auto-flow: dense; }
.hm-t { --i: 0; position: relative; border-radius: 14px; padding: 9px 11px; display: flex; flex-direction: column; justify-content: space-between;
  background: var(--surface2); color: var(--ink); overflow: hidden; transition: background-color .7s ease, transform .5s ease; }
.hm-t.up { background: color-mix(in srgb, var(--good) calc(12% + var(--i) * 40%), var(--surface2)); }
.hm-t.dn { background: color-mix(in srgb, var(--bad) calc(12% + var(--i) * 40%), var(--surface2)); }
.hm-t.flat { background: var(--surface2); }
.hm-t.pop { animation: hm-pop .6s ease; }
@keyframes hm-pop { 40% { transform: scale(1.045); } }
.hm-t .c { font-weight: 800; font-size: .92rem; line-height: 1.2; }
.hm-t .n { font-size: .68rem; color: var(--muted); line-height: 1.25; display: none; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.hm-t.big .n { display: block; }
.hm-t .p { white-space: nowrap; font-weight: 800; font-size: .92rem; font-variant-numeric: tabular-nums; align-self: flex-end; }
.hm-t.big .c { font-size: 1.5rem; } .hm-t.big .p { font-size: 1.05rem; }
.hm-foot { display: flex; align-items: center; gap: 12px; margin-top: 12px; }
.hm-prog { flex: 0 0 90px; height: 4px; border-radius: 4px; background: var(--border); overflow: hidden; }
.hm-prog i { display: block; height: 100%; width: 0; background: var(--accent); border-radius: 4px; transition: width .5s linear; }
.hm-foot span { font-size: .72rem; color: var(--muted); }
@media (max-width: 640px) {
  .lp-heat { padding: 14px; } .hm-head { flex-wrap: wrap; }
  .hm-grid { grid-template-columns: repeat(3, 1fr); grid-auto-rows: 62px; gap: 5px; }
  .hm-t { padding: 7px 8px; border-radius: 12px; } .hm-t .c, .hm-t .p { font-size: .8rem; }
  .hm-t.big .c { font-size: 1.1rem; } .hm-t.big .p { font-size: .9rem; }
  .hm-stats b { font-size: 1.5rem; } .hm-stats > div { padding: 12px; }
  /* 3 คอลัมน์: EDL-GEN เหลือช่องเดียว → 12 ตัวเต็ม 5 แถวพอดี ไม่มีช่องว่าง */
  .hm-t[data-c="EDL-GEN"] { grid-column: span 1 !important; }
  .hm-t[data-c="EDL-GEN"] .c, .hm-t[data-c="EDL-GEN"] .p { font-size: .8rem; } .hm-t[data-c="EDL-GEN"] .n { display: none; }
}
@media (prefers-reduced-motion: reduce) { .hm-t, .hm-prog i { transition: none; } .hm-t.pop, .hm-date i { animation: none; } }
"""

JS = r"""
<script>
(function () {
  if (window.__lpHeat) return; window.__lpHeat = true;
  function setup(box) {
    if (box.__hm) return; box.__hm = true;
    var D; try { D = JSON.parse(box.getAttribute('data-hm')); } catch (e) { return; }
    var tiles = {}; box.querySelectorAll('.hm-t').forEach(function (t) { tiles[t.getAttribute('data-c')] = t; });
    var dateEl = box.querySelector('.hm-d'), dateBox = box.querySelector('.hm-date'), bar = box.querySelector('.hm-prog i');
    var lastLabel = box.getAttribute('data-last'), n = D.days.length, i = -1, reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    function show(k, animate) {
      Object.keys(tiles).forEach(function (c) {
        var t = tiles[c], v = (D.chg[c] || [])[k] || 0, was = t.className;
        t.className = t.className.replace(/\b(up|dn|flat|pop)\b/g, '').replace(/\s+/g, ' ').trim() + (v > 0.004 ? ' up' : v < -0.004 ? ' dn' : ' flat');
        t.style.setProperty('--i', Math.min(1, Math.abs(v) / 5));
        t.querySelector('.p').textContent = (v > 0.004 ? '▲ +' : v < -0.004 ? '▼ ' : '') + (Math.abs(v) < 0.004 ? '0.00' : v.toFixed(2)) + '%';
        if (animate && Math.abs(v) > 2) { t.classList.add('pop'); }
      });
      var up = 0, dn = 0, fl = 0;
      Object.keys(tiles).forEach(function (c) { var v = (D.chg[c] || [])[k] || 0; if (v > 0.004) up++; else if (v < -0.004) dn++; else fl++; });
      var cu = box.querySelector('.hm-up'), cd = box.querySelector('.hm-dn'), cf = box.querySelector('.hm-fl');
      if (cu) { cu.textContent = up; cd.textContent = dn; cf.textContent = fl; }
      var last = k === n - 1;
      dateEl.textContent = last ? lastLabel + ' · ' + D.days[k] : D.days[k];
      dateBox.classList.toggle('last', last);
      bar.style.width = ((k + 1) / n * 100) + '%';
    }
    function tick() {
      i = (i + 1) % n; show(i, true);
      setTimeout(tick, i === n - 1 ? 3600 : 1250);
    }
    if (reduce) { show(n - 1, false); } else { tick(); }
  }
  function scan() { document.querySelectorAll('[data-hm]').forEach(setup); }
  scan(); new MutationObserver(scan).observe(document.body, { childList: true, subtree: true });
})();
</script>
"""


# ---------- แผนที่ความร้อน "วันล่าสุด" 3 ตลาด (หน้าหลักหลังล็อกอิน — ภาพนิ่ง ไม่เล่นย้อนหลัง) ----------
#   แต่ละตลาด: หุ้นใหญ่เรียงตามขนาดบริษัทโดยประมาณ → ตัวใหญ่ได้ช่องใหญ่กว่า
MARKETS = {
    "US": {"cols": 6, "big": 2, "wide": 2, "syms": [
        ("NVDA", "NVIDIA"), ("AAPL", "Apple"), ("MSFT", "Microsoft"), ("GOOGL", "Alphabet"), ("AMZN", "Amazon"),
        ("META", "Meta"), ("AVGO", "Broadcom"), ("TSLA", "Tesla"), ("BRK-B", "Berkshire"), ("JPM", "JPMorgan"),
        ("LLY", "Eli Lilly"), ("V", "Visa"), ("WMT", "Walmart"), ("XOM", "Exxon"), ("MA", "Mastercard"),
        ("NFLX", "Netflix"), ("COST", "Costco"), ("JNJ", "J&J"), ("HD", "Home Depot"), ("PG", "P&G"),
        ("KO", "Coca-Cola"), ("AMD", "AMD")]},
    "TH": {"cols": 6, "big": 2, "wide": 2, "syms": [
        ("DELTA.BK", "Delta"), ("PTT.BK", "PTT"), ("ADVANC.BK", "AIS"), ("AOT.BK", "AOT"), ("GULF.BK", "Gulf"),
        ("CPALL.BK", "CP All"), ("KBANK.BK", "Kasikorn"), ("SCB.BK", "SCB X"), ("BDMS.BK", "BDMS"),
        ("PTTEP.BK", "PTTEP"), ("BBL.BK", "Bangkok Bank"), ("KTB.BK", "Krungthai"), ("CPN.BK", "Central Pattana"),
        ("TRUE.BK", "True"), ("MINT.BK", "Minor"), ("CRC.BK", "Central Retail")]},
    "LA": {"cols": 4, "big": 1, "wide": 1, "syms": []},          # หุ้นลาวอ่านจากไฟล์ (ทั้ง 12 ตัว)
}

TEXT.update({
    "t3_title": {"lo": "ແຜນທີ່ຄວາມຮ້ອນ", "en": "Market heatmap"},
    "t3_sub": {"lo": "ລາຄາປິດຫຼ້າສຸດ ທຽບກັບມື້ກ່ອນ · ສີເຂັ້ມ = ເໜັງຕີງແຮງ", "en": "Latest close vs the previous day · darker = bigger move"},
    "t3_close": {"lo": "ປິດ {d}", "en": "Close {d}"},
    "t3_up": {"lo": "ຂຶ້ນ", "en": "Up"},
    "t3_dn": {"lo": "ລົງ", "en": "Down"},
    "t3_fl": {"lo": "ບໍ່ປ່ຽນ", "en": "Flat"},
    "t3_best": {"lo": "ຂຶ້ນແຮງສຸດ", "en": "Top gainer"},
    "t3_worst": {"lo": "ລົງແຮງສຸດ", "en": "Top loser"},
})


@st.cache_data(ttl=900, show_spinner=False)
def today(code: str):
    """{"date", "items": [(ตัวย่อ, ชื่อ, %)]} ของวันซื้อขายล่าสุด หรือ None"""
    try:
        import pandas as pd
        if code == "LA":
            from core import lao
            uni = lao.universe()
            px = pd.DataFrame({lao.code_of(s): lao.daily(s) for s in uni}).sort_index().ffill()
            names = {lao.code_of(s): v[0] for s, v in uni.items()}
            order = list(ORDER) + [c for c in px.columns if c not in ORDER]
            syms = [(c, names.get(c, "")) for c in order]
        else:
            import yfinance as yf
            syms = MARKETS[code]["syms"]
            px = yf.download([s for s, _ in syms], period="10d", interval="1d", auto_adjust=False,
                             progress=False, threads=True)["Close"]
            px = px.dropna(how="all")
            syms = [(s.replace(".BK", ""), n) for s, n in syms if s in px]
            px.columns = [c.replace(".BK", "") for c in px.columns]
        ch = px.pct_change() * 100
        last = ch.index[-1]
        items = [(c, n, float(ch[c].iloc[-1])) for c, n in syms if c in ch and pd.notna(ch[c].iloc[-1])]
        return {"date": last.strftime("%d/%m/%Y"), "items": items} if items else None
    except Exception:
        return None


def static_html(code: str, d: dict) -> str:
    """ตารางสีของวันล่าสุด + สรุป ขึ้น/ลง/ไม่เปลี่ยน + ตัวที่ขึ้น/ลงแรงสุด"""
    m = MARKETS[code]
    tiles = ""
    for i, (c, n, v) in enumerate(d["items"]):
        if code == "LA":
            cs, rs = SPAN.get(c, (1, 1))
        else:
            cs, rs = (2, 2) if i < m["big"] else (2, 1) if i < m["big"] + m["wide"] else (1, 1)
        cls = "up" if v > .004 else "dn" if v < -.004 else "flat"
        sign = "▲ " if cls == "up" else "▼ " if cls == "dn" else ""
        big = " big" if cs * rs > 1 else ""
        tiles += (f'<div class="hm-t {cls}{big}" title="{esc(n)} {v:+.2f}%" style="--i:{min(1, abs(v) / 4):.2f};'
                  f'grid-column:span {cs};grid-row:span {rs}"><div><div class="c">{esc(c)}</div>'
                  f'<div class="n">{esc(n)}</div></div><div class="p">{sign}{abs(v):.2f}%</div></div>')
    vals = [v for *_, v in d["items"]]
    up, dn = sum(v > .004 for v in vals), sum(v < -.004 for v in vals)
    best = max(d["items"], key=lambda x: x[2])
    worst = min(d["items"], key=lambda x: x[2])
    return (f'<div class="hm3"><div class="hm3-bar">'
            f'<span class="hm3-c up"><i></i>{T("t3_up")} <b>{up}</b></span>'
            f'<span class="hm3-c dn"><i></i>{T("t3_dn")} <b>{dn}</b></span>'
            f'<span class="hm3-c"><i></i>{T("t3_fl")} <b>{len(vals) - up - dn}</b></span>'
            f'<span class="hm3-d">{T("t3_close", d=d["date"])}</span></div>'
            f'<div class="hm-grid hm3-grid" style="grid-template-columns:repeat({m["cols"]},1fr)">{tiles}</div>'
            f'<div class="hm3-ext"><div><span>{T("t3_best")}</span><b>{esc(best[0])}</b><em class="tone-good">{best[2]:+.2f}%</em></div>'
            f'<div><span>{T("t3_worst")}</span><b>{esc(worst[0])}</b><em class="tone-bad">{worst[2]:+.2f}%</em></div></div></div>')


CSS3 = """
.hm3-bar { display:flex; align-items:center; gap:14px; flex-wrap:wrap; margin:.2rem 0 .7rem; font-size:.8rem; color:var(--muted); }
.hm3-c { display:inline-flex; align-items:center; gap:6px; } .hm3-c b { color:var(--ink); font-variant-numeric:tabular-nums; }
.hm3-c i { width:9px; height:9px; border-radius:3px; background:var(--surface2); border:1px solid var(--border); }
.hm3-c.up i { background:var(--good); border:0; } .hm3-c.dn i { background:var(--bad); border:0; }
.hm3-d { margin-left:auto; font-weight:700; color:var(--ink); font-variant-numeric:tabular-nums; }
.hm3-grid { grid-auto-rows:64px; gap:5px; }
.hm3-grid .hm-t { border-radius:12px; padding:8px 10px; transition:transform .15s ease; }
.hm3-grid .hm-t:hover { transform:scale(1.03); z-index:1; }
.hm3-grid .hm-t .c, .hm3-grid .hm-t .p { font-size:.82rem; }
.hm3-grid .hm-t.big .c { font-size:1.15rem; } .hm3-grid .hm-t.big .p { font-size:.95rem; }
.hm3-ext { display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-top:.7rem; }
.hm3-ext > div { display:flex; align-items:baseline; gap:8px; padding:9px 12px; border-radius:12px; background:var(--surface2); font-size:.8rem; }
.hm3-ext span { color:var(--muted); } .hm3-ext b { color:var(--ink); } .hm3-ext em { font-style:normal; font-weight:800; margin-left:auto; font-variant-numeric:tabular-nums; }
@media (max-width: 640px) {
  .hm3-grid { grid-template-columns:repeat(3,1fr) !important; grid-auto-rows:56px; }
  .hm3-grid .hm-t { grid-column:span 1 !important; grid-row:span 1 !important; }
  .hm3-grid .hm-t .n { display:none; } .hm3-grid .hm-t.big .c { font-size:.82rem; } .hm3-grid .hm-t.big .p { font-size:.82rem; }
}
"""
