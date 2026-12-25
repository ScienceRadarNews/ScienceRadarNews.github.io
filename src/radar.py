# radar.py - lays out one edition of SCIENCE RADAR. Usage: python3 radar.py edition.json outfolder
# Writes: email.html (pictures as cid:attN), images.txt (the pictures in attachment order), email.txt (plain text), public.html (shareable
# copy: pictures inside, nothing personal in it), edition.pdf (the same as a magazine). Needs: pip install cairosvg. All pictures are original drawings made here.
import base64, html, json, math, os, random, re, shutil, subprocess, sys
import cairosvg
from io import BytesIO
from PIL import Image

NAVY, INK, PAPER, TEAL, AMBER, CORAL, GREY = "#0B1E3B", "#1B2A41", "#F3F6FA", "#19B9A9", "#FFB547", "#FF6B5E", "#5B6B82"
FIELDS = {  # key: (label, colour)
 "physics": ("Physics", "#5B6CFF"), "space": ("Space", "#3E7BFA"), "chemistry": ("Chemistry", "#12A594"), "materials": ("Materials", "#8E6BD8"),
 "energy": ("Energy", "#E8890C"), "computing": ("Computing and AI", "#2F6FED"), "robotics": ("Robots and making", "#C2571A"),
 "chips": ("Electronics", "#0E9F6E"), "biology": ("Life and genes", "#2E9E4F"), "medicine": ("Medicine and brain", "#E0455A"),
 "food": ("Farming and food", "#7A9A01"), "earth": ("Earth, oceans, climate", "#0891B2"), "building": ("Building and transport", "#B7791F"),
 "past": ("Our past", "#A0632B"), "math": ("Mathematics", "#6D5BD0"), "odd": ("Odd and surprising", "#D6409F")}
SURE = ["", "Early lab result", "Repeated by others", "Tested in the real world", "On sale or in daily use"]
W, H = 1200, 440


def stars(n, seed, h=H):
    r = random.Random(seed)
    return "".join(f'<circle cx="{r.randint(0, W)}" cy="{r.randint(0, h)}" r="{r.choice([1.5, 2, 3])}" fill="#fff" opacity="{r.uniform(.25, .8):.2f}"/>' for _ in range(n))


def L(pts, c, w=8, extra=""):
    return f'<polyline points="{" ".join(f"{x},{y}" for x, y in pts)}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" {extra}/>'


def C(x, y, r, f, extra=""):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" {extra}/>'


