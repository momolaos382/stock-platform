# =====================================================
# live.py — ข้อมูลหุ้น "สด" ให้ผู้ช่วย AI (Meridian AI)
#   ผู้ใช้ถามถึงหุ้นตัวไหน (ชื่อย่อ / ชื่อบริษัท / ชื่อที่พิมพ์เพี้ยนจากการพูด เช่น "n media" = NVIDIA)
#   → ดึงราคาล่าสุด + ผลวิเคราะห์ของเว็บเอง (คะแนนคุณภาพ, มูลค่าเหมาะสมสูตร Graham, โอกาสขาดทุน)
#   → ส่งเป็น "ข้อความอ้างอิง" ให้ LLM เหมือนเอกสาร แต่ระบุว่าเป็นข้อมูลสดจากระบบ
#   ใช้ core/data.py + core/valuation.py ตัวเดียวกับหน้า "วิเคราะห์หุ้น" → ตัวเลขตรงกับหน้าเว็บ
# =====================================================
import datetime as dt
import re

from core import data, valuation

# ชื่อที่คนมักพิมพ์/พูด (ลาว ไทย อังกฤษ และคำที่ระบบแปลงเสียงพิมพ์เพี้ยน) → ชื่อย่อหุ้น
ALIASES = {
    "nvidia": "NVDA", "nvdia": "NVDA", "n media": "NVDA", "en media": "NVDA", "envidia": "NVDA", "invidia": "NVDA",
    "เอ็นวิเดีย": "NVDA", "เอ็นวีเดีย": "NVDA", "ເອັນວິເດຍ": "NVDA", "ເອັນວີເດຍ": "NVDA",
    "apple": "AAPL", "แอปเปิล": "AAPL", "แอปเปิ้ล": "AAPL", "ແອັບເປິ້ນ": "AAPL", "ແອັບເປິລ": "AAPL",
    "tesla": "TSLA", "เทสลา": "TSLA", "ເທສລາ": "TSLA",
    "microsoft": "MSFT", "ไมโครซอฟท์": "MSFT", "ໄມໂຄຣຊອບ": "MSFT",
    "google": "GOOGL", "alphabet": "GOOGL", "กูเกิล": "GOOGL", "ກູໂກ": "GOOGL", "ກູເກິ້ນ": "GOOGL",
    "amazon": "AMZN", "อเมซอน": "AMZN", "ອາເມຊອນ": "AMZN",
    "meta": "META", "facebook": "META", "เฟซบุ๊ก": "META", "ເຟສບຸກ": "META",
    "netflix": "NFLX", "coca cola": "KO", "coke": "KO", "โค้ก": "KO",
    "ปตท": "PTT.BK", "ซีพีออลล์": "CPALL.BK", "เซเว่น": "CPALL.BK", "กสิกร": "KBANK.BK",
    "ການຄ້າຕ່າງປະເທດ": "BCEL.LSX", "ບີຊີອີແອລ": "BCEL.LSX", "ໄຟຟ້າລາວ": "EDL-GEN.LSX",
}
# คำตัวพิมพ์ใหญ่ที่ไม่ใช่ชื่อหุ้น
NOT_TICKER = {"AI", "PE", "EPS", "ROE", "ROA", "LSX", "SET", "US", "USA", "ETF", "CEO", "GDP", "IPO", "DCA", "OK",
              "THB", "LAK", "USD", "NAV", "PBV", "PB", "BV", "DY", "YOY", "Q", "I", "A", "P", "E", "VS", "AND", "THE"}
_TICK_RE = re.compile(r"(?<![A-Za-z0-9])([A-Za-z][A-Za-z0-9]{0,5}(?:[.\-][A-Za-z]{1,4})?)(?![A-Za-z0-9])")


