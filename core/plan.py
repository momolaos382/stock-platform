# =====================================================
# plan.py — สูตรของ 3 หน้าใหม่: "พอร์ตจัดอันดับ LSX" · "จำลอง DCA" · "วางแผนเป้าหมาย"
#   ranking_scores()   คะแนนคุณภาพ ณ แต่ละปีบัญชี (เฉพาะข้อมูลที่ประกาศแล้ว ณ วันนั้น → ไม่มองอนาคต)
#   backtest()         ทดสอบย้อนหลัง: ทุกปีเลือกหุ้นคะแนนสูงสุด N ตัว ถือเท่ากัน แล้วเทียบดัชนี LSX
#   dca()              ซื้อหุ้นเท่ากันทุกเดือน → เงินลงทุน / มูลค่า / กำไร
#   goal_*()           คำนวณเงินออมเพื่อเป้าหมาย (เกษียณ / การศึกษา / ความฝัน) + จำลองความไม่แน่นอน
# ทุกหน้าเป็น "การจำลอง" ไม่ใช่การซื้อขายจริง
# =====================================================
import numpy as np
import pandas as pd

from core import lao, valuation as val
from core.risk import TRADING_DAYS

REPORT_LAG_DAYS = 90      # งบปีบัญชีถือว่าประกาศแล้วหลังสิ้นปี 90 วัน (กันการมองอนาคต)
FIRST_REBALANCE_YEAR = 2022


# ---------- 1) คะแนนย้อนหลังแบบ point-in-time ----------
def ranking_scores(symbols=None) -> dict:
    """{symbol: [(วันที่คะแนนใช้ได้, คะแนน 0–10), ...]} — คำนวณซ้ำด้วยงบเท่าที่มี ณ สิ้นปีนั้น"""
    out = {}
    for s in symbols or lao.universe():
        try:
            t = val.build_table(lao.load(s))
        except Exception:
            continue
        rows = []
        for i in range(2, len(t) + 1):
            sc = val.score(t.iloc[:i])["score"]
            if sc is not None:
                rows.append((t.index[i - 1] + pd.Timedelta(days=REPORT_LAG_DAYS), float(sc)))
        if rows:
            out[s] = rows
    return out


def latest_score(rows, at):
    """คะแนนล่าสุดที่ประกาศแล้ว ณ วันที่ at (ไม่มี → None)"""
    ok = [sc for d, sc in rows if d <= at]
    return ok[-1] if ok else None


def _metrics(nav: pd.Series) -> dict:
    nav = nav.dropna()
    if len(nav) < 30:
        return {}
    r = nav.pct_change().dropna()
    years = (nav.index[-1] - nav.index[0]).days / 365.25
    return {"total": nav.iloc[-1] / nav.iloc[0] - 1,
            "cagr": (nav.iloc[-1] / nav.iloc[0]) ** (1 / years) - 1 if years > 0 else np.nan,
            "vol": float(r.std() * np.sqrt(TRADING_DAYS)),
            "mdd": float((nav / nav.cummax() - 1).min())}


