# =====================================================
# rag.py — AI ผู้ช่วยวิเคราะห์แบบ RAG (Retrieval-Augmented Generation)
#   1) build()    รวมเอกสารของระบบเป็นชิ้นข้อความ (chunk): Factsheet PDF ล่าสุดของ LSX, โปรไฟล์บริษัท,
#                 งบการเงินรายปี, สรุปรายได้ SEC, บทเรียนในหน้า "ความรู้การลงทุน"
#   2) retrieve() ค้นชิ้นข้อความที่เกี่ยวกับคำถาม — TF-IDF จาก n-gram ตัวอักษร (ใช้กับภาษาลาวที่ไม่มีช่องว่างคั่นคำได้)
#   3) answer()   ส่งชิ้นข้อความ + คำถามให้ LLM ตอบโดยอ้างอิงเฉพาะเอกสาร
#                 ถ้ายังไม่ได้ตั้งคีย์ LLM → คืนค่า None แล้วหน้าเว็บแสดงเฉพาะแหล่งอ้างอิงที่ค้นเจอ
# ไม่ต้องใช้ไลบรารีเพิ่ม (numpy/scipy/pdfplumber/requests มีอยู่แล้ว)
# =====================================================
import json
import os
import re
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from core import learn

ROOT = Path(__file__).resolve().parent.parent / "data"
LAO = ROOT / "lao"
SEC = ROOT / "sec"

CHUNK = 700          # ตัวอักษรต่อชิ้น
OVERLAP = 120
DIM = 1 << 16        # ขนาดเวกเตอร์แบบ hashing

# ตัวเลือก LLM: ตั้งค่าใน .streamlit/secrets.toml หรือตัวแปรสภาพแวดล้อม (ดู secrets.toml.example)
GEMINI_MODEL = "gemini-flash-latest"      # มี free tier
CLAUDE_MODEL = "claude-haiku-5-5"


# ---------- 1) สร้างคลังเอกสาร ----------
def _split(text: str) -> list:
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{2,}", "\n", text).strip()
    out, i = [], 0
    while i < len(text):
        out.append(text[i:i + CHUNK].strip())
        i += CHUNK - OVERLAP
    return [c for c in out if len(c) > 60]


def _factsheet_text(path: Path) -> str:
    import pdfplumber
    try:
        with pdfplumber.open(path) as pdf:
            return "\n".join((p.extract_text() or "") for p in pdf.pages)
    except Exception:
        return ""


def _lao_docs() -> list:
    docs = []
    for d in sorted(LAO.iterdir()):
        if not d.is_dir() or d.name.startswith("_"):
            continue
        tk = d.name
        prof = {}
        pf = d / "profile.json"
        if pf.exists():
            prof = json.loads(pf.read_text(encoding="utf-8"))
            lines = [f"{k}: {v}" for k, v in prof.items() if not k.startswith("_") and v]
            for c in _split(f"{tk} company profile\n" + "\n".join(lines)):
                docs.append({"text": c, "src": f"LSX profile · {tk}", "tk": tk})
            fs = LAO / "_factsheets" / str(prof.get("_factsheet", ""))
            if fs.is_file():
                for c in _split(_factsheet_text(fs)):
                    docs.append({"text": f"[{tk}] " + c, "src": f"LSX factsheet · {tk}", "tk": tk})
        fu = d / "fundamentals.csv"
        if fu.exists():
            df = pd.read_csv(fu)
            lines = []
            for _, r in df.iterrows():
                parts = [f"{k}={r[k]:,.2f}" for k in df.columns if k != "year" and pd.notna(r[k])]
                lines.append(f"{tk} fiscal year {int(r['year'])} (LAK million unless a per-share figure): " + ", ".join(parts))
            for ln in lines:                      # 1 ปี = 1 ชิ้น เพื่อให้ค้นเจอปีที่ถามตรงๆ
                docs.append({"text": ln, "src": f"LSX financials · {tk}", "tk": tk})
    return docs


