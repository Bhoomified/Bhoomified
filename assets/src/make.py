"""
Generates the profile README assets: animated banner (dark + light), project
cards, a 'now' card and a wavy divider. Every SVG embeds only the glyphs it
uses (subset WOFF2 as data URIs), so it renders the same in GitHub's <img>.
"""
import base64, io, re, html
from pathlib import Path
from fontTools.subset import Subsetter, Options
from fontTools.ttLib import TTFont

HERE = Path(__file__).parent
OUT = HERE.parent if HERE.parent.name == "assets" else HERE.parent / "assets"
(OUT / "cards").mkdir(parents=True, exist_ok=True)

FONTS = {
    "fr": ("Fraunces", HERE / "fraunces-latin-full-normal.woff2"),
    "cv": ("Caveat", HERE / "caveat-latin-700-normal.woff2"),
    "nu": ("Nunito", HERE / "nunito-latin-wght-normal.woff2"),
}

# palette (from Bhoomi's own README violet/blue, softened into pastels)
INK = "#2D2438"
PAPER = "#FFFDF8"
C = dict(peach="#FFB59A", lav="#C3B1FF", mint="#8FDCB9", butter="#FFD96B", sky="#9CC8FF", rose="#FFA9CB", violet="#B565D8", blue="#5FA8D3")
BG = dict(peach="#FFE3D8", lav="#ECE5FF", mint="#DDF5EA", butter="#FFF3C4", sky="#E0EEFF", rose="#FFE2EE")


import uharfbuzz as hb
from fontTools.pens.basePen import BasePen

_FACES = {}


def _face(key):
    if key not in _FACES:
        f = TTFont(FONTS[key][1]); f.flavor = None
        buf = io.BytesIO(); f.save(buf)
        _FACES[key] = (hb.Face(buf.getvalue()), f["head"].unitsPerEm)
    return _FACES[key]


class _Pen(BasePen):
    def __init__(self, ox, oy, s):
        super().__init__(None); self.ox, self.oy, self.s, self.d = ox, oy, s, []
    def _p(self, pt):
        return f"{self.ox + pt[0]*self.s:.1f} {self.oy - pt[1]*self.s:.1f}"
    def _moveTo(self, p): self.d.append("M" + self._p(p))
    def _lineTo(self, p): self.d.append("L" + self._p(p))
    def _curveToOne(self, a, b, c): self.d.append("C" + " ".join(map(self._p, (a, b, c))))
    def _qCurveToOne(self, a, b): self.d.append("Q" + " ".join(map(self._p, (a, b))))
    def _closePath(self): self.d.append("Z")


def outline(key, text, x, y, size, weight, anchor):
    face, upem = _face(key)
    font = hb.Font(face)
    var = {"wght": weight}
    if key == "fr": var.update({"opsz": 144, "SOFT": 100, "WONK": 1})
    if key != "cv":
        font.set_variations(var)
    buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
    hb.shape(font, buf, {"kern": True, "liga": True})
    s = size / upem
    total = sum(p.x_advance for p in buf.glyph_positions) * s
    x0 = x - (total / 2 if anchor == "middle" else total if anchor == "end" else 0)
    d, pen_x = [], 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        pen = _Pen(x0 + (pen_x + pos.x_offset) * s, y - pos.y_offset * s, s)
        font.draw_glyph_with_pen(info.codepoint, pen)
        d += pen.d; pen_x += pos.x_advance
    return "".join(d)


def dedupe_attrs(svg):
    """Later attributes win (lets doodles override the default stroke)."""
    def fix(m):
        seen = {}
        for k, v in re.findall(r'([\w:-]+)="([^"]*)"', m.group(2)):
            seen.pop(k, None); seen[k] = v
        return "<" + m.group(1) + "".join(f' {k}="{v}"' for k, v in seen.items()) + m.group(3)
    return re.sub(r'<([a-zA-Z]+)((?:\s+[\w:-]+="[^"]*")+)\s*(/?>)', fix, svg)