def backtest(top_n: int = 5, scores: dict = None, prices: dict = None) -> dict:
    """ทดสอบย้อนหลังแบบจัดอันดับรายปี (ปรับพอร์ตทุก 30 เม.ย.)
    ทุกวันปรับพอร์ต: จัดอันดับหุ้นด้วยคะแนนที่ "ประกาศแล้ว" → ถือ N ตัวบนสุดน้ำหนักเท่ากันจนถึงรอบหน้า
    เทียบกับ  (1) ดัชนี LSX Composite  (2) ถือหุ้นที่มีคะแนนทุกตัวเท่ากัน
    คืน {"nav": DataFrame(portfolio, index, all), "picks": [{date, symbols, scores}], "metrics": {...}}"""
    scores = scores if scores is not None else ranking_scores()
    prices = prices if prices is not None else {s: lao.daily(s) for s in scores}
    idx = lao.index_daily()
    if not scores or idx is None:
        return {}
    end = min(max(p.index[-1] for p in prices.values()), idx.index[-1])
    dates = [pd.Timestamp(year=y, month=4, day=30) for y in range(FIRST_REBALANCE_YEAR, end.year + 1)]
    dates = [d for d in dates if d < end - pd.Timedelta(days=60)]
    if not dates:
        return {}

    def px(s, d):
        p = prices[s]
        p = p[p.index <= d]
        return float(p.iloc[-1]) if len(p) else None

    port, allw, picks = [], [], []
    nav_p = nav_a = 100.0
    for k, d in enumerate(dates):
        nxt = dates[k + 1] if k + 1 < len(dates) else end
        ranked = sorted(((latest_score(scores[s], d), s) for s in scores
                         if latest_score(scores[s], d) is not None and px(s, d)), reverse=True)
        if not ranked:
            continue
        chosen = [s for _, s in ranked[:top_n]]
        picks.append({"date": d, "symbols": chosen, "scores": [sc for sc, _ in ranked[:top_n]],
                      "universe": len(ranked)})
        days = idx.index[(idx.index >= d) & (idx.index <= nxt)]
        for label, group in (("p", chosen), ("a", [s for _, s in ranked])):
            base = {s: px(s, d) for s in group}
            cur = pd.Series({dd: np.mean([px(s, dd) / base[s] for s in group]) for dd in days})
            if label == "p":
                nav_start = nav_p
                port.append(cur * nav_start)
            else:
                nav_start = nav_a
                allw.append(cur * nav_start)
        nav_p, nav_a = port[-1].iloc[-1], allw[-1].iloc[-1]
    if not port:
        return {}
    p = pd.concat(port)
    p = p[~p.index.duplicated(keep="last")]
    a = pd.concat(allw)
    a = a[~a.index.duplicated(keep="last")]
    i = idx[(idx.index >= p.index[0]) & (idx.index <= p.index[-1])]
    nav = pd.DataFrame({"portfolio": p, "all": a, "index": i / i.iloc[0] * 100}).dropna()
    nav["portfolio"] = nav["portfolio"] / nav["portfolio"].iloc[0] * 100
    nav["all"] = nav["all"] / nav["all"].iloc[0] * 100
    return {"nav": nav, "picks": picks, "top_n": top_n,
            "metrics": {k: _metrics(nav[k]) for k in ("portfolio", "all", "index")}}


# ---------- 2) DCA: ซื้อเท่ากันทุกเดือน ----------
def dca(price: pd.Series, monthly: float, start: pd.Timestamp) -> pd.DataFrame:
    """ซื้อวันทำการแรกของแต่ละเดือน เป็นเงิน monthly ตั้งแต่เดือน start ถึงปัจจุบัน
    (ซื้อได้เป็นเศษหุ้น เพื่อให้เห็นภาพการสะสมแบบเรียบง่าย)  คืนตารางรายวัน: invested, units, value"""
    p = price.dropna()
    p = p[p.index >= pd.Timestamp(start)]
    if len(p) < 20 or monthly <= 0:
        return pd.DataFrame()
    first = p.groupby([p.index.year, p.index.month]).head(1)
    units = pd.Series(0.0, index=p.index)
    invested = pd.Series(0.0, index=p.index)
    units.loc[first.index] = monthly / first.values
    invested.loc[first.index] = monthly
    df = pd.DataFrame({"price": p, "invested": invested.cumsum(), "units": units.cumsum()})
    df["value"] = df["units"] * df["price"]
    return df


def dca_summary(df: pd.DataFrame, monthly: float) -> dict:
    last = df.iloc[-1]
    cash = [(d, -monthly) for d, v in df["invested"].diff().fillna(df["invested"]).items() if v > 0]
    cash.append((df.index[-1], float(last["value"])))
    n = (df["invested"].diff().fillna(df["invested"]) > 0).sum()
    lump_units = last["invested"] / float(df["price"].iloc[0])      # ถ้าลงก้อนเดียวตั้งแต่วันแรก
    return {"invested": float(last["invested"]), "value": float(last["value"]),
            "profit": float(last["value"] - last["invested"]),
            "ret": float(last["value"] / last["invested"] - 1),
            "avg_cost": float(last["invested"] / last["units"]), "price": float(last["price"]),
            "months": int(n), "xirr": xirr(cash), "lump_value": float(lump_units * last["price"])}


