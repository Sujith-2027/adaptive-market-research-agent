"""Dashboard looks (colors, fonts, layout), role profiles, and the header and CSS they produce. No dependencies."""
import colorsys
import html
import random
import re


def _L(name, mode, accent, accent2, bg, card, text, muted, border, font, radius):
    dark = mode == "dark"
    return {"name": name, "mode": mode, "accent": accent, "accent2": accent2, "bg": bg, "card": card, "text": text,
            "muted": muted, "border": border, "font": font, "radius": radius,
            "positive": "#66BB6A" if dark else "#2E7D32", "negative": "#EF5350" if dark else "#C62828"}


SANS = "Inter, DM Sans, Segoe UI, Arial, sans-serif"
# Accents avoid green and red on purpose: those two colors are reserved for gains and losses.
LOOKS = [
    _L("Executive Navy", "light", "#1F4E79", "#5B9BD5", "#F3F6FA", "#FFFFFF", "#1B2A41", "#5B6B7F", "#D5DDE8", SANS, 10),
    _L("Cobalt", "light", "#0037B0", "#1D4ED8", "#F7F9FB", "#FFFFFF", "#191C1E", "#434655", "#C4C5D7", SANS, 14),
    _L("Purple Night", "dark", "#7857FF", "#A78BFA", "#0B1020", "#171F35", "#F8FAFC", "#A8B2C5", "#293650", SANS, 14),
    _L("Midnight", "dark", "#22D3EE", "#67E8F9", "#0B1020", "#172236", "#F1F7FC", "#A8B2C5", "#293650", SANS, 14),
    _L("Sunset Ops", "light", "#D97706", "#F59E0B", "#FFF8F0", "#FFFFFF", "#3A2A20", "#7A6455", "#EBD8C9", "Trebuchet MS, Arial, sans-serif", 14),
    _L("Violet Studio", "light", "#6D28D9", "#A78BFA", "#F7F5FD", "#FFFFFF", "#241B3A", "#6B5F86", "#E0D9F2", "Verdana, Arial, sans-serif", 12),
    _L("Slate Paper", "light", "#374151", "#9CA3AF", "#F9FAFB", "#FFFFFF", "#111827", "#6B7280", "#E5E7EB", "Georgia, serif", 4),
    _L("Ocean", "light", "#0369A1", "#38BDF8", "#F0F7FB", "#FFFFFF", "#0B2A3C", "#4F6B7D", "#CFE3EF", "Tahoma, Arial, sans-serif", 16),
    _L("Berry", "light", "#A21CAF", "#E879F9", "#FDF4FF", "#FFFFFF", "#3B0A45", "#7E5A86", "#F0D5F5", SANS, 14),
    _L("Graphite", "dark", "#F5A623", "#FFC66B", "#151515", "#222222", "#EDEDED", "#A0A0A0", "#353535", "Consolas, monospace", 6),
    _L("Indigo Night", "dark", "#818CF8", "#A5B4FC", "#101827", "#1B2536", "#E5E9F5", "#9AA5C4", "#2B3650", "Trebuchet MS, Arial, sans-serif", 14),
]
_DARK = [l["name"] for l in LOOKS if l["mode"] == "dark"]
_LIGHT = [l["name"] for l in LOOKS if l["mode"] == "light"]
COLOR_WORDS = {
    "blue": ["Executive Navy", "Ocean", "Midnight"], "navy": ["Executive Navy"], "purple": ["Violet Studio", "Indigo Night"],
    "violet": ["Violet Studio"], "indigo": ["Indigo Night"], "orange": ["Sunset Ops", "Graphite"], "amber": ["Sunset Ops", "Graphite"],
    "yellow": ["Graphite"], "pink": ["Berry"], "magenta": ["Berry"], "berry": ["Berry"], "grey": ["Slate Paper"],
    "gray": ["Slate Paper"], "silver": ["Slate Paper"], "black": _DARK, "dark": _DARK, "night": _DARK, "white": _LIGHT, "light": _LIGHT,
}


DECOR_DARK = ["#8B5CF6", "#22D3EE", "#F472B6", "#FBBF24", "#60A5FA"]
DECOR_LIGHT = ["#7C3AED", "#0EA5E9", "#DB2777", "#D97706", "#4F46E5"]
_IDLIKE = {"lat", "lon", "lng", "long", "latitude", "longitude", "id", "uid", "uuid", "zip", "zipcode", "pin", "pincode",
           "postal", "phone", "mobile", "index", "code", "year", "month", "day", "hour", "minute", "sr", "sno", "serial"}


