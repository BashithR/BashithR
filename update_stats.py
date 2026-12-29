"""Puts fresh GitHub stats cards into readme.template.svg and writes readme.svg."""
import base64, colorsys, re, sys, time, urllib.request
from pathlib import Path

USER = "bashithr"
template = Path("readme.template.svg").read_text(encoding="utf-8")
THEME = "red" if 'data-theme="red"' in template[:200] else "purple"

# title, ring, soft accent, border, dates, points
C = {"purple": ("9745f5", "9745f5", "c084fc", "4c1a9c", "b9a3e3", "ead6ff"),
     "red": ("f53048", "f53048", "fc7685", "9c0a1d", "e39ba5", "ffd1d7")}
_, accent, soft, border, dates, point = C[THEME]

SUMMARY = "https://github-profile-summary-cards.vercel.app/api/cards/"
CARDS = {
    "stats": SUMMARY + f"stats?username={USER}&theme=midnight_purple",
    "langs": SUMMARY + f"repos-per-language?username={USER}&theme=midnight_purple",
    "hours": SUMMARY + f"productive-time?username={USER}&theme=midnight_purple&utcOffset=5.5",
    "streak": f"https://streak-stats.demolab.com/?user={USER}&background=000000&hide_border=true&disable_animations=true"
              f"&stroke={border}&ring={accent}&fire={soft}&currStreakNum=ffffff&sideNums=ffffff"
              f"&currStreakLabel={soft}&sideLabels={soft}&dates={dates}",
    "graph": f"https://github-readme-activity-graph.vercel.app/graph?username={USER}&bg_color=000000"
             f"&color={soft}&line={accent}&point={point}&area=true&hide_border=true&hide_title=true&height=360",
}

def to_red(match):
    """Turns a purple hex colour into the matching red. Other colours stay as they are."""
    value = match.group(1)
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    r, g, b = (int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))
    h, light, sat = colorsys.rgb_to_hls(r, g, b)
    if not (250 / 360 <= h <= 295 / 360 and sat > 0.25):
        return match.group(0)
    r, g, b = colorsys.hls_to_rgb(353 / 360, light, sat)
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))

# Animations don't play in a card nested inside another image, so show the finished state.
STILL = (b"<style>*{animation:none!important}"
         b".ct-line{stroke-dasharray:none!important;stroke-dashoffset:0!important}</style></svg>")

def fetch(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "readme-stats"}), timeout=60) as r:
                data = r.read()
            if b"<svg" in data[:500] and b"</svg>" in data:
                if THEME == "red":
                    text = data.decode("utf-8")
                    data = re.sub(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", to_red, text).encode("utf-8")
                data = STILL.join(data.rsplit(b"</svg>", 1))
                return "data:image/svg+xml;base64," + base64.b64encode(data).decode()
            print("Not an SVG:", url)
        except Exception as e:
            print("Failed:", url, e)
        time.sleep(10 * (attempt + 1))
    return None

out = Path("readme.svg")
old = out.read_text(encoding="utf-8") if out.exists() else ""
svg = template
if f'data-theme="{THEME}"' not in old[:200]:
    old = ""  # never reuse a card from the other colour
for name, url in CARDS.items():
    card = fetch(url)
    if card is None:  # keep yesterday's card if a service is down
        match = re.search(f'id="card-{name}" href="(data:[^"]+)"', old)
        if not match:
            sys.exit(f"No {name} card available yet, so readme.svg was left alone.")
        card = match.group(1)
    svg = svg.replace(f"__{name}__", card)
out.write_text(svg, encoding="utf-8")
print("readme.svg updated")
