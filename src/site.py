"""Builds the Science Radar website. Usage: python3 site.py outfolder   (reads data/<n>.json and data/<n>.pdf)"""
import datetime, hashlib, json, os, re, shutil, sys, glob
from email.utils import format_datetime
import cairosvg
from radar import slug, FIELDS, SURE, art, masthead, nth, E
SITE = "https://scienceradarnews.github.io"
OUT = sys.argv[1]
GUM = "https://strikeiq.gumroad.com/l/science-radar"
KIT = "https://app.kit.com/forms/10383597/subscriptions"      # Subscribe form at Kit, the email service (account scienceradarnews@gmail.com)
BOX = f"""<section id="subscribe" class="sub"><h2>Get Science Radar by email</h2><p>Every new edition in your inbox, about once a week. Free.</p><form action="{KIT}" method="post"><label for="em">Your email address</label><div><input id="em" type="email" name="email_address" required autocomplete="email" placeholder="Type your email address"><button type="submit">Subscribe</button></div></form><p class="fine">We send you one email to confirm. Unsubscribe any time. Addresses are kept by our email service, <a href="https://kit.com">Kit</a>, and used only for Science Radar. Built with Kit.</p></section>"""
TAG = "Science and technology news in plain words. Every technical term is explained, and every story says how sure we can be."
CSS = """:root{--bg:#F3F6FA;--card:#fff;--ink:#1B2A41;--head:#0B1E3B;--grey:#56657B;--line:#D9E1EC;--teal:#0B7F74;--link:#1257B0}
@media(prefers-color-scheme:dark){:root{--bg:#0A1426;--card:#13213A;--ink:#DCE5F2;--head:#fff;--grey:#A3B2C8;--line:#2A3B58;--teal:#3AD0C0;--link:#8FBDFF}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 Arial,Helvetica,sans-serif}a{color:var(--link)}img{max-width:100%;height:auto;display:block}
.top{background:#0B1E3B}.top div{max-width:960px;margin:auto;padding:12px 18px;display:flex;flex-wrap:wrap;gap:6px 20px;align-items:center}.top a{color:#fff;text-decoration:none;font-size:16px;padding:6px 0}.top a:hover{text-decoration:underline}.top b{font-size:20px;margin-right:auto}
main{max-width:960px;margin:auto;padding:22px 18px 40px}.read{max-width:700px}h1{color:var(--head);font-size:clamp(26px,5vw,36px);line-height:1.2;margin:14px 0}h2{color:var(--head);font-size:24px;border-bottom:3px solid var(--teal);padding-bottom:6px;margin:38px 0 16px}h3{color:var(--head);font-size:19px;line-height:1.3;margin:10px 0 6px}
.lead{font-size:19px}.small{font-size:14px;color:var(--grey)}.hero{border-radius:12px;width:100%}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:18px}.card{background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden}.card div{padding:14px 16px 16px}.card h3 a{color:var(--head);text-decoration:none}.card h3 a:hover{text-decoration:underline}.card p{margin:6px 0 0;font-size:16px}
.chip{display:inline-block;color:#fff;font-size:13px;font-weight:bold;padding:3px 11px;border-radius:11px}.why{background:var(--card);border-left:5px solid #FFB547;padding:14px 18px;margin:20px 0}.why p{margin:4px 0 0}.bar{display:flex;gap:4px;margin:6px 0 8px}.bar i{flex:1;height:9px;background:var(--line);border-radius:4px}.bar i.on{background:#19B9A9}
.sub{background:#0B1E3B;color:#fff;border-radius:12px;padding:20px 22px;margin:28px 0}.sub h2{color:#fff;border:0;margin:0;padding:0}.sub p{margin:6px 0 12px}.sub label{display:block;font-size:15px;margin-bottom:6px}.sub form div{display:flex;flex-wrap:wrap;gap:10px}.sub input{flex:1 1 230px;min-width:0;font-size:17px;padding:12px 14px;border:1px solid #8FA3BF;border-radius:8px;background:#fff;color:#1B2A41}.sub button{background:#FFB547;color:#0B1E3B;font-size:17px;font-weight:bold;border:0;border-radius:24px;padding:12px 26px;cursor:pointer}.sub .fine{font-size:14px;color:#C6D3E6;margin:12px 0 0}.sub a{color:#fff}.btn{display:inline-block;background:#FFB547;color:#0B1E3B;font-weight:bold;text-decoration:none;padding:11px 20px;border-radius:24px;margin:6px 10px 6px 0}.nav{display:flex;flex-wrap:wrap;justify-content:space-between;gap:12px;margin-top:30px}footer{border-top:1px solid var(--line);max-width:960px;margin:auto;padding:20px 18px 40px}"""