RATE_HINTS = ("speed", "rate", "ratio", "pct", "percent", "score", "rating", "temperature", "temp", "age", "average", "avg",
              "mean", "index", "density", "occupancy", "latency", "delay", "duration")


def agg_for(name):
    """Rates and scores are averaged. Amounts and counts are summed."""
    return "mean" if any(h in str(name).lower() for h in RATE_HINTS) else "sum"


def is_idlike(name):
    """Identifiers, coordinates and calendar parts are not measures, so they are never summed or averaged by default."""
    toks = [t for t in re.split(r"[^a-z0-9]+", str(name).lower()) if t]
    return any(t in _IDLIKE for t in toks) or bool(re.search(r"[a-z0-9]ID$", str(name)))


def palette_for(L):
    base = DECOR_DARK if L["mode"] == "dark" else DECOR_LIGHT
    return [L["accent"]] + [c for c in base if c.lower() != L["accent"].lower()][:4]


def random_layout(rng=None):
    rng = rng or random.SystemRandom()
    return {"chart_cols": rng.choice([2, 2, 3]), "kpi_cols": rng.choice([3, 4]), "hero": rng.random() < 0.5,
            "header": rng.choice(["banner", "plain", "underline"]), "kpi_style": rng.choice(["card", "flat", "bar"])}


def choose_look(name=None, mode=None, color=None, avoid=None, rng=None):
    rng = rng or random.SystemRandom()
    if name:
        for l in LOOKS:
            if l["name"].lower() == str(name).lower():
                return dict(l)
    pool = LOOKS
    if color and str(color).lower() in COLOR_WORDS:
        pool = [l for l in LOOKS if l["name"] in COLOR_WORDS[str(color).lower()]] or LOOKS
    if mode in ("dark", "light"):
        pool = [l for l in pool if l["mode"] == mode] or pool
    cand = [l for l in pool if l["name"] != avoid] or pool
    return dict(rng.choice(cand))


def new_look(avoid=None, rng=None, **kw):
    rng = rng or random.SystemRandom()
    look = choose_look(avoid=avoid, rng=rng, **kw)
    look["layout"] = random_layout(rng)
    return look


def default_look():
    look = dict(next(l for l in LOOKS if l["name"] == "Cobalt"))
    look["layout"] = {"chart_cols": 2, "kpi_cols": 3, "hero": False, "header": "plain", "kpi_style": "card"}
    return look


def text_on(hexcolor):
    """Black or white text, whichever reads better on this background color."""
    h = hexcolor.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return "#111111" if 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b) > 0.179 else "#FFFFFF"


def kpi_style_css(L, color=None):
    r, c = min(L["radius"], 12), color or L["accent"]
    sh = "0 2px 8px rgba(0,0,0,.12)" if L["mode"] == "light" else "0 2px 12px rgba(0,0,0,.55)"
    return {"card": f"background:{L['card']};border:1px solid {L['border']};border-top:4px solid {c};border-radius:{r}px;box-shadow:{sh};padding:12px 14px;",
            "flat": f"background:transparent;border-left:5px solid {c};padding:4px 12px;",
            "bar": f"background:{L['card']};border:1px solid {L['border']};border-left:5px solid {c};border-radius:{r}px;box-shadow:{sh};padding:12px 14px;"}[L["layout"]["kpi_style"]]


def look_css(L, scope="canvas"):
    r, s_ = min(L["radius"], 12), f".st-key-{scope}"
    pal = palette_for(L)
    per = "".join(f"{s_} .st-key-kpi_{scope}_{i} [data-testid='stMetric']{{{kpi_style_css(L, pal[i % len(pal)])}}}" for i in range(10))
    return (f"<style>{s_}{{background:{L['bg']};padding:20px;border-radius:{r + 4}px;font-family:{L['font']};}}"
            f"{s_} [data-testid='stMetric']{{{kpi_style_css(L)}}}{per}"
            f"{s_} [data-testid='stMetricLabel'] *{{color:{L['muted']} !important;}}"
            f"{s_} [data-testid='stMetricValue'] *{{color:{L['text']} !important;font-family:{L['font']};}}"
            f"{s_} [data-testid='stCaptionContainer'] *{{color:{L['muted']} !important;}}"
            f"{s_} [data-testid='stVegaLiteChart']{{background:{L['card']};border:1px solid {L['border']};border-radius:{r}px;padding:8px;}}"
            "</style>")


def mix(a, b="#FFFFFF", t=0.4):
    return _mix(a, b, t)


