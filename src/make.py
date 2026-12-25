"""Science Radar, one command for everything. Run inside the src folder. Needs: pip install cairosvg pillow
  python3 make.py proof <edition.json> <outfolder>   magazine PDF, email pictures and a proof sheet to look at (photos: photos/rNN.jpg)
  python3 make.py site                               rebuilds the website (repository root) from data/*.json, data/*.pdf and photos/, and checks it
  python3 make.py crop <picture> <photos/rNN.jpg> [x0 y0 x1]   cuts a picture to 1200 x 440; x0,x1 left and right edge, y0 top edge, in pixels"""
import glob, json, os, re, shutil, subprocess, sys, xml.dom.minidom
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


def proof(path, out):
    d = json.load(open(path, encoding="utf-8")); bad = check(d)
    subprocess.run([sys.executable, "radar.py", path, out], check=True)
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
    print("LOOK AT", out + "/look_pages.png and look_pictures.png"); print("PROBLEMS: " + "; ".join(bad) if bad else "no problems found")
    return bool(bad)


def site():
    for p in glob.glob("data/*.json"):
        b = check(json.load(open(p, encoding="utf-8")))
        if b: sys.exit(p + ": " + "; ".join(b))
    tmp = "/tmp/science_radar_site"
    subprocess.run([sys.executable, "site.py", tmp], check=True)
    n = 0
    for p in glob.glob(tmp + "/**/*.html", recursive=True):
        t = open(p, encoding="utf-8").read()
        for u in re.findall(r'(?:href|src)="(/[^"#]*)"', t):
            if not os.path.exists(tmp + u + ("index.html" if u.endswith("/") else "")): sys.exit(f"broken link {u} in {p}")
            n += 1
        if set(re.findall(r"[\w.]+@[\w.]+\.com", t.lower())) - {"scienceradarnews@gmail.com"}: sys.exit("another email address found in " + p)
        for j in re.findall(r'ld\+json">(.*?)</script>', t, re.S): json.loads(j)
    for f in ("feed.xml", "sitemap.xml"): xml.dom.minidom.parse(f"{tmp}/{f}")
    for f in os.listdir(ROOT):
        if f not in (".git", "src"):
            q = os.path.join(ROOT, f); shutil.rmtree(q) if os.path.isdir(q) else os.remove(q)
    shutil.copytree(tmp, ROOT, dirs_exist_ok=True)
    print("website ready,", n, "links checked")


a = sys.argv[1:]
if a[:1] == ["proof"]: sys.exit(proof(a[1], a[2]))
elif a[:1] == ["site"]: site()
elif a[:1] == ["crop"]: crop(*a[1:])
else: print(__doc__)