def measure(key, text, size, weight=400):
    face, upem = _face(key)
    font = hb.Font(face)
    if key != "cv": font.set_variations({"wght": weight})
    buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
    hb.shape(font, buf, {"kern": True})
    return sum(p.x_advance for p in buf.glyph_positions) * size / upem


def finish(svg: str) -> str:
    """Turn every <text> into outlined paths so it renders identically everywhere
    (no font loading inside GitHub's <img>)."""
    svg = dedupe_attrs(svg)

    def conv(m):
        attrs = dict(re.findall(r'([\w:-]+)="([^"]*)"', m.group(1)))
        body = html.unescape(re.sub(r"<[^>]+>", "", m.group(2)))
        cls = attrs.get("class", "").split()
        key = next(k for k in FONTS if k in cls)
        rest = " ".join(c for c in cls if c not in FONTS)
        d = outline(key, body, float(attrs.get("x", 0)), float(attrs.get("y", 0)), float(attrs.get("font-size", 16)),
                    float(attrs.get("font-weight", 400)), attrs.get("text-anchor", "start"))
        keep = "".join(f' {k}="{attrs[k]}"' for k in ("fill", "opacity", "transform") if k in attrs)
        c = f' class="{rest}"' if rest else ""
        return f'<path{c}{keep} d="{d}"/>'

    svg = re.sub(r"<text([^>]*)>(.*?)</text>", conv, svg, flags=re.S)
    return svg

def esc(s):
    return html.escape(s, quote=True)


# ── Doodles (original, hand-drawn style) ──────────────────────────────────
D = f'fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"'


