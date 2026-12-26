"""Sends the newest published edition to the subscribers through Kit (kit.com), the email service. Runs on GitHub, see .github/workflows/send.yml
  python3 send.py          sends the newest edition once: never twice, never an old one, and only when its page is online
  python3 send.py check    proves that the key works; sends nothing
The key is the GitHub secret KIT_API_KEY. It is never printed and never stored in a file."""
import datetime, glob, json, os, sys, time, urllib.error, urllib.request
API, SITE = "https://api.kit.com/v4", "https://scienceradarnews.github.io"
HERE = os.path.dirname(os.path.abspath(__file__))
WAIT, MAX_AGE = 15, 10                       # minutes between approval and sending; days after which an edition is too old to send
now = lambda: datetime.datetime.now(datetime.timezone.utc)


def say(kind, text):                         # shows up on the run's page on GitHub
    print(f"::{kind}::{text}", flush=True)


def stop(text):
    say("error", text); sys.exit(1)


def nth(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def kit(method, path, body=None, tries=3):
    key = os.environ.get("KIT_API_KEY", "").strip()
    if not key: stop("The Kit key is not set yet (GitHub secret KIT_API_KEY).")
    for t in range(tries):
        r = urllib.request.Request(API + path, method=method, data=None if body is None else json.dumps(body).encode(), headers={"X-Kit-Api-Key": key, "Content-Type": "application/json", "Accept": "application/json", "User-Agent": "ScienceRadar/1.0"})
        try:
            with urllib.request.urlopen(r, timeout=60) as a:
                x = a.read(); return json.loads(x) if x else {}
        except urllib.error.HTTPError as e:
            text = e.read().decode("utf-8", "replace")[:300].replace("\n", " ")
            if e.code in (429, 500, 502, 503, 504) and method == "GET" and t < tries - 1: time.sleep(20); continue
            stop(f"Kit answered {e.code} to {method} {path.split('?')[0]}: {text}")
        except OSError as e:
            if method == "GET" and t < tries - 1: time.sleep(20); continue
            stop(f"Kit could not be reached for {method} {path.split('?')[0]}: {e}")     # a POST is never repeated: it may have worked


def broadcasts():
    out, after = [], ""
    while True:
        a = kit("GET", "/broadcasts?per_page=100" + after)
        out += a.get("broadcasts", []); p = a.get("pagination") or {}
        if not p.get("has_next_page"): return out
        after = "&after=" + p["end_cursor"]


def went_out(b):                             # sent, being sent or planned; a plain draft does not count
    return bool(b.get("send_at")) or (b.get("status") or "draft").lower() != "draft"


def create(subject, content, send_at, preview=""):
    return kit("POST", "/broadcasts", {"subject": subject, "content": content, "description": "Science Radar, sent automatically", "public": False, "published_at": None, "send_at": send_at, "preview_text": preview, "subscriber_filter": []})["broadcast"]


def online(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "ScienceRadar/1.0"}), timeout=30) as a: return a.status == 200
    except OSError: return False


def newest():
    d = max((json.load(open(p, encoding="utf-8")) for p in glob.glob(os.path.join(HERE, "data", "*.json"))), key=lambda d: int(d["edition"]))
    n = int(d["edition"]); return d, n, open(os.path.join(HERE, "data", f"{n}.kit.html"), encoding="utf-8").read()


def send():
    d, n, html = newest(); name = f"Science Radar, {nth(n)} edition:"
    age = (now().date() - datetime.datetime.strptime(d["date"], "%B %d, %Y").date()).days
    if any((b.get("subject") or "").startswith(name) and went_out(b) for b in broadcasts()): return say("notice", f"The {nth(n)} edition was already sent. Nothing to do.")
    if age > MAX_AGE: return say("warning", f"The {nth(n)} edition is {age} days old. Not sent.")
    if len(html) < 3000 or "cid:" in html or SITE not in html: stop("The email of this edition looks incomplete. Not sent.")
    for t in range(20):
        if online(f"{SITE}/editions/{n}/") and online(f"{SITE}/img/edition-{n}.png"): break
        time.sleep(30)
    else: stop("The edition is not online yet. Not sent.")
    at = (now() + datetime.timedelta(minutes=WAIT)).strftime("%Y-%m-%dT%H:%M:%SZ")
    b = create(f"{name} {d['top'][0]['title']}", html, at, d["top"][0]["title"])
    if not b.get("send_at"): stop("Kit saved the edition only as a draft. Open kit.com, Broadcasts, and send it there.")
    say("notice", f"The {nth(n)} edition goes out to all subscribers at {b['send_at']} (number {b['id']}).")


def check():
    bs = broadcasts(); say("notice", "Kit answers. " + "; ".join(f"{(b.get('subject') or '')[:40]} = {b.get('status')}, send_at {'yes' if b.get('send_at') else 'no'}" for b in bs[:8]))
    d, n, html = newest()
    far = (now() + datetime.timedelta(days=300)).strftime("%Y-%m-%dT%H:%M:%SZ")
    b = create("TEST of the automatic sending (deleted at once)", html, far)
    back = kit("GET", f"/broadcasts/{b['id']}")["broadcast"]
    kit("DELETE", f"/broadcasts/{b['id']}")
    gone = not any(x["id"] == b["id"] for x in broadcasts())
    ok = bool(back.get("send_at")) and gone and "scienceradarnews" in (back.get("content") or "")
    say("notice", f"Planned sending accepted: {bool(back.get('send_at'))}. Sender: {back.get('email_address')}. Template: {(back.get('email_template') or {}).get('name')}. Goes to: {json.dumps(back.get('subscriber_filter'))[:200]}. Test deleted: {gone}.")
    if not ok: stop("The check did not pass. Look in Kit under Broadcasts for a leftover TEST and delete it.")
    say("notice", "ALL GOOD: automatic sending is ready.")


if __name__ == "__main__":
    check() if sys.argv[1:] == ["check"] else send()
