"""Builds the animated SVG sections of the GitHub profile README.

Every section is written twice (assets/<name>-dark.svg and -light.svg) and the
README picks one with <picture>, so it follows the viewer's GitHub theme.
Pure SVG + CSS animation: GitHub renders it with no hosting.

Run locally:   python scripts/build_profile.py
In CI:         same command, GITHUB_TOKEN in the environment (see workflow).
"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import random
import re
import subprocess
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
ICONS = Path(__file__).resolve().parent / "icons"
CACHE = Path(__file__).resolve().parent / "cache"
LOGIN = "NaveenKumar101610"
W = 840
FONT = "ui-monospace,SFMono-Regular,'JetBrains Mono','Cascadia Code',Consolas,'Liberation Mono',Menlo,monospace"

THEMES = {
    "dark": dict(bg="#0d1117", panel="#0f141b", bar="#161b22", border="#30363d", txt="#e6edf3",
                 mut="#7d8590", acc="#39c5cf", acc2="#d2a8ff", warn="#e3b341", ok="#3fb950",
                 hash="#e3b341", l=["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"],
                 tile="#11171f", ink="#e6edf3"),
    "light": dict(bg="#ffffff", panel="#ffffff", bar="#f6f8fa", border="#d0d7de", txt="#1f2328",
                  mut="#656d76", acc="#1b7c83", acc2="#8250df", warn="#9a6700", ok="#1a7f37",
                  hash="#9a6700", l=["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
                  tile="#f6f8fa", ink="#1f2328"),
}

# ----------------------------------------------------------------- content --
NAME = "NAVEEN KUMAR"
WHOAMI = "M Naveen Kumar · software engineer"
FOCUS = "Android · Python · AI agents · computer vision"
CHIPS = [("●", "open to freelance + collabs", "ok"), ("◆", "Bengaluru, India", "acc"),
         ("⚡", "ships with AI agents + tests", "warn")]

GITLOG = [  # (type, scope, message) newest first, all true, no employer names
    ("feat", "agents", "phone app + FastAPI agent that drives my laptop terminals"),
    ("test", "agents", "2,330 tests green on that agent + app"),
    ("feat", "android", "breathing-exercise app used daily by a yoga centre's teachers"),
    ("feat", "cv", "camera-only gait analysis: pose tracking from one phone video"),
    ("feat", "llm", "chat assistant that answers only from a business's own pages"),
    ("feat", "ml", "action recognition that splits videos at every action change"),
    ("feat", "ai", "multilingual farmer chatbot on Gemini, with WhatsApp + voice"),
    ("feat", "cv", "distracted + drowsy driver detection from dashcam frames"),
    ("chore", "", "build with AI coding agents daily: tests first, review always"),
    ("init", "", "hello, world"),
]

STACK = [  # (icon file, label, brand colour or None = theme ink)
    ("python", "Python", "#3776AB"), ("kotlin", "Kotlin", "#7F52FF"), ("android", "Android", "#3DDC84"),
    ("fastapi", "FastAPI", "#009688"), ("typescript", "TypeScript", "#3178C6"), ("react", "React", "#61DAFB"),
    ("nextdotjs", "Next.js", None), ("pytorch", "PyTorch", "#EE4C2C"), ("tensorflow", "TensorFlow", "#FF6F00"),
    ("opencv", "OpenCV", "#5C3EE8"), ("streamlit", "Streamlit", "#FF4B4B"), ("docker", "Docker", "#2496ED"),
    ("linux", "Linux", None), ("git", "Git", "#F05032"), ("cloudflare", "Cloudflare", "#F38020"),
    ("claude", "Claude", "#D97757"), ("googlegemini", "Gemini", "#8E75B2"), ("githubactions", "Actions", "#2088FF"),
]

PROJECTS = [  # repo, title, two description lines, chips
    ("Action-Recognition-Video-Splitter", "action-recognition",
     ["Streamlit app that detects 30 actions in a video", "and cuts it into clips at every change."],
     ["ResNet", "CNN-LSTM", "OpenCV", "Streamlit"]),
    ("Agri-Chat-Bot", "agri-chat-bot",
     ["Farmer assistant on Google Gemini: chat, voice,", "WhatsApp, weather and regional schemes."],
     ["Gemini", "WhatsApp", "Voice", "Multilingual"]),
    ("DriverStateDetction_And_DrosinessDetection", "driver-state-detection",
     ["Spots distracted driving and drowsiness (yawns,", "closed eyes) from dashboard camera images."],
     ["CNN", "Landmarks", "OpenCV", "Python"]),
    ("Payment-Phishing-URL-Detection", "phishing-url-detection",
     ["Classifies payment links as safe or phishing", "from URL, HTTPS and domain features."],
     ["scikit-learn", "Features", "Python", "Security"]),
]

FONT5x7 = {
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    " ": ["00000"] * 7,
}


# ----------------------------------------------------------------- helpers --
def svg_open(w: int, h: int, t: dict, extra_css: str = "", title: str = "") -> str:
    css = f"""
