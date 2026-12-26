"""Science Radar, one command for everything. Run inside the src folder. Needs: pip install cairosvg pillow
  python3 make.py proof <edition.json> <outfolder>   magazine PDF, email pictures and a proof sheet to look at (photos: photos/rNN.jpg)
  python3 make.py site                               rebuilds the website (repository root) from data/*.json, data/*.pdf and photos/, and checks it
  python3 make.py crop <picture> <photos/rNN.jpg> [x0 y0 x1]   cuts a picture to 1200 x 440; x0,x1 left and right edge, y0 top edge, in pixels"""
import glob, json, os, re, shutil, subprocess, sys, tempfile, xml.dom.minidom
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = 1200 / 440


def crop(src, out, *box):
    im = Image.open(src).convert("RGB")
    x0, y0, x1 = [int(v) for v in box] if box else (0, None, im.width)
    h = (x1 - x0) / R
    if y0 is None:
        y0 = max(0, (im.height - h) / 2)
    if h > im.height:                              # too low for the shape: black edges left and right
        w = int(440 * im.width / im.height); c = Image.new("RGB", (1200, 440), "#000"); c.paste(im.resize((w, 440), Image.LANCZOS), ((1200 - w) // 2, 0))
    else:
        c = im.crop((x0, int(y0), x1, int(y0 + h))).resize((1200, 440), Image.LANCZOS)
    c.save(out, quality=88); print(out, "from", im.size, "- look at it")


def sheet(files, out, cols, w):
    I = [Image.open(f).convert("RGB") for f in files]; I = [i.resize((w, int(i.height * w / i.width))) for i in I]; h = max(i.height for i in I)
    S = Image.new("RGB", ((w + 8) * cols, (h + 8) * -(-len(I) // cols)), "#888")
    for k, i in enumerate(I):
        S.paste(i, ((w + 8) * (k % cols), (h + 8) * (k // cols)))
    S.save(out)


def check(d):
    bad = []
    for s in d["top"] + d["also"]:
        for k in ("id", "field", "title", "source", "url"):
            if not s.get(k): bad.append(f"{s.get('id')} has no {k}")
        if s.get("photo"):
            if not os.path.exists(s["photo"]): bad.append(f"{s['id']}: {s['photo']} is missing")
            for k in ("caption", "credit", "credit_url"):
                if not s.get(k): bad.append(f"{s['id']}: photo without {k}")
        elif not s.get("svg"):
            bad.append(f"{s['id']}: no photo and no drawing of its own")
        elif not s.get("alt"):
            bad.append(f"{s['id']}: drawing without alt")
    return bad


def subscriber(d, out):
    """The subscriber's email: subscriber.html, subscriber.txt, subscriber_pics.txt (attachment order, all inline).
    John wants working links to the website and to every source (2026-12-25). Send the file exactly as it is, links included."""
    from radar import SITE, nth, page_of, E
    par = lambda t: "".join(f'<p style="margin:0 0 10px 0;">{E(x)}</p>' for x in t.split("\n") if x.strip())
    name, web = f"{nth(int(d['edition']))} edition", "scienceradarnews.github.io"
    btn = lambda u, t, bg, z=16: f'<a href="{E(u)}" style="display:inline-block;background-color:{bg};color:#0B1E3B;font-size:{z}px;font-weight:bold;text-decoration:none;padding:11px 18px;border-radius:22px;margin:6px 8px 0 0;">{E(t)}</a>'
    big = f'<p style="text-align:center;margin:22px 0;">{btn(SITE, "Open our website", "#FFB547", 21)}<br><span style="font-size:20px;font-weight:bold;color:#0B1E3B;">{web}</span></p>'
    h = [f'<div style="max-width:640px;font-family:Arial,Helvetica,sans-serif;color:#1B2A41;font-size:17px;line-height:1.5;"><img src="cid:att0" alt="Science Radar, {name}" style="display:block;width:100%;height:auto;"><p>{E(d["big_picture"])}</p>{big}']
    t, pics = [f"SCIENCE RADAR, {name}, {d['date']}", "", d["big_picture"]], [os.path.join(out, "masthead.png")]
    for s in d["top"]:
        pics.append(os.path.join(out, f"story_{s['id']}.png"))
        cap = f'<div style="font-size:12px;color:#5B6B82;">{E(s["caption"])}. Photo: {E(s["credit"])}</div>' if s.get("photo") else ""
        h.append(f'<img src="cid:att{len(pics) - 1}" alt="{E(s.get("caption") or s.get("alt") or s["title"])}" style="display:block;width:100%;height:auto;margin-top:26px;">{cap}<p style="font-size:21px;line-height:1.3;color:#0B1E3B;margin:12px 0 4px 0;"><b>{E(s["title"])}</b></p>{par(s["what"])}<p style="margin:0;"><b>Why it matters:</b> {E(s["why"])}</p>{btn(page_of(s), "Read on our website", "#FFE3B3")}{btn(s["url"], "Source: " + s["source"], "#DCE9FF")}')
        t += ["", s["title"].upper(), s["what"], "Why it matters: " + s["why"], "Source: " + s["source"] + " " + s["url"]]
    if d.get("following"):
        h.append('<p style="font-size:21px;color:#0B1E3B;margin:30px 0 4px 0;"><b>Stories we follow</b></p>' + "".join(f'<p style="margin:0 0 8px 0;"><b>{E(x["title"])}:</b> {E(x["update"])}</p>' for x in d["following"]))
        t += ["", "STORIES WE FOLLOW"] + [f"{x['title']}: {x['update']}" for x in d["following"]]
    h.append('<p style="font-size:21px;color:#0B1E3B;margin:30px 0 4px 0;"><b>Also in this edition</b></p><ul style="margin:0;padding-left:22px;">' + "".join(f'<li style="margin-bottom:12px;"><a href="{page_of(s)}" style="color:#0B3F8F;font-weight:bold;">{E(s["title"])}</a><br><span style="font-size:15px;">Source: <a href="{E(s["url"])}" style="color:#0B3F8F;">{E(s["source"])}</a></span></li>' for s in d["also"]) + "</ul>")
    t += ["", "ALSO IN THIS EDITION"] + ["- " + s["title"] + ". Source: " + s["url"] for s in d["also"]]
    end = "The full magazine, with all stories and their sources, is attached as a PDF."
    fine = "Summaries are written with an AI (artificial intelligence) assistant from the sources named in the magazine and approved by a human editor. General information only, not medical, legal or investment advice."
    h.append(f'{big}<p><b>{end}</b></p><p style="font-size:12px;color:#5B6B82;">{fine}</p></div>'); t += ["", end, "", fine]
    # the same edition for Kit (the email service for subscribers): pictures come from the website, and the PDF is a link
    kit = "".join(h).replace(end, "The full magazine, with all stories and their sources, is a free PDF.").replace("cid:att0", f"{SITE}/img/edition-{d['edition']}.png")
    for i, s in enumerate(d["top"], 1):
        kit = kit.replace(f'"cid:att{i}"', f'"{SITE}/img/{s["id"].lower()}.{"jpg" if s.get("photo") else "png"}"')
    kit = kit.replace("is a free PDF.</b></p>", "is a free PDF.</b></p>" + f'<p style="text-align:center;">{btn(SITE + "/editions/" + str(d["edition"]) + "/science-radar-" + str(d["edition"]) + ".pdf", "Read the magazine (PDF)", "#FFB547", 18)}</p>')
    if "cid:" in kit: sys.exit("kit.html still holds an attached picture")
    open(os.path.join(out, "kit.html"), "w", encoding="utf-8").write(kit)
    for n, x in (("subscriber.html", "".join(h)), ("subscriber.txt", "\n".join(t)), ("subscriber_pics.txt", "\n".join(pics))):
        open(os.path.join(out, n), "w", encoding="utf-8").write(x)


def proof(path, out):
    d = json.load(open(path, encoding="utf-8")); bad = check(d)
    subprocess.run([sys.executable, "radar.py", path, out], check=True)
    subscriber(d, out)
    pages = os.path.join(out, "pages"); shutil.rmtree(pages, ignore_errors=True); os.makedirs(pages)
    subprocess.run(["pdftoppm", "-r", "45", "-png", os.path.join(out, "edition.pdf"), os.path.join(pages, "p")], check=True)
    sheet(sorted(glob.glob(pages + "/*.png")), os.path.join(out, "look_pages.png"), 6, 330)
    import cairosvg
    pics = []
    for s in d["top"] + d["also"]:
        if s.get("photo") and os.path.exists(s["photo"]): pics.append(s["photo"])
        elif s.get("svg"):
            f = os.path.join(pages, s["id"] + "_svg.png"); cairosvg.svg2png(bytestring=s["svg"].encode(), write_to=f, output_width=1200); pics.append(f)
    if pics: sheet(pics, os.path.join(out, "look_pictures.png"), 2, 600)
    send = "/mnt/user-data/outputs/send"               # emails can only attach files from the outputs folder
    try:
        shutil.rmtree(send, ignore_errors=True); os.makedirs(send)
        names = open(os.path.join(out, "subscriber_pics.txt"), encoding="utf-8").read().split("\n")
        for f in names + [os.path.join(out, "edition.pdf")]: shutil.copy(f, send)
        new = "\n".join(os.path.join(send, os.path.basename(f)) for f in names)
        open(os.path.join(out, "subscriber_pics.txt"), "w", encoding="utf-8").write(new)
        print("EMAIL TEXT: send subscriber.html exactly as it is, WITH its links (John decided this on 2026-12-25; it replaces any older note about leaving links out).")
        print("EMAIL ATTACHMENTS: use only the files in", send, "(pictures in the order of subscriber_pics.txt, then edition.pdf). Files elsewhere are refused.")
    except OSError as e:
        print("could not fill", send, "-", e)
    print("LOOK AT", out + "/look_pages.png and look_pictures.png"); print("PROBLEMS: " + "; ".join(bad) if bad else "no problems found")
    return bool(bad)


def site():
    for p in glob.glob("data/*.json"):
        b = check(json.load(open(p, encoding="utf-8")))
        if b: sys.exit(p + ": " + "; ".join(b))
    for p in glob.glob("data/*.json"):              # the version for the subscribers; send.py sends the newest one through Kit
        with tempfile.TemporaryDirectory() as t:
            subscriber(json.load(open(p, encoding="utf-8")), t); shutil.copy(t + "/kit.html", p[:-5] + ".kit.html")
    tmp = "/tmp/science_radar_site"
    subprocess.run([sys.executable, "site.py", tmp], check=True)
    n = 0
    for p in glob.glob(tmp + "/**/*.html", recursive=True):
        t = open(p, encoding="utf-8").read()
        for u in re.findall(r'(?:href|src)="(/[^"#?]*)[^"]*"', t):
            if not os.path.exists(tmp + u + ("index.html" if u.endswith("/") else "")): sys.exit(f"broken link {u} in {p}")
            n += 1
        if set(re.findall(r"[\w.]+@[\w.]+\.com", t.lower())) - {"scienceradarnews@gmail.com"}: sys.exit("another email address found in " + p)
        for j in re.findall(r'ld\+json">(.*?)</script>', t, re.S): json.loads(j)
    for f in ("feed.xml", "sitemap.xml"): xml.dom.minidom.parse(f"{tmp}/{f}")
    for f in os.listdir(ROOT):
        if f not in (".git", ".github", "src"):
            q = os.path.join(ROOT, f); shutil.rmtree(q) if os.path.isdir(q) else os.remove(q)
    shutil.copytree(tmp, ROOT, dirs_exist_ok=True)
    print("website ready,", n, "links checked")


a = sys.argv[1:]
if a[:1] == ["proof"]: sys.exit(proof(a[1], a[2]))
elif a[:1] == ["site"]: site()
elif a[:1] == ["crop"]: crop(*a[1:])
else: print(__doc__)