def doodle(slug):
    p = {}
    p["dhruva"] = f"""
<path d="M0 196 C 70 150, 120 210, 190 160 S 270 120, 320 140" stroke="{C['lav']}" stroke-width="12" fill="none" stroke-linecap="round"/>
<path d="M0 196 C 70 150, 120 210, 190 160 S 270 120, 320 140" {D} stroke-dasharray="10 12" stroke-width="2.5"/>
<path d="M196 176V112a52 52 0 0 1 104 0v64" fill="{C['peach']}" {D.replace('fill="none" ','')}/>
<path d="M214 176v-58a34 34 0 0 1 68 0v58" fill="{PAPER}" {D.replace('fill="none" ','')}/>
<text x="224" y="152" class="cv" font-size="20" fill="{INK}">tunnel!</text>
<g transform="rotate(-10 86 100)"><rect x="52" y="34" width="72" height="124" rx="16" fill="{C['butter']}" {D.replace('fill="none" ','')}/><rect x="62" y="50" width="52" height="84" rx="8" fill="{PAPER}" {D.replace('fill="none" ','')}/><path d="M72 120c8-14 18-10 22-26s10-18 14-22" {D} stroke-dasharray="4 5"/><circle cx="108" cy="72" r="6" fill="{C['rose']}" {D.replace('fill="none" ','')}/><path d="M80 146h16" {D}/></g>
<g transform="translate(150 6)"><rect x="10" y="12" width="20" height="16" rx="4" fill="{C['sky']}" {D.replace('fill="none" ','')}/><path d="M0 20h10M30 20h10" {D}/><path d="M48 0l14 14m0-14L48 14" {D} stroke="#E5486F" stroke-width="4"/></g>"""
    tiers = [("HOT", C["peach"], 30), ("WARM", C["butter"], 78), ("COLD", C["sky"], 126), ("ARCHIVE", C["lav"], 174)]
    p["ayojna"] = "".join(
        f'<rect x="{70+i*8}" y="{y}" width="{150-i*16}" height="36" rx="12" fill="{c}" {D.replace("fill=\"none\" ","")}/><text x="{84+i*8}" y="{y+25}" class="cv" font-size="22" fill="{INK}">{t}</text>'
        for i, (t, c, y) in enumerate(tiers)
    ) + f"""
<rect x="240" y="40" width="34" height="28" rx="8" fill="{C['mint']}" {D.replace('fill="none" ','')}/><path d="M257 74c20 30 20 70 -8 104m0 0 2-14m-2 14 12-6" {D}/>
<path d="M24 70c12-4 22-4 34 0v26c0 16-17 24-17 24s-17-8-17-24z" fill="{C['mint']}" {D.replace('fill="none" ','')}/><path d="M32 92l7 7 12-14" {D}/>"""
    lines = "".join(f'<path d="M56 {86+i*18}c22-4 50-4 82 2M182 {88+i*18}c22-6 54-6 82-2" {D}/>' for i in range(4))
    p["ayurvidya"] = f"""
<path d="M160 64c-30-20-80-22-124-10v116c44-12 94-10 124 10 30-20 80-22 124-10V54c-44-12-94-10-124 10z" fill="{C['butter']}" {D.replace('fill="none" ','')}/><path d="M160 64v116" {D}/>{lines}
<path d="M206 8h96a14 14 0 0 1 14 14v26a14 14 0 0 1-14 14h-58l-18 16 4-16h-24a14 14 0 0 1-14-14V22a14 14 0 0 1 14-14z" fill="{C['lav']}" {D.replace('fill="none" ','')}/><text x="216" y="42" class="cv" font-size="22" fill="{INK}">verse 12 [1]</text>
<path d="M24 196c20-30 50-40 80-36M56 174c-6-10-2-20 8-24M76 166c4-12 14-16 24-14" {D} stroke="#3FAE7F" stroke-width="5"/>"""
    nodes = [(60, 150, C["peach"], 28, "cert"), (140, 80, C["lav"], 34, "skill"), (232, 140, C["mint"], 32, "project"), (252, 50, C["butter"], 22, ""), (110, 192, C["sky"], 16, "")]
    p["memora"] = f'<path d="M80 132 118 104M170 92l66 -34M164 100l44 26M76 168l26 14" {D} stroke-dasharray="6 6"/>' + "".join(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" {D.replace("fill=\"none\" ","")}/>' + (f'<text x="{x}" y="{y+6}" text-anchor="middle" class="cv" font-size="19" fill="{INK}">{t}</text>' if t else "")
        for x, y, c, r, t in nodes
    )
    p["neetiai"] = f"""
<ellipse cx="120" cy="130" rx="74" ry="54" fill="{C['rose']}" {D.replace('fill="none" ','')}/><circle cx="64" cy="118" r="4" fill="{INK}"/><path d="M190 124c14-2 22 6 20 16-2 8-10 10-18 8" fill="{C['rose']}" {D.replace('fill="none" ','')}/><path d="M76 92l-6-20 22 12M96 180v18M150 180v18M120 76h28" {D}/>
<circle cx="134" cy="48" r="17" fill="{C['butter']}" {D.replace('fill="none" ','')}/><path d="M127 40h14M127 45h14M131 40c9 0 9 10 0 10h-3l11 10" fill="none" stroke="{INK}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M220 190l24-30 20 12 36-58" stroke="{C['mint']}" stroke-width="8" fill="none" stroke-linecap="round" stroke-linejoin="round"/><path d="M220 190l24-30 20 12 36-58m0 0-14 2m14-2 2 14" {D}/>"""
    boxes = [(30, "3 | 9"), (124, "17 | 30"), (218, "42 | 58")]
    p["mini-rdbms"] = f'<rect x="120" y="20" width="80" height="34" rx="12" fill="{C["lav"]}" {D.replace("fill=\"none\" ","")}/><text x="160" y="44" text-anchor="middle" class="cv" font-size="22" fill="{INK}">17 | 42</text>' + "".join(
        f'<rect x="{x}" y="100" width="76" height="32" rx="12" fill="{C["sky"]}" {D.replace("fill=\"none\" ","")}/><text x="{x+38}" y="123" text-anchor="middle" class="cv" font-size="20" fill="{INK}">{t}</text>' for x, t in boxes
    ) + f"""<path d="M140 54 70 100M160 54v46M180 54l76 46" {D}/>
<path d="M110 160c0-8 100-8 100 0v34c0 8-100 8-100 0z" fill="{C['butter']}" {D.replace('fill="none" ','')}/><path d="M110 160c0 8 100 8 100 0M110 176c0 8 100 8 100 0" {D}/>"""
    frames = "".join(f'<rect x="{34+i*46}" y="78" width="36" height="64" rx="6" fill="{PAPER}" {D.replace("fill=\"none\" ","")}/><circle cx="{52+i*46}" cy="104" r="8" {D}/>' for i in range(4))
    holes = "".join(f'<rect x="{28+i*28}" y="64" width="10" height="8" rx="2" fill="{INK}"/><rect x="{28+i*28}" y="148" width="10" height="8" rx="2" fill="{INK}"/>' for i in range(7))
    p["veritasai"] = f"""<rect x="20" y="60" width="200" height="100" rx="10" fill="{C['sky']}" {D.replace('fill="none" ','')}/>{frames}{holes}
<circle cx="236" cy="96" r="42" fill="{C['lav']}" {D.replace('fill="none" ','')}/><circle cx="236" cy="96" r="28" fill="{PAPER}" {D.replace('fill="none" ','')}/><path d="M266 128l34 34" {D} stroke-width="10"/><text x="236" y="110" text-anchor="middle" class="fr" font-size="38" font-weight="700" fill="{INK}">?</text>"""
    p["wildfire"] = f"""
<path d="M90 190c-40 0-60-40-40-80 8 20 20 24 24 20-6-30 10-60 40-80-6 30 24 44 26 80 8-6 10-14 10-22 20 30 14 82-60 82z" fill="{C['peach']}" {D.replace('fill="none" ','')}/>
<path d="M96 190c-16 0-26-16-18-32 4 10 12 10 14 6 0-16 8-26 18-32-2 14 14 22 10 40-4 12-12 18-24 18z" fill="{C['butter']}" {D.replace('fill="none" ','')}/>
<circle cx="240" cy="70" r="40" fill="{C['sky']}" {D.replace('fill="none" ','')}/><path d="M240 46v24l16 10" {D}/><path d="M180 196h120M180 140h20v14h30v14h40v14h30" {D}/>
<text x="186" y="128" class="cv" font-size="19" fill="{INK}">12h 24h 48h 72h</text>"""
    p["kubecast"] = f"""
<g stroke="{INK}" stroke-width="4" stroke-linejoin="round">
<path d="M20 180V40M20 180H300" fill="none"/>
<path d="M40 174v-46h60v46m12 0V92h60v82m12 0V60h60v114" fill="{C['mint']}"/>
<path d="M24 109Q60 46 105 80T200 40L230 24m-24-4 24 4-7 24" fill="none"/>
<path d="M196 155a28 28 0 0 1 10-54 38 38 0 0 1 74 4 25 25 0 0 1 0 50Z" fill="{C['sky']}"/></g>"""
    p["forecastrophe"] = f"""
<g stroke="{INK}" stroke-width="4" stroke-linecap="round">
<circle cx="99" cy="70" r="46" fill="{C['butter']}"/>
<path d="M70 136a32 32 0 0 1 18-62 52 52 0 0 1 99-9 36 36 0 0 1 48 25 24 24 0 0 1 0 46Z" fill="{C['lav']}"/>
<path d="M96 154l-14 26m54-26-22 42m62-42-14 26m54-26-22 42" stroke="{C['blue']}" stroke-width="10"/>
<path d="M190 112h92q26 0 13-20t-23 0M47 54H15m40-22-15-14" fill="none"/></g>"""
    return p[slug]


