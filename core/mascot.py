# =====================================================
# mascot.py — สัญลักษณ์ผู้ช่วย "Meridian AI" (วาดเป็น SVG เอง ไม่ใช้รูปจากที่อื่น)
#   แนวคิด: ทรงกลมแก้วสีกราไฟต์ + เส้นเมริเดียน (เส้นแวง) สีเขียวมะนาวบางๆ + จุดเรืองแสง 1 จุด
#           = ชื่อ Meridian · โทนมืออาชีพแบบ Apple/Bloomberg ไม่ใช่ตัวการ์ตูน
#   svg(size)  → แท็ก <svg> ฝังในหน้า     uri() → data URI (ใช้เป็นพื้นหลังปุ่มลอย)
# =====================================================
import base64
from functools import lru_cache

NAME = "Meridian AI"

_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" width="{w}" height="{w}" role="img" aria-label="Meridian AI">
<defs>
 <linearGradient id="bg{i}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2E2F37"/><stop offset="1" stop-color="#0F0F12"/></linearGradient>
 <radialGradient id="sp{i}" cx=".34" cy=".28" r=".85"><stop offset="0" stop-color="#5B5D6A"/><stop offset=".55" stop-color="#25262D"/><stop offset="1" stop-color="#121216"/></radialGradient>
 <linearGradient id="ln{i}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#E9FF8A"/><stop offset="1" stop-color="#A8C93A"/></linearGradient>
 <radialGradient id="gl{i}" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#D4F25C" stop-opacity=".9"/><stop offset="1" stop-color="#D4F25C" stop-opacity="0"/></radialGradient>
 <style>.dt{{animation:mdt 3.6s ease-in-out infinite;transform-box:fill-box;transform-origin:center}}
 @keyframes mdt{{0%,100%{{opacity:.55;transform:scale(.8)}}50%{{opacity:1;transform:scale(1.15)}}}}
 @media (prefers-reduced-motion:reduce){{.dt{{animation:none}}}}</style>
</defs>
<circle cx="60" cy="60" r="59" fill="url(#bg{i})"/>
<circle cx="60" cy="60" r="58.4" fill="none" stroke="#fff" stroke-opacity=".16" stroke-width="1.2"/>
<circle cx="60" cy="60" r="34" fill="url(#sp{i})"/>
<g fill="none" stroke="url(#ln{i})" stroke-width="1.7" stroke-linecap="round">
 <ellipse cx="60" cy="60" rx="34" ry="34" stroke-opacity=".9"/>
 <ellipse cx="60" cy="60" rx="14" ry="34" stroke-opacity=".75"/>
 <ellipse cx="60" cy="60" rx="34" ry="12" stroke-opacity=".6" transform="rotate(-22 60 60)"/>
 <path d="M60 26 V94" stroke-opacity=".55"/>
</g>
<path d="M40 44 Q47 34 60 31" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="2.4" stroke-linecap="round"/>
<circle class="dt" cx="82" cy="46" r="9" fill="url(#gl{i})"/>
<circle cx="82" cy="46" r="3.2" fill="#E9FF8A"/>
</svg>"""


def svg(size: int = 64, uid: str = "a") -> str:
    return _SVG.format(w=size, i=uid).replace("\n", "")


@lru_cache(maxsize=None)
def uri() -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(svg(120, "f").encode()).decode()