def header_html(L, title, subtitle, headline=""):
    e, r, kind = html.escape, min(L["radius"], 12), L["layout"]["header"]
    head = (f'<div style="font-size:26px;font-weight:800;line-height:1.2">{e(title)}</div>'
            f'<div style="opacity:.88;margin-top:4px;font-size:14px">{e(subtitle)}</div>')
    if headline:
        head += f'<div style="margin-top:10px;font-size:15px">{e(headline)}</div>'
    base = f"font-family:{L['font']};margin-bottom:16px;"
    if kind == "banner":
        fg = text_on(L["accent"])
        end = mix(L["accent"], "#000000", 0.4) if fg == "#FFFFFF" else mix(L["accent"], "#FFFFFF", 0.35)
        return f'<div style="{base}background:linear-gradient(120deg,{L["accent"]},{end});color:{fg};padding:18px 22px;border-radius:{r}px">{head}</div>'
    if kind == "underline":
        return f'<div style="{base}color:{L["text"]};padding:4px 0 12px;border-bottom:3px solid {L["accent"]}">{head}</div>'
    return f'<div style="{base}color:{L["text"]}">{head}</div>'


# ---------- who is reading: role profiles ----------
ROLES = ["CEO / Founder", "Manager / Team lead", "Analyst / Data scientist", "Marketing", "Sales", "Finance",
         "Operations", "Intern / Student", "Other"]
ROLE_PROFILES = {
    "executive": {"max_kpis": 4, "max_charts": 4, "explain": False,
                  "tone": "Plain language and short sentences. Lead with what matters for a decision. No jargon."},
    "manager": {"max_kpis": 5, "max_charts": 6, "explain": False,
                "tone": "Practical. Compare groups and point out where to act."},
    "analyst": {"max_kpis": 6, "max_charts": 8, "explain": False,
                "tone": "Precise. Mention spread, sample sizes and caveats."},
    "beginner": {"max_kpis": 4, "max_charts": 5, "explain": True,
                 "tone": "Teach as you go. Define each metric in a few words, avoid jargon, and explain how to read each chart."},
}
_ROLE_KEYS = {
    "executive": ("ceo", "founder", "executive", "owner", "director", "president", "cxo", "chief", "vp"),
    "beginner": ("intern", "student", "trainee", "beginner", "fresher", "learner"),
    "analyst": ("analyst", "scientist", "engineer", "researcher", "data"),
}


def role_kind(role):
    r = str(role or "").lower()
    for kind, keys in _ROLE_KEYS.items():
        if any(k in r for k in keys):
            return kind
    return "manager"


def role_profile(role):
    return ROLE_PROFILES[role_kind(role)]


CATEGORICAL = ["#0072B2", "#E69F00", "#56B4E9", "#CC79A7", "#F0E442", "#7C3AED", "#999999", "#8C564B"]
THEME_FAMILIES = {
    "Modern (Light)": ["Cobalt", "Ocean", "Violet Studio", "Executive Navy"],
    "Dark (Professional)": ["Purple Night", "Indigo Night", "Midnight"],
    "Minimal (Clean)": ["Slate Paper"],
    "Creative (Vibrant)": ["Berry", "Sunset Ops"],
    "Corporate (Blue)": ["Executive Navy", "Ocean"],
    "Surprise me": [l["name"] for l in LOOKS],
}
THEME_ORDER = list(THEME_FAMILIES) + ["Custom"]


def is_reserved_hue(hexcolor):
    """True for greens and reds, which are reserved for gains and losses."""
    h = hexcolor.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hue, sat, val = colorsys.rgb_to_hsv(r, g, b)
    deg = hue * 360
    return sat > 0.35 and val > 0.25 and (deg < 20 or deg > 340 or 85 < deg < 160)


def _mix(hexcolor, other="#FFFFFF", t=0.4):
    a, b = hexcolor.lstrip("#"), other.lstrip("#")
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02X}" for i in (0, 2, 4))


def look_for_theme(theme, accent="#6D28D9", mode="light", rng=None):
    """A look for a chosen theme. Families pick a random member and a random layout, so every run looks a little different."""
    rng = rng or random.SystemRandom()
    if theme == "Custom":
        look = choose_look(mode=mode, rng=rng)
        look.update({"name": "Custom", "accent": accent, "accent2": _mix(accent)})
    else:
        look = choose_look(name=rng.choice(THEME_FAMILIES.get(theme) or THEME_FAMILIES["Surprise me"]), rng=rng)
    look["layout"] = random_layout(rng)
    return look