def xirr(cash: list):
    """ผลตอบแทนต่อปีของกระแสเงินสดที่ไม่เท่ากันทุกงวด (จับคู่แบบแบ่งครึ่ง)"""
    if len(cash) < 2:
        return None
    t0 = cash[0][0]
    ts = np.array([(d - t0).days / 365.25 for d, _ in cash])
    cf = np.array([c for _, c in cash])

    def npv(r):
        return float(np.sum(cf / (1 + r) ** ts))

    lo, hi = -0.95, 10.0
    if npv(lo) * npv(hi) > 0:
        return None
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if npv(lo) * npv(mid) > 0 else (lo, mid)
    return (lo + hi) / 2


# ---------- 3) วางแผนเป้าหมาย ----------
def fv(initial: float, monthly: float, years: float, annual: float) -> float:
    """มูลค่าอนาคตของเงินก้อนแรก + เงินออมรายเดือน (ทบต้นรายเดือน)"""
    n, r = int(round(years * 12)), annual / 12
    if r == 0:
        return initial + monthly * n
    g = (1 + r) ** n
    return initial * g + monthly * (g - 1) / r


def monthly_needed(target: float, initial: float, years: float, annual: float) -> float:
    """ต้องออมเดือนละเท่าไรจึงถึงเป้าหมาย (ไม่ติดลบ)"""
    n, r = int(round(years * 12)), annual / 12
    if n <= 0:
        return 0.0
    g = (1 + r) ** n if r else 1
    need = target - initial * g
    if need <= 0:
        return 0.0
    return need * r / (g - 1) if r else need / n


def retirement_target(expense_monthly: float, years_to_retire: float, years_in_retire: float,
                      inflation: float, ret_after: float) -> float:
    """เงินก้อนที่ต้องมี ณ วันเกษียณ เพื่อใช้จ่ายเดือนละ expense (ราคาวันนี้) ไปอีก years_in_retire ปี
    ค่าใช้จ่ายขยับตามเงินเฟ้อ / เงินก้อนที่เหลือโตตามผลตอบแทนหลังเกษียณ"""
    first_year = expense_monthly * 12 * (1 + inflation) ** years_to_retire
    real = (1 + ret_after) / (1 + inflation) - 1
    n = int(round(years_in_retire))
    if n <= 0:
        return 0.0
    if abs(real) < 1e-9:
        return first_year * n
    return first_year * (1 - (1 + real) ** -n) / real * (1 + real)      # จ่ายต้นปี


def simulate(initial: float, monthly: float, years: float, annual: float, vol: float,
             n: int = 1500, seed: int = 11) -> pd.DataFrame:
    """จำลองมูลค่าพอร์ตรายเดือน n เส้นทาง (ผลตอบแทนสุ่มแบบ lognormal) → เปอร์เซ็นไทล์ 10 / 50 / 90"""
    months = max(int(round(years * 12)), 1)
    rng = np.random.default_rng(seed)
    mu = np.log(1 + annual) / 12 - 0.5 * (vol ** 2) / 12
    r = rng.normal(mu, vol / np.sqrt(12), size=(n, months))
    v = np.full(n, float(initial))
    path = np.empty((n, months + 1))
    path[:, 0] = v
    for m in range(months):
        v = v * np.exp(r[:, m]) + monthly
        path[:, m + 1] = v
    return pd.DataFrame({"p10": np.percentile(path, 10, axis=0), "p50": np.percentile(path, 50, axis=0),
                         "p90": np.percentile(path, 90, axis=0)}), path[:, -1]