# ── Project cards ─────────────────────────────────────────────────────────
PROJECTS = [
    dict(slug="dhruva", name="Dhruva", tint="butter", tag=["Phone-only navigation", "that keeps going when GPS dies"], pill="SIH '26 · ISRO · duo build",
         stat=("6.8%", "drift", "ISRO limit: 10%"), tech=["Kotlin", "PyTorch · ONNX", "Kalman filter", "OSMDroid"]),
    dict(slug="ayojna", name="Ayojna", tint="peach", tag=["AI that decides where", "every byte of storage lives"], pill="HACKFEST '26 · 2nd · team",
         stat=("68.1%", "cheaper", "100% SLA kept"), tech=["Python", "scikit-learn", "FastAPI", "MinIO"]),
    dict(slug="memora", name="Memora", tint="lav", tag=["A knowledge graph of", "how a person grows"], pill="Memoryverse Hackathon",
         stat=("live", "demo!", "on Render"), tech=["FastAPI", "ChromaDB", "NetworkX", "Groq"]),
    dict(slug="neetiai", name="NeetiAi", tint="rose", tag=["AI money buddy for", "Indian students"], pill="currently building",
         stat=("0.946", "F1", "expense model"), tech=["Next.js", "FastAPI", "XGBoost", "DistilBERT"]),
    dict(slug="ayurvidya", name="Ayurvidya", tint="mint", tag=["A grounded AI tutor for", "the Sushruta Samhita"], pill="RAG · knowledge graph",
         stat=("0.83", "Recall@5", "single-verse"), tech=["BM25", "ChromaDB", "Gemini", "Ollama"]),
    dict(slug="mini-rdbms", name="Mini RDBMS", tint="sky", tag=["A database engine,", "from scratch"], pill="team project · systems",
         stat=("0", "deps", "stdlib only"), tech=["Python", "B+ trees", "WAL", "deadlock detection"]),
    dict(slug="veritasai", name="VeritasAI", tint="lav", tag=["Camera or generated?", "A portrait classifier"], pill="portrait pilot",
         stat=("84.9%", "accuracy", "1,934 portraits"), tech=["PyTorch", "EfficientNet-B0", "Django"]),
    dict(slug="wildfire", name="Wildfire", tint="peach", tag=["Will the fire reach you?", "Survival analysis says…"], pill="WiDS Datathon '26 · team",
         stat=("0.969", "private", "leaderboard"), tech=["GBSA", "LightGBM", "calibration"]),
    dict(slug="kubecast", name="KubeCast", tint="mint", tag=["Can we scale pods before", "the traffic spike hits?"], pill="predictive autoscaling",
         stat=("25", "apps", "Azure 2019"), tech=["Kubernetes", "LightGBM", "Docker"]),
    dict(slug="forecastrophe", name="Forecastrophe", tint="sky", tag=["What if the Bay of Bengal", "got a little warmer?"], pill="Yugaantar DevForge ’26 · team",
         stat=("0.13s", "10 days", "on CPU"), tech=["Python", "weather modelling", "offline"]),
]