text{{font-family:{FONT}}}
.txt{{fill:{t['txt']}}}.mut{{fill:{t['mut']}}}.acc{{fill:{t['acc']}}}.acc2{{fill:{t['acc2']}}}
.ok{{fill:{t['ok']}}}.warn{{fill:{t['warn']}}}.hash{{fill:{t['hash']}}}
.in{{animation:fadeUp .6s cubic-bezier(.2,.7,.2,1) both}}
@keyframes fadeUp{{from{{opacity:0;transform:translateY(6px)}}to{{opacity:1;transform:none}}}}
@keyframes pop{{0%{{opacity:0;transform:scale(.2)}}70%{{opacity:1;transform:scale(1.15)}}100%{{opacity:1;transform:scale(1)}}}}
@keyframes blink{{50%{{opacity:0}}}}
@keyframes draw{{from{{stroke-dashoffset:var(--len)}}to{{stroke-dashoffset:0}}}}
.caret{{animation:blink 1s steps(1) infinite}}
{extra_css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
"""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(title)}"><title>{escape(title)}</title><style>{css}</style>')


def window(w: int, h: int, t: dict, title: str) -> str:
    return (f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12" fill="{t["panel"]}" stroke="{t["border"]}"/>'
            f'<path d="M1 13a12 12 0 0 1 12-12h{w-26}a12 12 0 0 1 12 12v23H1z" fill="{t["bar"]}"/>'
            f'<line x1="1" y1="36" x2="{w-1}" y2="36" stroke="{t["border"]}"/>'
            f'<circle cx="22" cy="18.5" r="6" fill="#ff5f57"/><circle cx="42" cy="18.5" r="6" fill="#febc2e"/>'
            f'<circle cx="62" cy="18.5" r="6" fill="#28c840"/>'
            f'<text x="{w/2}" y="23" text-anchor="middle" font-size="12" class="mut">{escape(title)}</text>')


def typed(x: float, y: float, text: str, t: dict, start: float, cls: str = "txt", size: int = 15,
          cps: float = 38, caret: bool = False) -> str:
    """Text revealed letter by letter by sliding a panel-coloured cover off it."""
    cw = size * 0.6
    n = len(text)
    width = n * cw + 4
    dur = n / cps
    uid = f"ty{abs(hash((x, y, text))) % 10**6}"
    caret_svg = ""
    if caret:
        caret_svg = (f'<g style="transform:translateX({n*cw:.1f}px);animation:{uid}c {dur:.2f}s steps({n}) {start:.2f}s both">'
                     f'<rect class="caret" x="{x-1}" y="{y-size+2}" width="{cw:.1f}" height="{size+2}" '
                     f'fill="{t["acc"]}" opacity=".85"/></g>')
    return (f'<style>@keyframes {uid}{{from{{transform:translateX(0)}}to{{transform:translateX({width:.1f}px)}}}}'
            f'@keyframes {uid}c{{from{{transform:translateX(0)}}to{{transform:translateX({n*cw:.1f}px)}}}}</style>'
            f'<text x="{x}" y="{y}" font-size="{size}" class="{cls}" xml:space="preserve">{escape(text)}</text>'
            f'<rect x="{x-1}" y="{y-size-2}" width="{width+2:.1f}" height="{size+8}" fill="{t["panel"]}" '
            f'style="transform:translateX({width:.1f}px);animation:{uid} {dur:.2f}s steps({n}) {start:.2f}s both"/>{caret_svg}')


def prompt(x: float, y: float, cmd: str, t: dict, start: float = 0.1) -> str:
    return (f'<text x="{x}" y="{y}" font-size="13" class="ok in" style="animation-delay:{start}s">➜</text>'
            f'<text x="{x+18}" y="{y}" font-size="13" class="acc in" style="animation-delay:{start}s">~</text>'
            + typed(x + 34, y, cmd, t, start + 0.15, "txt", 13, cps=45))


def gh_token() -> str | None:
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok:
        return tok
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None


def contributions() -> list[dict]:
    """Last year of contribution days, cached so a failed fetch keeps the last good data."""
    CACHE.mkdir(exist_ok=True)
    cache = CACHE / "contributions.json"
    q = ('query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{'
         'weeks{contributionDays{date contributionCount contributionLevel}}}}}}')
    tok = gh_token()
    if tok:
        try:
            req = urllib.request.Request("https://api.github.com/graphql",
                                         data=json.dumps({"query": q, "variables": {"l": LOGIN}}).encode(),
                                         headers={"Authorization": f"bearer {tok}", "User-Agent": "profile-builder"})
            data = json.load(urllib.request.urlopen(req, timeout=30))
            weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
            days = [d for w in weeks for d in w["contributionDays"]]
            cache.write_text(json.dumps(days))
            return days
        except Exception as e:  # noqa: BLE001
            print("contribution fetch failed, using cache:", e)
    return json.loads(cache.read_text()) if cache.exists() else []


def avatar_pixels(n: int) -> list[tuple[int, int, str]]:
    from PIL import Image
    CACHE.mkdir(exist_ok=True)
    path = CACHE / "avatar.jpg"
    try:
        url = f"https://avatars.githubusercontent.com/{LOGIN}?s=256"
        path.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "x"}),
                                                timeout=30).read())
    except Exception as e:  # noqa: BLE001
        print("avatar fetch failed, using cache:", e)
    img = Image.open(path).convert("RGB")
    # crop inside the round frame so no black corners are sampled
    s = img.width
    m = int(s * 0.06)
    img = img.crop((m, m, s - m, s - m)).resize((n, n), Image.Resampling.BOX)
    out = []
    c = (n - 1) / 2
    for y in range(n):
        for x in range(n):
            if (x - c) ** 2 + (y - c) ** 2 > (n / 2 - 0.2) ** 2:
                continue
            r, g, b = img.getpixel((x, y))
            out.append((x, y, f"#{r:02x}{g:02x}{b:02x}"))
    return out


# ---------------------------------------------------------------- sections --
def hero(t: dict) -> str:
    h = 350
    rnd = random.Random(7)
    css = (".sq{transform-box:fill-box;transform-origin:center;animation:pop .45s cubic-bezier(.3,.8,.3,1.3) both}"
           ".px{transform-box:fill-box;animation:fly 1s cubic-bezier(.2,.8,.2,1) both}"
           "@keyframes fly{from{opacity:0;transform:translate(var(--dx),var(--dy)) scale(.3)}to{opacity:1;transform:none}}"
           "@keyframes scan{0%{transform:translateY(0);opacity:0}10%{opacity:.55}90%{opacity:.55}100%{transform:translateY(150px);opacity:0}}"
           "@keyframes glow{0%,100%{opacity:1}50%{opacity:.55}}"
           ".lit{animation:pop .45s cubic-bezier(.3,.8,.3,1.3) both,glow 3.2s ease-in-out infinite}")
    o = [svg_open(W, h, t, css, "Naveen Kumar: software engineer"), window(W, h, t, "naveen@github: ~/profile — zsh")]

    # contribution grid that spells the name
    cols_name = len(NAME) * 6 - 1
    step, sq = 10.5, 8.6
    cols, rows = 75, 9
    gx = (W - cols * step) / 2 + (step - sq) / 2
    gy = 56
    c0 = (cols - cols_name) // 2
    lit = set()
    for i, ch in enumerate(NAME):
        for r, line in enumerate(FONT5x7[ch]):
            for k, bit in enumerate(line):
                if bit == "1":
                    lit.add((c0 + i * 6 + k, r + 1))
    o.append(f'<text x="{gx:.1f}" y="{gy-7}" font-size="10.5" class="mut in" style="animation-delay:.1s">'
             f'$ git log --author="naveen" --graph=contributions | render --font 5x7</text>')
    for c in range(cols):
        for r in range(rows):
            x, y = gx + c * step, gy + r * step
            if (c, r) in lit:
                lv = rnd.choice([3, 4, 4, 4, 4])
                d = 0.9 + c * 0.028 + rnd.random() * 0.12
                o.append(f'<rect class="lit" x="{x:.1f}" y="{y:.1f}" width="{sq}" height="{sq}" rx="2" '
                         f'fill="{t["l"][lv]}" style="animation-delay:{d:.2f}s,{d+1.2+c*0.02:.2f}s"/>')
            else:
                lv = rnd.choices([0, 1], [0.93, 0.07])[0]
                d = c * 0.008 + r * 0.02
                o.append(f'<rect class="sq" x="{x:.1f}" y="{y:.1f}" width="{sq}" height="{sq}" rx="2" '
                         f'fill="{t["l"][lv]}" style="animation-delay:{d:.2f}s"/>')

    # pixel avatar
    n, ps = 26, 5.6
    ax, ay = 34, 170
    o.append(f'<circle cx="{ax+n*ps/2}" cy="{ay+n*ps/2}" r="{n*ps/2+5}" fill="none" stroke="{t["acc"]}" '
             f'stroke-width="1.5" stroke-dasharray="{3.1416*(n*ps+10):.0f}" '
             f'style="--len:{3.1416*(n*ps+10):.0f};animation:draw 1.4s ease 2.6s both" opacity=".8"/>')
    buckets = [(rnd.uniform(-70, 70), rnd.uniform(-60, 60), rnd.uniform(1.4, 2.6)) for _ in range(24)]
    o.append("<style>" + "".join(
        f".b{i}{{--dx:{dx:.0f}px;--dy:{dy:.0f}px;animation-delay:{d:.2f}s}}" for i, (dx, dy, d) in enumerate(buckets))
             + "</style><g>")
    for x, y, col in avatar_pixels(n):
        o.append(f'<rect class="px b{rnd.randrange(24)}" x="{ax+x*ps:.1f}" y="{ay+y*ps:.1f}" '
                 f'width="{ps-0.6:.1f}" height="{ps-0.6:.1f}" rx="1" fill="{col}"/>')
    o.append(f'</g><clipPath id="av"><circle cx="{ax+n*ps/2}" cy="{ay+n*ps/2}" r="{n*ps/2}"/></clipPath>'
             f'<rect clip-path="url(#av)" x="{ax}" y="{ay-6}" width="{n*ps}" height="3" fill="{t["acc"]}" '
             f'style="animation:scan 3.5s ease-in-out 3.6s infinite"/>')

    # terminal text
    tx = 225
    o.append(prompt(tx, 190, "whoami", t, 2.0))
    o.append(typed(tx, 214, WHOAMI, t, 2.6, "txt", 17, cps=40))
    o.append(prompt(tx, 246, "cat focus.txt", t, 3.6))
    o.append(typed(tx, 270, FOCUS, t, 4.2, "acc", 15, cps=45))
    # chips
    cx = tx
    for i, (glyph, label, cls) in enumerate(CHIPS):
        wch = len(label) * 6.6 + 34
        d = 5.4 + i * 0.25
        o.append(f'<g class="in" style="animation-delay:{d:.2f}s">'
                 f'<rect x="{cx}" y="290" width="{wch:.0f}" height="26" rx="13" fill="{t["bar"]}" stroke="{t["border"]}"/>'
                 f'<text x="{cx+12}" y="307" font-size="11" class="{cls}">{glyph}</text>'
                 f'<text x="{cx+26}" y="307" font-size="11" class="txt">{escape(label)}</text></g>')
        cx += wch + 10
    o.append(f'<text x="{tx}" y="336" font-size="13" class="ok in" style="animation-delay:6.3s">➜</text>'
             f'<text x="{tx+18}" y="336" font-size="13" class="acc in" style="animation-delay:6.3s">~</text>'
             f'<rect class="caret" x="{tx+34}" y="325" width="8" height="14" fill="{t["acc"]}" '
             f'style="animation:fadeUp .3s 6.3s both,blink 1s steps(1) 6.6s infinite"/>')
    o.append("</svg>")
    return "".join(o)


def about(t: dict) -> str:
    rowh = 27
    h = 70 + len(GITLOG) * rowh + 14
    o = [svg_open(W, h, t, "", "About: git log"), window(W, h, t, "about-me — git log")]
    o.append(prompt(24, 62, "git log --graph --oneline about-me", t, 0.1))
    rnd = random.Random(3)
    x0, y0 = 34, 92
    total = (len(GITLOG) - 1) * rowh
    o.append(f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0+total}" stroke="{t["acc"]}" stroke-width="2" '
             f'stroke-dasharray="{total}" style="--len:{total};animation:draw {len(GITLOG)*0.32:.1f}s linear 1.4s both"/>')
    colors = {"feat": "ok", "test": "acc2", "chore": "warn", "init": "acc"}
    for i, (typ, scope, msg) in enumerate(GITLOG):
        y = y0 + i * rowh
        d = 1.4 + i * 0.32
        hsh = "".join(rnd.choice("0123456789abcdef") for _ in range(7))
        o.append(f'<g class="in" style="animation-delay:{d:.2f}s">'
                 f'<circle cx="{x0}" cy="{y}" r="5.5" fill="{t["panel"]}" stroke="{t["acc"]}" stroke-width="2"/>'
                 f'<text x="{x0+18}" y="{y+4.5}" font-size="13" class="hash">{hsh}</text>')
        x = x0 + 18 + 7 * 7.8 + 10
        if i == 0:
            o.append(f'<text x="{x}" y="{y+4.5}" font-size="13" xml:space="preserve"><tspan class="warn">(</tspan>'
                     f'<tspan class="acc">HEAD</tspan><tspan class="warn"> → </tspan><tspan class="ok">main</tspan>'
                     f'<tspan class="warn">)</tspan></text>')
            x += 15 * 7.8 + 8
        label = typ + (f"({scope})" if scope else "") + ":"
        o.append(f'<text x="{x:.1f}" y="{y+4.5}" font-size="13" xml:space="preserve">'
                 f'<tspan class="{colors[typ]}">{escape(label)}</tspan><tspan class="txt"> {escape(msg)}</tspan></text></g>')
    o.append("</svg>")
    return "".join(o)


def stack(t: dict) -> str:
    per_row, tw, gap = 9, 80, 9.5
    rows = (len(STACK) + per_row - 1) // per_row
    h = 78 + rows * (tw + gap) + 8
    css = (".tile{transform-box:fill-box;transform-origin:center;animation:pop .55s cubic-bezier(.3,.8,.3,1.25) both}")
    o = [svg_open(W, h, t, css, "Tech stack"), window(W, h, t, "stack — ls")]
    o.append(prompt(24, 62, "ls ~/stack --icons", t, 0.1))
    x0 = (W - (per_row * tw + (per_row - 1) * gap)) / 2
    for i, (slug, label, col) in enumerate(STACK):
        r, c = divmod(i, per_row)
        x, y = x0 + c * (tw + gap), 80 + r * (tw + gap)
        path = re.search(r'<path d="([^"]+)"', (ICONS / f"{slug}.svg").read_text()).group(1)
        fill = col or t["ink"]
        d = 0.9 + (r + c) * 0.08
        o.append(f'<g class="tile" style="animation-delay:{d:.2f}s">'
                 f'<rect x="{x:.1f}" y="{y}" width="{tw}" height="{tw}" rx="12" fill="{t["tile"]}" stroke="{t["border"]}"/>'
                 f'<rect x="{x+12:.1f}" y="{y+tw-3}" width="{tw-24}" height="2" rx="1" fill="{fill}" opacity=".7"/>'
                 f'<g transform="translate({x+tw/2-15:.1f} {y+13}) scale(1.25)"><path d="{path}" fill="{fill}"/></g>'
                 f'<text x="{x+tw/2:.1f}" y="{y+64}" text-anchor="middle" font-size="10.5" class="txt">{escape(label)}</text></g>')
    o.append("</svg>")
    return "".join(o)


def project_card(t: dict, i: int, repo: str, title: str, lines: list[str], chips: list[str]) -> str:
    w, h = 410, 158
    per = 2 * (w + h)
    css = (f".edge{{stroke-dasharray:{per};--len:{per};animation:draw 1.6s ease {0.2+i*0.25:.2f}s both}}")
    o = [svg_open(w, h, t, css, f"{title} project")]
    o.append(f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12" fill="{t["panel"]}" stroke="{t["border"]}"/>'
             f'<rect class="edge" x="1" y="1" width="{w-2}" height="{h-2}" rx="12" fill="none" stroke="{t["acc"]}" stroke-width="1.5"/>')
    d = 0.5 + i * 0.25
    o.append(f'<g class="in" style="animation-delay:{d:.2f}s">'
             f'<path transform="translate(20 22)" d="M0 2a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H2a2 2 0 0 1-2-2z" fill="{t["acc"]}"/>'
             f'<text x="48" y="35" font-size="15" font-weight="700" class="txt">{escape(title)}</text>'
             f'<text x="{w-20}" y="35" text-anchor="end" font-size="12" class="mut">↗ repo</text></g>')
    for k, line in enumerate(lines):
        o.append(f'<text x="20" y="{66+k*20}" font-size="12.5" class="mut in" style="animation-delay:{d+0.2+k*0.12:.2f}s">'
                 f'{escape(line)}</text>')
    cx = 20
    for k, chip in enumerate(chips):
        cw = len(chip) * 6.6 + 18
        o.append(f'<g class="in" style="animation-delay:{d+0.5+k*0.1:.2f}s">'
                 f'<rect x="{cx:.0f}" y="116" width="{cw:.0f}" height="22" rx="11" fill="{t["bar"]}" stroke="{t["border"]}"/>'
                 f'<text x="{cx+9:.0f}" y="131" font-size="11" class="acc">{escape(chip)}</text></g>')
        cx += cw + 8
    o.append("</svg>")
    return "".join(o)


def contrib(t: dict, days: list[dict]) -> str:
    step, sq = 14.2, 11
    h = 286
    lv = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
    css = ".sq{transform-box:fill-box;transform-origin:center;animation:pop .4s cubic-bezier(.3,.8,.3,1.3) both}"
    o = [svg_open(W, h, t, css, "Contribution graph and stats"), window(W, h, t, "activity — last 365 days")]
    o.append(prompt(24, 62, "gh contributions --last-year --stats", t, 0.1))
    if not days:
        o.append(f'<text x="24" y="120" class="mut" font-size="13">no data yet</text></svg>')
        return "".join(o)
    first = dt.date.fromisoformat(days[0]["date"])
    weeks = (len(days) + first.isoweekday() % 7 + 6) // 7
    gx = (W - weeks * step) / 2 + 12
    gy = 92
    for k, dname in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        o.append(f'<text x="{gx-12}" y="{gy+k*step+9}" text-anchor="end" font-size="9.5" class="mut">{dname}</text>')
    last_month = None
    for idx, d in enumerate(days):
        day = dt.date.fromisoformat(d["date"])
        off = idx + first.isoweekday() % 7
        c, r = divmod(off, 7)
        x, y = gx + c * step, gy + r * step
        if day.day <= 7 and r == (day.isoweekday() % 7) and day.month != last_month:
            last_month = day.month
            o.append(f'<text x="{x:.1f}" y="{gy-6}" font-size="9.5" class="mut">{day.strftime("%b")}</text>')
        delay = 0.6 + c * 0.03 + r * 0.03
        o.append(f'<rect class="sq" x="{x:.1f}" y="{y:.1f}" width="{sq}" height="{sq}" rx="2.4" '
                 f'fill="{t["l"][lv.get(d["contributionLevel"], 0)]}" style="animation-delay:{delay:.2f}s">'
                 f'<title>{d["contributionCount"]} on {d["date"]}</title></rect>')
    # stats
    counts = [d["contributionCount"] for d in days]
    total = sum(counts)
    active = sum(1 for c in counts if c)
    best = max(days, key=lambda d: d["contributionCount"])
    longest = cur = 0
    for c in counts:
        cur = cur + 1 if c else 0
        longest = max(longest, cur)
    current = 0
    for c in reversed(counts[:-1] if counts and counts[-1] == 0 else counts):
        if not c:
            break
        current += 1
    stats = [(f"{total:,}", "contributions"), (f"{active}", "active days"), (f"{longest}d", "longest streak"),
             (f"{sum(counts[-30:])}", "last 30 days"), (f"{best['contributionCount']}", "best day")]
    sw = (W - 48) / len(stats)
    sy = gy + 7 * step + 26
    for i, (val, lab) in enumerate(stats):
        x = 24 + i * sw + sw / 2
        d = 2.6 + i * 0.15
        o.append(f'<g class="in" style="animation-delay:{d:.2f}s">'
                 f'<text x="{x:.1f}" y="{sy+18}" text-anchor="middle" font-size="22" font-weight="700" class="acc">{val}</text>'
                 f'<text x="{x:.1f}" y="{sy+36}" text-anchor="middle" font-size="11" class="mut">{lab}</text></g>')
    today = dt.date.today().isoformat()
    o.append(f'<text x="{W-20}" y="{h-12}" text-anchor="end" font-size="10" class="mut in" style="animation-delay:3.4s">'
             f'auto-refreshed daily by GitHub Actions · {today}</text>')
    o.append("</svg>")
    return "".join(o)


def footer(t: dict) -> str:
    h = 96
    o = [svg_open(W, h, t, "", "Thanks for visiting"), window(W, h, t, "exit")]
    o.append(prompt(24, 70, 'echo "thanks for scrolling, let\'s build something great"', t, 0.2))
    o.append("</svg>")
    return "".join(o)


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    days = contributions()
    for name, t in THEMES.items():
        files = {"hero": hero(t), "about": about(t), "stack": stack(t), "activity": contrib(t, days),
                 "footer": footer(t)}
        for i, p in enumerate(PROJECTS):
            files[f"project-{i+1}"] = project_card(t, i, *p)
        for key, svg in files.items():
            (ASSETS / f"{key}-{name}.svg").write_text(svg, encoding="utf-8")
    print("built", len(list(ASSETS.glob("*.svg"))), "svgs;", sum(d["contributionCount"] for d in days), "contributions")


if __name__ == "__main__":
    main()