def detect(q: str, limit: int = 2) -> list:
    """หาชื่อย่อหุ้นในคำถาม (เรียงตามที่เจอ ไม่ซ้ำ)"""
    uni = data.universe()
    found = []

    def add(sym):
        if sym and sym not in found:
            found.append(sym)

    low = q.lower()
    for name, sym in ALIASES.items():
        if name in low:
            add(sym)
    for sym, (name, _) in uni.items():                # ชื่อบริษัทเต็ม เช่น "walmart", "kasikornbank"
        n = name.lower().split(" (")[0]
        if len(n) >= 4 and n.isascii() and re.search(r"\b" + re.escape(n) + r"\b", low):
            add(sym)
    for tok in _TICK_RE.findall(q):
        up = tok.upper()
        if up in NOT_TICKER or tok.lower() in ALIASES:      # ชื่อบริษัทที่แปลงเป็นชื่อย่อไปแล้ว (เช่น NVIDIA → NVDA)
            continue
        s = data.clean_symbol(up)
        if (tok.isupper() or len(tok) >= 3) and (s in uni or (s and s + ".BK" in uni)):
            add(s if s in uni else s + ".BK")
        elif tok.isupper() and len(up) >= 2 and s:   # ชื่อย่อที่ไม่อยู่ในรายการ (เช่น AMD) → ลองดึงจาก Yahoo
            add(s)
    return found[:limit]


def _f(v, d=2):
    return f"{v:,.{d}f}"


def facts(sym: str):
    """ข้อความสรุปข้อมูลสดของหุ้น 1 ตัว (None ถ้าดึงไม่ได้)"""
    try:
        stock = data.load_stock(sym)
    except Exception:
        return None
    info, price_m = stock["info"], stock["price"]
    a = valuation.analyze(stock)
    q = data.load_quotes((sym,)).get(sym) or {}
    cur = info.get("currency") or ("LAK" if sym.endswith(".LSX") else "THB" if sym.endswith(".BK") else "USD")
    name = info.get("longName") or info.get("shortName") or data.universe().get(sym, (sym,))[0]
    price = q.get("price") or a["price"]
    lines = [f"{name} ({sym}), market {data.market_of(sym)}, currency {cur}.",
             f"Latest price: {_f(price)} {cur}" + (f", change vs previous day {q['chg']:+.2%}" if "chg" in q else "") + "."]
    if q.get("spark") and len(q["spark"]) > 5:
        lines.append(f"Change over the last month: {q['spark'][-1] / q['spark'][0] - 1:+.1%}.")
    if len(price_m) >= 13:
        last12 = price_m.iloc[-12:]
        lines.append(f"Change over 1 year: {price_m.iloc[-1] / price_m.iloc[-13] - 1:+.1%}; 12-month range about "
                     f"{_f(last12.min())} to {_f(last12.max())} {cur} (monthly closes).")
    if info.get("trailingPE"):
        lines.append(f"P/E ratio (price / earnings per share): {_f(info['trailingPE'], 1)}.")
    if a["score"] is not None:
        lines.append(f"Meridian business-quality score: {a['score']:.1f} out of 10 (growth, recent results, "
                     "financial strength, profitability, dividends).")
    fv = a["fair"]
    if fv["now"]:
        gap = price / fv["now"] - 1
        lines.append(f"Meridian fair-value estimate (simplified Benjamin Graham formula, assumed growth "
                     f"{fv['g']:.0%} per year): about {_f(fv['now'])} {cur}. The current price is "
                     f"{abs(gap):.0%} {'below' if gap < 0 else 'above'} this estimate. "
                     f"A 20% margin-of-safety reference level would be about {_f(fv['now'] * 0.8)} {cur}.")
    else:
        lines.append("No fair-value estimate: earnings per share are negative or missing.")
    if a["loss"] is not None:
        lines.append(f"Historical chance of a loss after holding 12 months: {a['loss']:.0%} of past periods.")
    return {"src": f"Meridian live data · {sym} · {dt.date.today():%Y-%m-%d}", "text": "\n".join(lines),
            "tk": sym.split(".")[0], "live": True}


def context(q: str) -> list:
    out = []
    for s in detect(q):
        f = facts(s)
        if f:
            out.append(f)
    return out