def card(p, i):
    W, H = 860, 430
    bg = BG[p["tint"]]
    chips, x = "", 40
    for t in p["tech"]:
        w = measure("nu", t, 18, 800) + 30
        chips += f'<g><rect x="{x}" y="358" width="{w:.0f}" height="38" rx="19" fill="{PAPER}" stroke="{INK}" stroke-width="2.5"/><text x="{x + w/2:.0f}" y="383" text-anchor="middle" class="nu" font-size="18" font-weight="800" fill="{INK}">{esc(t)}</text></g>'
        x += w + 10
    big, small, note = p["stat"]
    rot = [-8, 7, -6, 9, -7, 6, -9, 8][i % 8]
    return finish(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(p['name'])}: {esc(' '.join(p['tag']))}">
<style>
@keyframes bob{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-6px)}}}}
@keyframes wig{{0%,100%{{transform:rotate({rot}deg)}}50%{{transform:rotate({rot + (4 if rot < 0 else -4)}deg)}}}}
.pic{{animation:bob 4.5s ease-in-out infinite;transform-box:fill-box}}
.st{{animation:wig 3.2s ease-in-out infinite;transform-origin:742px 82px}}
@media (prefers-reduced-motion:reduce){{.pic,.st{{animation:none}}}}
</style>
<rect x="14" y="14" width="{W-24}" height="{H-24}" rx="40" fill="{INK}"/>
<rect x="4" y="4" width="{W-24}" height="{H-24}" rx="40" fill="{bg}" stroke="{INK}" stroke-width="3.5"/>
<g><rect x="40" y="38" width="{measure('nu', p['pill'], 17, 800) + 32:.0f}" height="36" rx="18" fill="{PAPER}" stroke="{INK}" stroke-width="2.5"/>
<text x="{40 + (measure('nu', p['pill'], 17, 800) + 32)/2:.0f}" y="62" text-anchor="middle" class="nu" font-size="17" font-weight="800" fill="{INK}">{esc(p['pill'])}</text></g>
<text x="38" y="158" class="fr" font-size="{50 if len(p['name']) > 12 else 72 if len(p['name']) < 10 else 62}" font-weight="800" fill="{INK}">{esc(p['name'])}</text>
<text x="40" y="214" class="nu" font-size="25" font-weight="600" fill="{INK}">{esc(p['tag'][0])}</text>
<text x="40" y="248" class="nu" font-size="25" font-weight="600" fill="{INK}">{esc(p['tag'][1])}</text>
<g opacity=".75"><text x="40" y="318" class="cv" font-size="30" fill="{INK}">peek inside</text><path d="M172 309c14 2 28 0 42-4m0 0-10-6m10 6-8 9" fill="none" stroke="{INK}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></g>
{chips}
<g class="pic"><rect x="470" y="112" width="350" height="236" rx="26" fill="{PAPER}" stroke="{INK}" stroke-width="3"/>
<g transform="translate(490 128) scale(1.0)"><svg viewBox="0 0 320 220" width="310" height="205" overflow="visible">{doodle(p['slug'])}</svg></g></g>
<g class="st"><circle cx="742" cy="82" r="64" fill="{C['butter'] if p['tint'] != 'butter' else C['peach']}" stroke="{INK}" stroke-width="3"/>
<text x="742" y="{80 if len(big) < 5 else 78}" text-anchor="middle" class="fr" font-size="{34 if len(big) < 5 else 28}" font-weight="800" fill="{INK}">{esc(big)}</text>
<text x="742" y="104" text-anchor="middle" class="cv" font-size="23" fill="{INK}">{esc(small)}</text>
<text x="742" y="124" text-anchor="middle" class="cv" font-size="15" fill="{INK}">{esc(note)}</text></g>
</svg>""")


# ── Banner ────────────────────────────────────────────────────────────────
def banner(dark: bool):
    W, H = 1280, 420
    bg = "#120E1C" if dark else "#FFF8EE"
    ink = "#F4EEFB" if dark else INK
    sub = "#CBBFDB" if dark else "#5E5370"
    blob_op = ".55" if dark else ".8"
    lines = [
        "from “is this possible?” to “okay, make it work.”",
        "RAG · knowledge graphs · edge AI · data science",
        "building · breaking · learning · repeat.",
    ]
    rot = "".join(
        f'<text x="80" y="318" class="nu rot r{i}" font-size="27" font-weight="700" fill="{sub}">{esc(t)}</text>' for i, t in enumerate(lines)
    )
    d = f'fill="none" stroke="{ink}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"'
    df = d.replace('fill="none" ', "")
    return finish(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Heyy! I'm Bhoomi: CS (AI) at KLE Tech, Hubballi">
<style>
@keyframes drift1{{0%,100%{{transform:translate(0,0)}}50%{{transform:translate(40px,22px)}}}}
@keyframes drift2{{0%,100%{{transform:translate(0,0)}}50%{{transform:translate(-36px,-18px)}}}}
@keyframes bob{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-9px)}}}}
@keyframes draw{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}
@keyframes cycle{{0%,2%{{opacity:0;transform:translateY(10px)}}6%,30%{{opacity:1;transform:none}}34%,100%{{opacity:0;transform:translateY(-10px)}}}}
@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}
@keyframes fly{{0%{{offset-distance:0%}}100%{{offset-distance:100%}}}}
.b1{{animation:drift1 11s ease-in-out infinite}}.b2{{animation:drift2 13s ease-in-out infinite}}.b3{{animation:drift1 15s ease-in-out infinite reverse}}
.bob{{animation:bob 4s ease-in-out infinite}}.bob2{{animation:bob 5s ease-in-out -1.5s infinite}}.bob3{{animation:bob 4.6s ease-in-out -3s infinite}}
.ul{{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 1.4s .4s cubic-bezier(.65,0,.35,1) forwards}}
.rot{{opacity:0;animation:cycle 9s infinite}}.r1{{animation-delay:3s}}.r2{{animation-delay:6s}}
.cur{{animation:blink 1s steps(1) infinite}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.rot{{opacity:0}}.r0{{opacity:1}}.ul{{stroke-dashoffset:0}}}}
</style>
<defs><filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="38"/></filter>
<clipPath id="card"><rect width="{W}" height="{H}" rx="34"/></clipPath></defs>
<g clip-path="url(#card)">
<rect width="{W}" height="{H}" fill="{bg}"/>
<g filter="url(#soft)" opacity="{blob_op}"><circle class="b1" cx="150" cy="60" r="150" fill="{C['violet']}"/><circle class="b2" cx="1120" cy="380" r="170" fill="{C['blue']}"/><circle class="b3" cx="880" cy="40" r="120" fill="{C['rose']}"/><circle class="b2" cx="560" cy="430" r="120" fill="{C['peach']}"/></g>

<text x="84" y="112" class="cv" font-size="44" fill="{sub}" transform="rotate(-4 84 112)">heyy! i'm</text>
<text x="74" y="236" class="fr" font-size="150" font-weight="800" fill="{ink}">Bhoomi</text>
<path class="ul" pathLength="1" d="M84 262 C 170 236, 250 284, 350 256 S 520 236, 610 258" fill="none" stroke="{C['peach']}" stroke-width="13" stroke-linecap="round"/>
{rot}
<g transform="translate(80 352)"><rect width="250" height="38" rx="19" fill="none" stroke="{sub}" stroke-width="2"/><text x="125" y="25" text-anchor="middle" class="nu" font-size="17" font-weight="800" fill="{sub}">CS (AI) · KLE Tech · Hubballi</text></g>
<g transform="translate(346 352)"><rect width="196" height="38" rx="19" fill="{C['violet']}"/><text x="98" y="25" text-anchor="middle" class="nu" font-size="17" font-weight="800" fill="#FFFFFF">AI / ML · full-stack</text></g>

<!-- right: a doodled desk -->
<g transform="translate(760 70)"><g class="bob">
  <rect x="0" y="0" width="300" height="196" rx="20" fill="{'#1F1830' if dark else PAPER}" {df}/>
  <path d="M0 40h300" {d}/>
  {''.join(f'<rect x="{12+k*31}" y="12" width="26" height="18" rx="6" fill="{[C["lav"],C["peach"],C["mint"],C["butter"],C["sky"],C["rose"]][k%6]}" {df} stroke-width="2"/>' for k in range(9))}
  <text x="24" y="86" class="cv" font-size="27" fill="{ink}">&gt; python train.py</text>
  <text x="24" y="122" class="cv" font-size="27" fill="{ink}">epoch 7/20 ... ok?</text>
  <text x="24" y="158" class="cv" font-size="27" fill="{ink}">&gt;</text><rect class="cur" x="44" y="138" width="10" height="24" rx="2" fill="{ink}"/>
  <text x="196" y="232" class="cv" font-size="28" fill="{sub}">1:07 AM, 9 tabs</text>
  <path d="M190 222c-14-2-26-10-30-24m0 0-4 10m4-10 9 6" {d}/>
</g></g>
<g transform="translate(1110 60) rotate(10)"><g class="bob2"><path d="M36 64c0-10-14-16-14-32a20 20 0 0 1 40 0c0 16-14 22-14 32z" fill="{C['butter']}" {df}/><path d="M34 72h16M36 80h12M8 20l-6-4M76 20l6-4M42 2V-6" {d}/></g></g>
<g transform="translate(1150 230) rotate(18)"><g class="bob3"><path d="M10 70 L56 14 L70 26 L24 82 L6 88 Z" fill="{C['mint']}" {df}/><path d="M48 24l14 12M10 70l14 12" {d}/></g></g>
<g transform="translate(590 340)"><g class="bob2"><circle cx="20" cy="20" r="13" fill="{C['lav']}" {df}/><circle cx="74" cy="8" r="9" fill="{C['peach']}" {df}/><circle cx="62" cy="52" r="11" fill="{C['mint']}" {df}/><path d="M32 16l34-6M30 28l22 18M72 18l-6 22" {d} stroke-width="2.4" stroke-dasharray="4 5"/></g></g>
<g transform="translate(1180 330)"><g class="bob"><path d="M46 8a28 28 0 1 0 16 40A24 24 0 0 1 46 8z" fill="{C['butter']}" {df}/></g></g>
<g transform="translate(620 62) rotate(-14)"><g class="bob3"><path d="M8 50 L92 12 L60 86 L46 58 Z" fill="{C['sky']}" {df}/><path d="M46 58 L92 12M8 50 L46 58" {d}/><path d="M40 92c-30 18-70 10-92-12" {d} stroke-dasharray="4 9"/></g></g>
</g>
</svg>""")