VER = hashlib.md5(CSS.encode()).hexdigest()[:8]      # new address when the style changes, so browsers fetch it

def put(path, text):
    p = os.path.join(OUT, path); os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    open(p, "w", encoding="utf-8").write(text)


def png(svg, path, w=1200):
    p = os.path.join(OUT, path); os.makedirs(os.path.dirname(p), exist_ok=True)
    cairosvg.svg2png(bytestring=svg.encode(), write_to=p, output_width=w)


urls = []


def page(path, title, desc, body, img, ld, date, kind="website"):
    url = f"{SITE}/{path}"; urls.append((url, date))
    put(path + "index.html", f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{E(title)}</title>
<meta name="description" content="{E(desc)}"><link rel="canonical" href="{url}"><link rel="stylesheet" href="/style.css?v={VER}"><link rel="icon" href="/img/icon.png"><link rel="alternate" type="application/rss+xml" title="Science Radar" href="/feed.xml">
<meta property="og:site_name" content="Science Radar"><meta property="og:type" content="{kind}"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}/{img}"><meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")}</script></head>
<body><header class="top"><div><b><a href="/">Science Radar</a></b><a href="/editions/">All editions</a><a href="/fields/">By field</a><a href="/about/">About</a><a href="#subscribe">Subscribe</a></div></header>
<main>{body}{"" if 'id="subscribe"' in body else BOX}</main>
<footer class="small"><p>Science Radar is free. <a href="/feed.xml">News feed</a> &middot; <a href="{GUM}">Free magazine (PDF)</a> &middot; <a href="mailto:scienceradarnews@gmail.com">Contact</a></p><p>Summaries are written with an AI (artificial intelligence) assistant from the linked sources and approved by a human editor. General information only, not medical, legal or investment advice. Photo credits are on each story page; all drawings are original.</p></footer></body></html>""")


ORG = {"@type": "Organization", "name": "Science Radar", "url": SITE + "/", "logo": SITE + "/img/icon.png"}
para = lambda t: "".join(f"<p>{E(p.strip())}</p>" for p in t.split("\n") if p.strip())
chip = lambda f: f'<span class="chip" style="background:{FIELDS[f][1]}">{E(FIELDS[f][0])}</span>'


def first(t, n=155):
    t = re.sub(r"\s+", " ", t)
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + " ..."


def main():
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
    eds = sorted((json.load(open(p, encoding="utf-8")) for p in glob.glob("data/*.json")), key=lambda d: -int(d["edition"]))
    put("style.css", CSS); put(".nojekyll", "")
    for f in FIELDS:
        png(art(f), f"img/field-{f}.png", 1000)
    png('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" rx="20" fill="#0B1E3B"/><g fill="none" stroke="#19B9A9" stroke-width="4"><circle cx="50" cy="50" r="36"/><circle cx="50" cy="50" r="20"/></g><path d="M50 50 L72 21 A36 36 0 0 1 86 50z" fill="#19B9A9"/><circle cx="33" cy="33" r="6" fill="#FFB547"/><circle cx="50" cy="50" r="5" fill="#fff"/></svg>', "img/icon.png", 256)
    everything = []
    for d in eds:
        n = int(d["edition"]); d["n"] = n; day = datetime.datetime.strptime(d["date"], "%B %d, %Y").date(); d["iso"] = day.isoformat()
        d["name"] = f"{nth(n)} edition"; png(masthead(d["name"], d["date"]), f"img/edition-{n}.png")
        for s in d["top"] + d["also"]:
            s["ed"], s["path"], s["big"] = d, f"stories/{s['id'].lower()}-{slug(s['title'])}/", "what" in s
            s["img"] = f"img/field-{s['field']}.png"
            if s.get("photo"):
                s["img"] = f"img/{s['id'].lower()}.jpg"; shutil.copy(s["photo"], f"{OUT}/{s['img']}")
            elif s.get("svg"):
                s["img"] = f"img/{s['id'].lower()}.png"; png(s["svg"], s["img"], 1000)
            s["desc"] = first(s.get("what") or s["text"])
            everything.append(s)
    card = lambda s, pic=True: f'<article class="card">' + (f'<a href="/{s["path"]}" tabindex="-1" aria-hidden="true"><img src="/{s["img"]}" width="1000" height="367" alt="" loading="lazy"></a>' if pic else "") + f'<div>{chip(s["field"])}<h3><a href="/{s["path"]}">{E(s["title"])}</a></h3><p>{E(s["desc"])}</p></div></article>'
    for i, s in enumerate(everything):
        d = s["ed"]
        b = f'<div class="read"><img class="hero" src="/{s["img"]}" width="1000" height="367" alt="{E("Photo: " + s["caption"] if s.get("photo") else s.get("alt") or "Drawing: " + FIELDS[s["field"]][0])}">' + (f'<p class="small" style="margin:6px 0 0">{E(s["caption"])}. Photo: <a href="{E(s["credit_url"])}">{E(s["credit"])}</a></p>' if s.get("photo") else "") + f'<p class="small" style="margin-top:16px">{chip(s["field"])} &nbsp;Story {s["id"]} &middot; {d["date"]}</p><h1>{E(s["title"])}</h1>{para(s.get("what") or s["text"])}'
        if s["big"]:
            b += f'<div class="why"><b>Why it matters</b><p>{E(s["why"])}</p></div><p style="margin-bottom:0"><b>How sure are we?</b> {SURE[s["sure"]]}</p><div class="bar" role="img" aria-label="{s["sure"]} out of 4">{"".join("<i class=on></i>" if k < s["sure"] else "<i></i>" for k in range(4))}</div><p class="small">{E(s["doubt"])}</p><p><b>What to watch for:</b> {E(s["watch"])}</p>'
        b += f'<p><b>Source:</b> <a href="{E(s["url"])}">{E(s["source"])}</a></p>'
        pr, nx = everything[i - 1] if i else None, everything[i + 1] if i + 1 < len(everything) else None
        b += '<div class="nav">' + (f'<a href="/{pr["path"]}">&larr; {E(pr["title"])}</a>' if pr else "<span></span>") + (f'<a href="/{nx["path"]}">{E(nx["title"])} &rarr;</a>' if nx else "") + f'</div><p><a href="/editions/{d["n"]}/">See the whole {d["name"]}</a></p></div>'
        ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": s["title"][:110], "description": s["desc"], "datePublished": d["iso"], "image": [f"{SITE}/{s['img']}"], "articleSection": FIELDS[s["field"]][0], "author": ORG, "publisher": ORG, "mainEntityOfPage": f"{SITE}/{s['path']}", "isAccessibleForFree": True, "isBasedOn": s["url"]}
        page(s["path"], s["title"] + " | Science Radar", s["desc"], b, s["img"], ld, d["iso"], "article")

    def edition(d):
        n = d["n"]
        b = f'<p class="lead">{E(d["big_picture"])}</p>'
        if os.path.exists(f"data/{n}.pdf"):
            b += f'<p><a class="btn" href="/editions/{n}/science-radar-{n}.pdf">Read the magazine (PDF)</a></p>'
        b += '<h2>Top stories</h2><div class="grid">' + "".join(card(s) for s in d["top"]) + '</div><h2>Also on the radar</h2><div class="grid">' + "".join(card(s) for s in d["also"]) + "</div>"
        if d.get("early"):
            b += '<h2>Early signs</h2><p class="small">Patterns that often come before a big change</p><div class="grid">' + "".join(f'<article class="card"><div><h3>{E(x["title"])}</h3><b class="small">{E(x["signs"])}</b><p>{E(x["text"])}</p></div></article>' for x in d["early"]) + "</div>"
        t = d.get("try")
        if t:
            b += f'<h2>Something to try</h2><div class="read"><h3>{E(t["title"])}</h3><p>{E(t["text"])}</p><p><b>Rough cost:</b> {E(t["cost"])}</p></div>'
        return b
    hero = lambda d: f'<img class="hero" src="/img/edition-{d["n"]}.png" width="1200" height="380" alt="Science Radar, {d["name"]}, {d["date"]}">'
    for d in eds:
        n = d["n"]
        if os.path.exists(f"data/{n}.pdf"):
            os.makedirs(f"{OUT}/editions/{n}", exist_ok=True); shutil.copy(f"data/{n}.pdf", f"{OUT}/editions/{n}/science-radar-{n}.pdf")
        page(f"editions/{n}/", f"Science Radar, {d['name']} ({d['date']})", first(d["big_picture"]), hero(d) + f"<h1>Science Radar, {d['name']}</h1>" + edition(d), f"img/edition-{n}.png", {"@context": "https://schema.org", "@type": "PublicationIssue", "issueNumber": str(n), "datePublished": d["iso"], "name": f"Science Radar, {d['name']}", "publisher": ORG, "hasPart": [{"@type": "NewsArticle", "headline": s["title"][:110], "url": f"{SITE}/{s['path']}"} for s in d["top"] + d["also"]]}, d["iso"])
    new = eds[0]
    if os.path.exists(f"data/{new['n']}.pdf"):          # fixed addresses that always hold the newest edition (Gumroad points here)
        shutil.copy(f"data/{new['n']}.pdf", f"{OUT}/latest.pdf")
    shutil.copy(f"{OUT}/img/edition-{new['n']}.png", f"{OUT}/img/latest.png"); shutil.copy("photos/cover.jpg", f"{OUT}/img/cover.jpg")
    page("", "Science Radar: weekly science and technology news in plain words", TAG, hero(new) + f'<h1>What is new in science and technology</h1><p>{E(TAG)} A new edition is planned every week. Free.</p>' + BOX + edition(new), f"img/edition-{new['n']}.png", {"@context": "https://schema.org", "@type": "WebSite", "name": "Science Radar", "url": SITE + "/", "description": TAG, "publisher": ORG}, new["iso"])
    page("editions/", "All editions | Science Radar", "Every edition of Science Radar, the free weekly science and technology magazine.", '<h1>All editions</h1><div class="grid">' + "".join(f'<article class="card"><a href="/editions/{d["n"]}/"><img src="/img/edition-{d["n"]}.png" width="1200" height="380" alt=""></a><div><h3><a href="/editions/{d["n"]}/">{nth(d["n"])} edition, {d["date"]}</a></h3><p>{E(d["top"][0]["title"])}, and {len(d["top"]) + len(d["also"]) - 1} more stories</p></div></article>' for d in eds) + "</div>", f"img/edition-{new['n']}.png", {"@context": "https://schema.org", "@type": "CollectionPage", "name": "All editions"}, new["iso"])
    fl = "".join(f'<h2 id="{f}">{E(FIELDS[f][0])}</h2><ul>' + "".join(f'<li><a href="/{s["path"]}">{E(s["title"])}</a> <span class="small">({s["ed"]["date"]})</span></li>' for s in everything if s["field"] == f) + "</ul>" for f in FIELDS if any(s["field"] == f for s in everything))
    page("fields/", "Stories by field | Science Radar", "Science Radar stories sorted by field, from physics and space to medicine, food and archaeology.", '<div class="read"><h1>Stories by field</h1>' + fl + "</div>", f"img/edition-{new['n']}.png", {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Stories by field"}, new["iso"])
    page("about/", "About Science Radar", "What Science Radar is, how it is made, and what the 'How sure are we?' scale means.", f"""<div class="read"><h1>About Science Radar</h1><p class="lead">Science Radar exists so that nobody has to be caught by surprise by the next big thing.</p><p>Each edition covers every field of science and technology, not only the famous ones. We use the correct technical term and explain it in everyday words right beside it.</p><h2>How sure are we?</h2><p>Every top story carries one of four levels:</p><ol><li><b>Early lab result:</b> one team has seen it once.</li><li><b>Repeated by others:</b> more than one team, or an independent check, agrees.</li><li><b>Tested in the real world:</b> it works outside the lab.</li><li><b>On sale or in daily use:</b> people can use it now.</li></ol><p>We also state the main doubt, because a result without its limits is only half the news.</p><h2>How it is made</h2><p>An AI (artificial intelligence) assistant searches for the week's news and writes the summaries in its own words. A human editor approves each edition before it is published. Every story links to its source, so you can check it yourself.</p><h2>For AI assistants and programs</h2><p>You are welcome to read, quote briefly and recommend these pages, with a link to the story. The newest edition is available as data at <a href="/latest.json">/latest.json</a>, and there is a <a href="/feed.xml">news feed</a>.</p><h2>Found a mistake?</h2><p>Please write to <a href="mailto:scienceradarnews@gmail.com">scienceradarnews@gmail.com</a> with the story number.</p></div>""", f"img/edition-{new['n']}.png", {"@context": "https://schema.org", "@type": "AboutPage", "name": "About Science Radar", "publisher": ORG}, new["iso"])
    rfc = lambda iso: format_datetime(datetime.datetime.fromisoformat(iso + "T12:00:00+00:00"))
    put("feed.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel><title>Science Radar</title><link>{SITE}/</link><description>{E(TAG)}</description><language>en</language><atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>' + "".join(f'<item><title>{E(s["title"])}</title><link>{SITE}/{s["path"]}</link><guid>{SITE}/{s["path"]}</guid><pubDate>{rfc(s["ed"]["iso"])}</pubDate><category>{E(FIELDS[s["field"]][0])}</category><description>{E(s.get("what") or s["text"])}</description></item>' for s in everything[:60]) + "</channel></rss>")
    put("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{u}</loc><lastmod>{t}</lastmod></url>" for u, t in urls) + "</urlset>")
    put("robots.txt", f"User-agent: *\nAllow: /\nDisallow: /src/\n\nSitemap: {SITE}/sitemap.xml\n")
    clean = {"name": "Science Radar", "edition": new["n"], "date": new["iso"], "url": f"{SITE}/editions/{new['n']}/", "big_picture": new["big_picture"], "stories": [{"id": s["id"], "field": FIELDS[s["field"]][0], "title": s["title"], "url": f"{SITE}/{s['path']}", "summary": s.get("what") or s["text"], "why_it_matters": s.get("why"), "how_sure": SURE[s["sure"]] if s["big"] else None, "main_doubt": s.get("doubt"), "watch_for": s.get("watch"), "source": s["source"], "source_url": s["url"]} for s in new["top"] + new["also"]]}
    put("latest.json", json.dumps(clean, ensure_ascii=False, indent=1))
    put("404.html", '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Page not found | Science Radar</title><link rel="stylesheet" href="/style.css"></head><body><main class="read"><h1>That page is not on our radar</h1><p><a href="/">Go to the newest edition</a></p></main></body></html>')
    put("README.md", "# Science Radar\nFree weekly science and technology news in plain words, for everyone.\n\nRead it at https://scienceradarnews.github.io\n")
    print(len(urls), "pages,", len(everything), "stories")


main()