def R(x, y, w, h, f, rx=0, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{f}" {extra}/>'


def art(field):
    """One simple original scene per field, 1200 x 440."""
    w = "#FFFFFF"
    if field == "space":
        s = stars(90, 3) + C(880, 250, 120, "#F2B872") + C(840, 210, 26, "#E09A4F") + C(930, 290, 18, "#E09A4F") + '<ellipse cx="880" cy="250" rx="210" ry="38" fill="none" stroke="#FFE1B3" stroke-width="10" transform="rotate(-16 880 250)"/>' + '<g transform="rotate(35 330 220)"><path d="M330 90 q46 60 46 150 h-92 q0-90 46-150z" fill="#fff"/><path d="M284 210 l-34 56 h34z M376 210 l34 56 h-34z" fill="#FF6B5E"/>' + C(330, 180, 17, "#3E7BFA") + '<path d="M308 246 q22 80 44 0z" fill="#FFB547"/></g>'
    elif field == "physics":
        s = "".join(f'<ellipse cx="600" cy="220" rx="190" ry="64" fill="none" stroke="#fff" stroke-width="7" opacity=".85" transform="rotate({a} 600 220)"/>' for a in (0, 60, 120)) + C(600, 220, 30, AMBER) + C(790, 220, 15, CORAL) + C(505, 55, 13, TEAL) + C(505, 385, 13, w)
    elif field == "chemistry":
        s = '<path d="M520 70 h110 M545 70 v110 l-100 180 q-14 34 24 34 h212 q38 0 24-34 l-100-180 v-110" fill="none" stroke="#fff" stroke-width="11" stroke-linejoin="round"/><path d="M492 290 h166 l40 72 q8 22 -14 22 h-218 q-22 0 -14 -22z" fill="#FFB547"/>' + C(560, 250, 13, w) + C(600, 215, 9, w) + C(545, 330, 11, w, 'opacity=".7"') + L([(820, 160), (890, 120), (960, 160), (960, 240), (890, 280), (820, 240), (820, 160)], w, 8) + C(890, 120, 18, CORAL) + C(960, 240, 18, TEAL) + C(820, 240, 18, AMBER) + L([(230, 180), (300, 220), (300, 300)], w, 8) + C(230, 180, 22, TEAL) + C(300, 220, 26, CORAL) + C(300, 300, 20, w)
    elif field == "materials":
        s = ""
        for i in range(9):
            for j in range(4):
                x, y = 200 + i * 100 + (50 if j % 2 else 0), 80 + j * 92
                s += L([(x + 50 * math.cos(math.pi / 6 + k * math.pi / 3), y + 50 * math.sin(math.pi / 6 + k * math.pi / 3)) for k in range(7)], w, 6, 'opacity=".75"')
                s += C(x, y - 50, 9, AMBER if (i + j) % 3 else CORAL)
    elif field == "energy":
        s = C(250, 150, 66, AMBER) + "".join(L([(250 + 88 * math.cos(a), 150 + 88 * math.sin(a)), (250 + 118 * math.cos(a), 150 + 118 * math.sin(a))], AMBER, 9) for a in [k * math.pi / 4 for k in range(8)]) + '<path d="M640 50 l-110 190 h86 l-34 150 134-206 h-88 l40-134z" fill="#fff"/>' + L([(960, 400), (960, 190)], w, 11) + "".join(f'<path d="M960 190 q18-70 0-140 q-24 70 0 140z" fill="#fff" transform="rotate({a} 960 190)"/>' for a in (10, 130, 250)) + C(960, 190, 13, CORAL)
    elif field == "computing":
        n = [[(330, y) for y in (110, 220, 330)], [(600, y) for y in (70, 170, 270, 370)], [(870, y) for y in (150, 290)]]
        s = "".join(L([a, b], w, 3, 'opacity=".5"') for q in (0, 1) for a in n[q] for b in n[q + 1]) + "".join(C(x, y, 27, [TEAL, w, AMBER][q]) for q in range(3) for x, y in n[q])
    elif field == "robotics":
        s = R(300, 350, 230, 40, w, 8) + L([(415, 350), (470, 190), (680, 120), (790, 230)], w, 28) + C(415, 345, 26, AMBER) + C(470, 190, 26, AMBER) + C(680, 120, 26, AMBER) + L([(790, 230), (760, 280)], w, 12) + L([(790, 230), (830, 275)], w, 12) + R(752, 300, 90, 90, CORAL, 8) + '<g transform="translate(1000 300)">' + "".join(R(-13, -92, 26, 32, w, 4, f'transform="rotate({k * 45})"') for k in range(8)) + C(0, 0, 72, w) + C(0, 0, 30, FIELDS["robotics"][1]) + "</g>"
    elif field == "chips":
        s = "".join(L([(480 + i * 48, 110), (480 + i * 48, 40)], w, 9) + L([(480 + i * 48, 330), (480 + i * 48, 400)], w, 9) for i in range(6)) + "".join(L([(490, 126 + i * 48), (330 - 40 * (i % 2), 126 + i * 48)], w, 9) + L([(710, 126 + i * 48), (870 + 40 * (i % 2), 126 + i * 48)], w, 9) + C(330 - 40 * (i % 2), 126 + i * 48, 13, AMBER) + C(870 + 40 * (i % 2), 126 + i * 48, 13, AMBER) for i in range(5)) + R(450, 100, 300, 240, NAVY, 18) + R(520, 160, 160, 120, TEAL, 10)
    elif field == "biology":
        p = [(180 + i * 21, 220 + 110 * math.sin(i * .33), 220 - 110 * math.sin(i * .33)) for i in range(41)]
        s = "".join(L([(x, a), (x, b)], [AMBER, CORAL, TEAL, w][k // 2 % 4], 9) for k, (x, a, b) in enumerate(p) if k % 2 == 0) + L([(x, a) for x, a, b in p], w, 13) + L([(x, b) for x, a, b in p], w, 13, 'opacity=".75"')
    elif field == "medicine":
        s = L([(120, 230), (380, 230), (420, 170), (470, 320), (530, 80), (590, 290), (630, 230), (1080, 230)], w, 11) + '<path d="M880 190 c-46-66-140-24-114 46 q24 60 114 116 q90-56 114-116 c26-70-68-112-114-46z" fill="#fff"/>' + R(862, 220, 36, 100, FIELDS["medicine"][1], 6) + R(830, 252, 100, 36, FIELDS["medicine"][1], 6)
    elif field == "food":
        s = R(0, 350, W, 90, "#4F6600") + C(980, 110, 56, AMBER) + "".join(L([(x, 356), (x, 150)], w, 9) + "".join(f'<ellipse cx="{x + d * 24}" cy="{y}" rx="27" ry="12" fill="#FFE08A" transform="rotate({-d * 38} {x + d * 24} {y})"/>' for y in (160, 200, 240) for d in (-1, 1)) for x in (260, 420, 580, 740))
    elif field == "earth":
        s = C(960, 110, 52, AMBER) + '<path d="M0 260 L220 110 L360 230 L520 70 L760 260z" fill="#0B5C73"/><path d="M520 70 l-62 62 40-10 26 22 30-24 36 8z" fill="#fff"/>' + "".join(f'<path d="M0 {y} ' + " ".join(f"q50 {-34 if k % 2 else 34} 100 0" for k in range(12)) + f' V440 H0z" fill="{c}"/>' for y, c in ((265, "#7FD6E8"), (320, "#3FB4CE"), (375, "#EAF9FC")))
    elif field == "building":
        s = L([(60, 320), (1140, 320)], w, 14) + "".join(L([(x, 400), (x, 90)], w, 18) for x in (360, 840)) + "".join(L([(x, 95), (x + d * k * 52, 316)], w, 4, 'opacity=".8"') for x in (360, 840) for d in (-1, 1) for k in range(1, 5)) + R(540, 262, 120, 46, CORAL, 8) + R(662, 276, 40, 32, AMBER, 6) + C(568, 310, 13, NAVY) + C(676, 310, 13, NAVY)
    elif field == "past":
        s = R(0, 330, W, 110, "#6E3F17") + '<path d="M520 330 l190-230 190 230z" fill="#FFE1B3"/><path d="M710 100 l190 230 h-86z" fill="#E0B070"/>' + C(1010, 100, 44, AMBER) + '<path d="M260 130 h110 M285 130 q-6 40 -46 74 q-28 90 40 126 h72 q68-36 40-126 q-40-34 -46-74" fill="#fff"/>' + L([(232, 230), (260, 214), (288, 236), (316, 214), (344, 236), (372, 214), (398, 230)], CORAL, 8)
    elif field == "math":
        s = L([(180, 380), (180, 60)], w, 7) + L([(150, 350), (640, 350)], w, 7) + L([(180 + i * 11, 350 - 0.13 * (i * 2.6) ** 2 * .9) for i in range(20)] + [(180 + i * 11, 350 - 0.117 * (i * 2.6) ** 2) for i in range(20, 38) if 350 - 0.117 * (i * 2.6) ** 2 > 40], AMBER, 10)
        x, y, r, a = 900, 220, 6, 0
        s += L([(x + (8 + k * 1.9) * math.cos(k * .2), y + (8 + k * 1.9) * math.sin(k * .2)) for k in range(82)], w, 8)
    else:
        s = stars(30, 8) + '<path d="M500 160 q0-100 104-100 t104 96 q0 60 -62 92 q-34 18 -34 66" fill="none" stroke="#fff" stroke-width="34" stroke-linecap="round"/>' + C(612, 384, 23, AMBER) + C(330, 220, 40, CORAL) + R(850, 180, 80, 80, TEAL, 10, 'transform="rotate(20 890 220)"')
    c = FIELDS.get(field, FIELDS["odd"])[1]
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{NAVY}"/><stop offset="1" stop-color="{c}"/></linearGradient></defs><rect width="{W}" height="{H}" fill="url(#g)"/>{s}</svg>'


def masthead(ed, date):
    a = "".join(f'<circle cx="985" cy="190" r="{r}" fill="none" stroke="{TEAL}" stroke-width="3" opacity=".7"/>' for r in (50, 100, 150))
    a += f'<path d="M985 190 L1135 190 A150 150 0 0 0 1060 60z" fill="{TEAL}" opacity=".45"/>' + L([(985, 190), (1060, 60)], TEAL, 5) + C(930, 130, 10, AMBER) + C(1050, 255, 8, CORAL) + C(1072, 128, 9, "#fff") + C(985, 190, 7, "#fff")
    t = 'font-family="DejaVu Sans, Arial, Helvetica, sans-serif"'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 380"><rect width="1200" height="380" fill="{NAVY}"/>{stars(45, 5, 380)}{a}'
            f'<text x="60" y="165" {t} font-size="84" font-weight="bold" fill="#fff">Science Radar</text>'
            f'<text x="64" y="225" {t} font-size="31" fill="#CFE0F5">What is coming, in plain words</text>'
            f'<rect x="64" y="262" width="250" height="52" rx="26" fill="{AMBER}"/><text x="189" y="298" {t} font-size="26" font-weight="bold" text-anchor="middle" fill="{NAVY}">{ed}</text>'
            f'<text x="340" y="298" {t} font-size="26" fill="#fff">{date}</text></svg>')


def nth(n):
    return f"{n}" + ("th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


SITE = "https://scienceradarnews.github.io"


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower().replace("'", "")).strip("-")[:60].strip("-")


def page_of(s):                                   # the story's own page on the website
    return f"{SITE}/stories/{s['id'].lower()}-{slug(s['title'])}/"


def E(x):
    return html.escape(str(x or ""), quote=True)


def paras(t, style):
    return "".join(f'<p style="{style}">{E(p.strip())}</p>' for p in str(t or "").split("\n") if p.strip())


def build(d, out):
    os.makedirs(out, exist_ok=True)
    ed = nth(int(d["edition"])) + " edition"
    pics, F = [], ""            # the font is set once, on the outside table

    def pic(name, svg, alt, w=640, photo=None):
        p = os.path.join(out, name + ".png")
        if photo:                                 # a free-to-use photo, 1200 x 440; saved with few colours to stay small
            Image.open(photo).convert("RGB").resize((960, 352)).quantize(160).save(p)
            pics.append(p)
            return f'<img src="cid:att{len(pics) - 1}" width="{w}" alt="{E(alt)}" style="display:block;width:100%;max-width:{w}px;height:auto;border:0;">'
        cairosvg.svg2png(bytestring=svg.encode(), write_to=p, output_width=1200)
        pics.append(p)
        return f'<img src="cid:att{len(pics) - 1}" width="{w}" alt="{E(alt)}" style="display:block;width:100%;max-width:{w}px;height:auto;border:0;">'

    P = f"{F}font-size:16px;line-height:1.55;color:{INK};margin:0 0 12px 0;"
    chip = lambda f: f'<span style="{F}font-size:12px;font-weight:bold;color:#ffffff;background-color:{FIELDS.get(f, FIELDS["odd"])[1]};padding:4px 10px;border-radius:10px;">{E(FIELDS.get(f, FIELDS["odd"])[0])}</span>'
    num = lambda i: f'<span style="{F}font-size:12px;font-weight:bold;color:{GREY};">&nbsp; {E(i)}</span>'
    head = lambda t, s="": f'<tr class="pg"><td style="padding:30px 28px 6px 28px;"><div style="{F}font-size:22px;font-weight:bold;color:{NAVY};border-bottom:3px solid {TEAL};padding-bottom:6px;">{E(t)}</div>' + (f'<div style="{F}font-size:14px;color:{GREY};padding-top:6px;">{E(s)}</div>' if s else "") + "</td></tr>"
    row = lambda x, p="10px 28px": f'<tr><td style="padding:{p};">{x}</td></tr>'
    btn = lambda u, t, bg, fg, size=15: f'<a href="{E(u)}" style="{F}display:inline-block;font-size:{size}px;font-weight:bold;color:{fg};background-color:{bg};text-decoration:none;padding:8px 16px;border-radius:18px;margin:2px 8px 2px 0;">{E(t)}</a>'
    link = lambda s: btn(s["url"], "Source: " + s["source"], "#DCE9FF", "#0B3F8F") + btn(page_of(s), "On our website", "#FFE3B3", NAVY)
    B, T = [], [f"SCIENCE RADAR - {ed}", d["date"], "", "THE BIG PICTURE", d["big_picture"], "", "TOP STORIES"]
    B.append(f'<tr><td>{pic("masthead", masthead(ed, d["date"]), "Science Radar, " + ed)}</td></tr>')
    B.append(row(f'<div style="{F}font-size:13px;font-weight:bold;color:{TEAL};padding-bottom:6px;">THE BIG PICTURE</div>' + paras(d["big_picture"], P.replace("16px", "18px")), "26px 28px 4px 28px"))
    B.append(row('<div style="font-size:13px;font-weight:bold;color:' + TEAL + ';padding-bottom:4px;">IN THIS EDITION</div>' + "".join(
        f'<div style="font-size:16px;line-height:1.4;color:{INK};padding:7px 0;border-bottom:1px solid #D9E1EC;"><b style="color:{FIELDS.get(s["field"], FIELDS["odd"])[1]};">{E(s["id"])}</b>&nbsp; <a href="{page_of(s)}" style="color:#0B3F8F;">{E(s["title"])}</a></div>' for s in d["top"])
        + f'<div style="font-size:14px;color:{GREY};padding-top:8px;">Plus {len(d["also"])} short stories from across science and technology</div><div style="text-align:center;padding-top:26px;">{btn(SITE, "Visit our website: scienceradarnews.github.io", AMBER, NAVY, 20)}</div>', "14px 28px 6px 28px"))
    B.append(head("Top stories"))
    for s in d["top"]:
        im = pic("story_" + s["id"], s.get("svg") or art(s["field"]), "Photo: " + s["caption"] if s.get("photo") else s.get("alt") or "Drawing: " + FIELDS.get(s["field"], FIELDS["odd"])[0], photo=s.get("photo"))
        if s.get("photo"):
            im += f'<div style="{F}font-size:12px;line-height:1.4;color:{GREY};padding-top:4px;">{E(s["caption"])}. Photo: {E(s["credit"])}</div>'
        n = max(1, min(4, int(s["sure"])))
        bar = "".join(f'<td width="25%" style="height:8px;background-color:{TEAL if k < n else "#D9E1EC"};font-size:1px;line-height:1px;border-right:3px solid #ffffff;">&nbsp;</td>' for k in range(4))
        B.append(row(im + '<div style="height:12px;line-height:12px;">&nbsp;</div>' + chip(s["field"]) + num(s["id"]) + f'<div style="{F}font-size:22px;line-height:1.25;font-weight:bold;color:{NAVY};padding:10px 0 8px 0;">{E(s["title"])}</div>'
                 + paras(s["what"], P) + f'<div style="background-color:{PAPER};border-left:4px solid {AMBER};padding:12px 16px;margin:4px 0 14px 0;"><b style="{F}font-size:14px;color:{NAVY};">Why it matters</b>' + paras(s["why"], P.replace("0 0 12px 0", "4px 0 0 0")) + "</div>"
                 + f'<div style="{F}font-size:14px;color:{INK};padding-bottom:5px;"><b>How sure are we?</b> {SURE[n]}</div><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>{bar}</tr></table>'
                 + f'<p style="{F}font-size:14px;line-height:1.5;color:{GREY};margin:6px 0 10px 0;">{E(s["doubt"])}</p><p style="{F}font-size:15px;line-height:1.5;color:{INK};margin:0 0 8px 0;"><b>Watch for:</b> {E(s["watch"])}</p>' + link(s), "18px 28px 22px 28px"))
        T += ["", f'{s["id"]}  {s["title"]}  [{FIELDS.get(s["field"], FIELDS["odd"])[0]}]', s["what"], "Why it matters: " + s["why"], f'How sure are we: {SURE[n]}. {s["doubt"]}', "Watch for: " + s["watch"], s["url"]]
    B.append(head("Also on the radar", "Short stories from across science and technology"))
    T += ["", "ALSO ON THE RADAR"]
    for s in d["also"]:
        B.append(row(chip(s["field"]) + num(s["id"]) + f'<div style="{F}font-size:17px;font-weight:bold;color:{NAVY};padding:8px 0 4px 0;">{E(s["title"])}</div>' + paras(s["text"], P.replace("16px", "15px").replace("0 0 12px 0", "0 0 5px 0")) + link(s), "14px 28px 12px 28px"))
        T += ["", f'{s["id"]}  {s["title"]}', s["text"], s["url"]]
    fol = []
    if d.get("following"):
        fol.append(head("You are following"))
        T += ["", "YOU ARE FOLLOWING"]
        for s in d["following"]:
            fol.append(row(f'<b style="{F}font-size:16px;color:{NAVY};">{E(s["id"])} {E(s["title"])}</b>' + paras(s["update"], P.replace("16px", "15px").replace("0 0 12px 0", "4px 0 4px 0")) + f'<p style="{F}font-size:14px;color:{GREY};margin:0;"><b>Next:</b> {E(s["next"])}</p>', "12px 28px"))
            T += ["", f'{s["id"]} {s["title"]}', s["update"], "Next: " + s["next"]]
    B.append("<!--FOL-->")
    if d.get("early"):
        B.append(head("Early signs", "Patterns that often come before a big change"))
        T += ["", "EARLY SIGNS"]
        for s in d["early"]:
            B.append(row(f'<div style="border:2px solid {TEAL};border-radius:8px;padding:14px 16px;"><b style="{F}font-size:17px;color:{NAVY};">{E(s["title"])}</b><div style="{F}font-size:13px;font-weight:bold;color:{TEAL};padding:5px 0;">{E(s["signs"])}</div>' + paras(s["text"], P.replace("16px", "15px").replace("0 0 12px 0", "0")) + "</div>", "10px 28px"))
            T += ["", s["title"], s["signs"], s["text"]]
    t = d.get("try")
    if t:
        B.append(row(f'<div style="background-color:{NAVY};border-radius:10px;padding:20px 22px;"><div style="{F}font-size:13px;font-weight:bold;color:{AMBER};">SOMETHING TO TRY</div><div style="{F}font-size:20px;font-weight:bold;color:#ffffff;padding:6px 0;">{E(t["title"])}</div>' + paras(t["text"], P.replace(INK, "#DCE7F5")) + f'<div style="{F}font-size:14px;color:{AMBER};"><b>Rough cost:</b> {E(t["cost"])}</div></div>', "26px 28px 10px 28px"))
        T += ["", "SOMETHING TO TRY: " + t["title"], t["text"], "Rough cost: " + t["cost"]]
    how = "To follow a story, reply to this email with its number, for example: follow R3. To stop: unfollow R3. You can also name any topic in your own words."
    foot = lambda x: row(f'<p style="{F}font-size:14px;line-height:1.5;color:{GREY};margin:0 0 8px 0;">{x}</p><p style="{F}font-size:12px;line-height:1.5;color:{GREY};margin:0;">Summaries are written by an AI (artificial intelligence) research assistant from the linked sources; check the source before relying on any item. General information only, not medical, legal or investment advice. Photo credits are given with each photo; all drawings are original.</p>', "24px 28px 34px 28px")
    T += ["", how, "Summaries are written by an AI research assistant from the linked sources. General information only."]
    wrap = lambda body: f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Science Radar, {ed}</title><style>@page{{size:letter;margin:.35in}}@media print{{body,body>table{{background-color:#fff!important}}tr{{break-inside:avoid}}body>table{{zoom:.9}}tr.pg{{break-before:page}}}}</style></head><body style="margin:0;padding:0;background-color:#E4EAF2;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:#E4EAF2;"><tr><td align="center" style="padding:16px 6px;"><table role="presentation" width="640" cellpadding="0" cellspacing="0" style="width:100%;max-width:640px;background-color:#ffffff;font-family:Arial,Helvetica,sans-serif;">{body}</table></td></tr></table></body></html>'
    body = "".join(B)
    mail = wrap(body.replace("<!--FOL-->", "".join(fol)) + foot(how))
    pub = wrap(body.replace("<!--FOL-->", "") + foot(btn(SITE, "Visit our website: scienceradarnews.github.io", AMBER, NAVY, 18) + "<br><br>Science Radar is a weekly look at everything new in science and technology."))
    for k, p in reversed(list(enumerate(pics))):
        pub = pub.replace(f"cid:att{k}\"", "data:image/png;base64," + base64.b64encode(open(p, "rb").read()).decode() + '"')
    for n, x in (("email.html", mail), ("public.html", pub), ("email.txt", "\n".join(T)), ("images.txt", "\n".join(pics))):
        open(os.path.join(out, n), "w", encoding="utf-8").write(x)
    try:                                     # the magazine copy (PDF) for the archive and for sharing
        subprocess.run([shutil.which("google-chrome") or shutil.which("chromium") or "chromium", "--headless", "--no-sandbox", "--disable-gpu",
                        "--no-pdf-header-footer", f"--print-to-pdf={os.path.abspath(out)}/edition.pdf", "file://" + os.path.abspath(out) + "/public.html"],
                       timeout=90, capture_output=True)
    except Exception as e:
        print("no PDF:", e)
    print("edition.pdf made" if os.path.exists(os.path.join(out, "edition.pdf")) else "NO PDF - send and store without it")
    kb = len(mail.encode()) / 1024
    ids = [s["id"] for s in d["top"] + d["also"]]
    assert len(ids) == len(set(ids)), "a story number is used twice"
    print(f"email.html {kb:.0f} KB (keep under 95), {len(pics)} pictures, {sum(os.path.getsize(p) for p in pics) / 1024:.0f} KB of pictures, {len(d['top'])} top, {len(d['also'])} short")


if __name__ == "__main__":
    build(json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2])