def now_card():
    W, H = 640, 470
    items = [
        ("building", "KubeCast & cloud systems", C["rose"]),
        ("researching", "how to trace claims in papers", C["lav"]),
        ("writing", "The Realistic Fantasy (since 2021)", C["butter"]),
        ("off-screen", "sketching, cooking & spirituality", C["mint"]),
        ("usually", "far too many tabs open at 1 AM", C["sky"]),
    ]
    rows = "".join(
        f'<g transform="translate(40 {120 + k*62})"><rect width="18" height="18" rx="9" y="-15" fill="{c}" stroke="{INK}" stroke-width="2.5"/><text x="32" y="0" class="cv" font-size="27" fill="#6F6479">{esc(a)}</text><text x="168" y="0" class="nu" font-size="21" font-weight="700" fill="{INK}">{esc(b)}</text></g>'
        for k, (a, b, c) in enumerate(items)
    )
    return finish(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="On my desk right now: KubeCast, PaperTrace, blogging, sketching and cooking">
<style>@keyframes wig{{0%,100%{{transform:rotate(-2deg)}}50%{{transform:rotate(1deg)}}}}.n{{animation:wig 6s ease-in-out infinite;transform-origin:320px 40px}}@media (prefers-reduced-motion:reduce){{.n{{animation:none}}}}</style>
<g class="n"><rect x="18" y="26" width="{W-40}" height="{H-46}" rx="10" fill="{INK}"/><rect x="8" y="16" width="{W-40}" height="{H-46}" rx="10" fill="{BG['butter']}" stroke="{INK}" stroke-width="3"/>
<rect x="{W/2-70}" y="2" width="120" height="30" rx="5" fill="{C['peach']}" opacity=".85" transform="rotate(-3 {W/2} 16)"/>
<text x="40" y="78" class="fr" font-size="38" font-weight="800" fill="{INK}">on my desk right now</text>
{rows}</g></svg>""")


def divider(color_a, color_b, name):
    W, H = 1200, 36
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="presentation">
<style>@keyframes flow{{to{{stroke-dashoffset:-96}}}}.w{{animation:flow 3s linear infinite}}@media (prefers-reduced-motion:reduce){{.w{{animation:none}}}}</style>
<defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="{color_a}"/><stop offset="1" stop-color="{color_b}"/></linearGradient></defs>
<path class="w" d="M0 18 {' '.join(f'Q {i*48+24} {6 if i%2==0 else 30} {i*48+48} 18' for i in range(25))}" fill="none" stroke="url(#g)" stroke-width="5" stroke-linecap="round" stroke-dasharray="40 8"/>
</svg>"""


if __name__ == "__main__":
    (OUT / "banner-dark.svg").write_text(banner(True))
    (OUT / "banner-light.svg").write_text(banner(False))
    for i, p in enumerate(PROJECTS):
        (OUT / "cards" / f"{p['slug']}.svg").write_text(card(p, i))
    (OUT / "now.svg").write_text(now_card())
    (OUT / "divider.svg").write_text(divider(C["violet"], C["blue"], "divider"))
    for f in sorted(OUT.rglob("*.svg")):
        print(f"{f.relative_to(OUT)}: {f.stat().st_size/1024:.1f} KB")