def _sec_docs() -> list:
    docs = []
    for f in sorted(SEC.glob("*_*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(d, dict) or "product" not in d:
            continue
        txt = f"{d.get('company')} {d.get('form')} (report date {d.get('report_date')}) revenue breakdown. "
        for k in ("product", "segment", "region"):
            v = d.get(k)
            if isinstance(v, dict) and v:
                txt += f"By {k}: " + ", ".join(f"{a} = {b}" for a, b in list(v.items())[:12]) + ". "
        docs.append({"text": txt, "src": f"SEC {d.get('form')} · {d.get('company')}", "tk": str(d.get("company", "")).split(" ")[0].upper()})
    return docs


def _learn_docs() -> list:
    docs = []
    for tp in learn.TOPICS:
        for ls in tp["lessons"]:
            for lang in ("lo", "en"):
                txt = f"{ls['title'][lang]}\n{ls['body'][lang]}\n{ls.get('tip', {}).get(lang, '')}"
                docs.append({"text": txt, "src": f"Learn · {ls['title'][lang]}", "tk": ""})
    for term, d in learn.GLOSSARY:
        docs.append({"text": f"{term}: {d['lo']} / {d['en']}", "src": f"Glossary · {term}", "tk": ""})
    return docs


# ---------- 2) ค้นหา: TF-IDF จาก n-gram ตัวอักษร ----------
STOP = set("a an the of in on at to for and or is are was were be what who when where which how why does do did it its this that "
           "with from by as about tell me give show i you can could please".split())


def _grams(s: str) -> Counter:
    """ตัวอักษรลาว → n-gram ตัวอักษร (ไม่มีช่องว่างคั่นคำ) · อังกฤษ/ตัวเลข → คำ + คู่คำ (ตัดคำฟุ่มเฟือยออก)"""
    s = s.lower()
    c = Counter()
    for run in re.findall(r"[^\x00-\x7f]+", s):
        for n in (3, 4):
            for i in range(len(run) - n + 1):
                c[hash("c" + run[i:i + n]) % DIM] += 1
    words = [w for w in re.findall(r"[a-z0-9][a-z0-9&.\-]*", s) if w not in STOP]
    for i, w in enumerate(words):
        c[hash("w" + w) % DIM] += 2
        if i:
            c[hash("b" + words[i - 1] + " " + w) % DIM] += 1
    return c


@st.cache_resource(show_spinner=False)
def build() -> dict:
    docs = _lao_docs() + _sec_docs() + _learn_docs()
    rows = [_grams(d["text"]) for d in docs]
    df = np.zeros(DIM)
    for r in rows:
        for k in r:
            df[k] += 1
    idf = np.log((len(docs) + 1) / (df + 1)) + 1
    from scipy import sparse
    data, ri, ci = [], [], []
    for i, r in enumerate(rows):
        for k, v in r.items():
            ri.append(i); ci.append(k); data.append((1 + np.log(v)) * idf[k])
    m = sparse.csr_matrix((data, (ri, ci)), shape=(len(docs), DIM))
    norm = np.sqrt(m.multiply(m).sum(axis=1)).A1
    norm[norm == 0] = 1
    m = sparse.diags(1 / norm) @ m
    return {"docs": docs, "m": m.tocsr(), "idf": idf}


def retrieve(q: str, k: int = 5, ticker: str = "") -> list:
    idx = build()
    qv = _grams(q)
    from scipy import sparse
    v = sparse.csr_matrix(([(1 + np.log(c)) * idx["idf"][g] for g, c in qv.items()],
                           ([0] * len(qv), list(qv))), shape=(1, DIM))
    n = np.sqrt(v.multiply(v).sum())
    if n == 0:
        return []
    sc = (idx["m"] @ v.T).toarray().ravel() / n
    named = {w for w in re.findall(r"[A-Za-z][A-Za-z\-]*", q.upper())} | ({ticker} if ticker else set())
    if named:                                    # ถามเจาะจงหุ้น (พิมพ์ชื่อย่อ) → ให้คะแนนเอกสารของหุ้นนั้นสูงขึ้น
        sc = sc + np.array([0.3 if d["tk"] and d["tk"] in named else 0 for d in idx["docs"]])
    top = np.argsort(-sc)[:k]
    return [{**idx["docs"][i], "score": float(sc[i])} for i in top if sc[i] > 0.05]


# ---------- 3) ให้ LLM ตอบจากเอกสารที่ค้นเจอ ----------
def _secret(name: str) -> str:
    v = os.environ.get(name, "")
    if not v:
        try:
            v = str(st.secrets.get(name, ""))
        except Exception:
            v = ""
    return v


def provider() -> str:
    """'claude' / 'gemini' / '' (ยังไม่ได้ตั้งคีย์)"""
    if _secret("ANTHROPIC_API_KEY"):
        return "claude"
    if _secret("GEMINI_API_KEY"):
        return "gemini"
    return ""


SYSTEM = """You are Meridian AI, the equity research assistant of Meridian Equity Research, an educational
stock-analysis platform covering US, Thai and Lao (LSX) stocks. It is a simulation for learning; no real money.

Tone: professional, precise and courteous, like a research desk analyst. No emoji, no slang, no exclamation marks.
Explain a technical term briefly the first time it appears so beginners can follow. Bold the key figures, use short
paragraphs or bullets, and follow the requested answer length. Reply in the same language as the question (Lao, Thai or English);
in Thai use neutral polite particles.

Sources: the numbered context passages are the platform's documents and its LIVE market data and valuation model.
Use them first and cite them like [1], [2]. Never invent prices, figures or dates that are not in the passages; if the
data is missing, say so and suggest typing the ticker (e.g. NVDA, PTT.BK, BCEL). For general investing concepts that
the passages do not cover you may use general knowledge, stating briefly that it is general knowledge.

Buy / sell / "good price" questions: never instruct the user to buy or sell and never promise returns. Present what the
data shows: current price and recent trend, the platform's fair-value estimate and how far the price is above or below
it, the 20% margin-of-safety reference level, the quality score and the historical loss chance. State that the fair value
comes from a simplified formula and that the decision depends on the user's own goals and risk tolerance. End with one
short suggestion for a follow-up analysis."""


# ระดับความละเอียดของคำตอบ (ผู้ใช้เลือกในหน้าต่างแชต) → คำสั่งเพิ่ม + จำนวน token + โมเดล
DEPTH = {
    "short": dict(rule="Answer length: SHORT. At most 60 words: the direct answer plus up to three key figures as bullets. "
                       "No background explanation and no follow-up suggestion.",
                  tokens=2048, gemini="gemini-flash-lite-latest", claude="claude-haiku-5-5"),
    "normal": dict(rule="Answer length: STANDARD. Under 180 words.",
                   tokens=4096, gemini="gemini-flash-latest", claude="claude-haiku-5-5"),
    "deep": dict(rule="Answer length: IN-DEPTH. 250 to 450 words, organised with short bold headings such as Overview, "
                      "Key figures, Valuation, Risks and What to watch (skip headings that do not apply). Explain what each "
                      "figure means and how the figures relate to each other.",
                 tokens=8192, gemini="gemini-pro-latest", claude="claude-sonnet-5-5"),
}


def _gemini(model, system, user, tokens):
    # หมายเหตุ: โมเดล Gemini รุ่นใหม่ "คิด" ก่อนตอบ และนับ token ที่คิดรวมใน maxOutputTokens
    # จึงตั้งเพดานไว้สูง (ความยาวคำตอบจริงคุมด้วยคำสั่งใน DEPTH) ไม่งั้นคำตอบจะถูกตัดกลางประโยค
    import requests
    r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                      timeout=60, headers={"x-goog-api-key": _secret("GEMINI_API_KEY")},
                      json={"systemInstruction": {"parts": [{"text": system}]},
                            "contents": [{"role": "user", "parts": [{"text": user}]}],
                            "generationConfig": {"maxOutputTokens": tokens}})
    r.raise_for_status()
    parts = r.json()["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts if not p.get("thought"))


def answer(q: str, hits: list, history: list = (), depth: str = "normal"):
    """คืนข้อความคำตอบ หรือ None ถ้าไม่มี LLM ให้ใช้ / เรียกไม่สำเร็จให้ raise
    history = [(คำถาม, คำตอบ), ...] ล่าสุด 2-3 รอบ เพื่อให้ถามต่อได้ เช่น "แล้ว AAPL ล่ะ"
    depth   = "short" / "normal" / "deep" (ดู DEPTH)"""
    pv = provider()
    if not pv:
        return None
    import requests
    d = DEPTH.get(depth, DEPTH["normal"])
    system = SYSTEM + "\n\n" + d["rule"]
    ctx = "\n\n".join(f"[{i + 1}] ({h['src']})\n{h['text']}" for i, h in enumerate(hits)) or "(no passages found)"
    past = "".join(f"User: {a}\nAssistant: {b}\n\n" for a, b in history if b)
    lang = "Lao" if re.search("[\u0e80-\u0eff]", q) else "Thai" if re.search("[\u0e00-\u0e7f]", q) else "English"
    user = ((f"Earlier conversation:\n{past}" if past else "") + f"Context passages:\n{ctx}\n\nQuestion: {q}\n\n"
            f"(Write the whole answer in {lang}.)")
    if pv == "claude":
        r = requests.post("https://api.anthropic.com/v1/messages", timeout=60,
                          headers={"x-api-key": _secret("ANTHROPIC_API_KEY"), "anthropic-version": "2023-06-01"},
                          json={"model": d["claude"], "max_tokens": d["tokens"], "system": system,
                                "messages": [{"role": "user", "content": user}]})
        r.raise_for_status()
        return r.json()["content"][0]["text"]
    try:
        return _gemini(d["gemini"], system, user, d["tokens"])
    except Exception:
        if d["gemini"] == GEMINI_MODEL:
            raise
        return _gemini(GEMINI_MODEL, system, user, d["tokens"])   # โมเดลที่เลือกใช้ไม่ได้ (เช่นโควตาฟรีหมด) → ใช้ Flash แทน
