#!/usr/bin/env python3
"""Find good two-word .com names among the tens of thousands that drop every day.

  pip install wordfreq english-words
  python3 drop_finder.py                    # names dropping tomorrow (free, no key)
  python3 drop_finder.py today yesterday    # dropping today / already released yesterday
  python3 drop_finder.py mylist.txt         # any text, CSV or ZIP that contains .com names

Free lists: https://pendingdelete.net/datasets (scripts welcome, once a day is plenty).
Steps: keep two real English words -> score -> count other extensions of the same
name in use (possible buyers) -> registry status (RDAP) -> CSV.
"""
import argparse, concurrent.futures as cf, csv, io, json, os, re, sys, tempfile, time, urllib.error, urllib.request, zipfile

from english_words import get_english_words_set
from wordfreq import zipf_frequency

TRADE = set("""academy advisors agency analytics animation architects bakery barber billing biotech brands builders
cabinets capital care carpentry catering chemical clean cleaners cleaning clinic cloud coaching coffee compute concrete
construction consulting contractors counseling creative cyber dental design diagnostics digital drone electric energy
engineering equine equity events exteriors fiber finance fitness flooring foods foundation fuel gallery garden goods grid
group health holdings home homes hospice hydrogen imaging industries insurance interiors joinery kitchens labs landscape
law learning legal lending lighting logistics management marketing materials media medical mentors metals midwifery
montessori motors nutrition oncology optics outfitters painting partners pharma physio planning plumbing power print
properties property realty recovery recruiting renovation research robotics roofing security semiconductor senior solar
solutions space staffing storage studio supply surgical surveying systems tech therapy timber tools trading training
transport travel ventures water wealth wellness works workshop""".split())
BAD = set("""porn sex sexy xxx nude escort casino bet bets betting poker slot slots viagra cialis hentai fuck shit ass
adult cam cams torrent crack hack pfizer tesla adobe amazon google facebook instagram youtube netflix hulu disney nike
adidas apple microsoft intuit honda toyota ford bmw chevrolet buick fifa olympic pokemon lego gucci chanel rolex samsung
sony nintendo marvel hallmark walmart costco starbucks uber airbnb paypal visa mastercard tiktok twitter whatsapp openai
chatgpt claude nvidia the and for with from this that your our you are was not all com www http islam jesus allah""".split())
LISTS = {"tomorrow": "dropping/tomorrow", "today": "dropping/today", "yesterday": "dropped/yesterday"}
# lower-case entries only, so first names, surnames and places are left out
WORDS = {w for w in get_english_words_set(["web2", "gcide"]) if w.isalpha() and w.islower()} | TRADE
FAILED = []
UA = {"User-Agent": "Mozilla/5.0 drop-finder"}


def fetch(url, timeout=10):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def text_of(raw):
    if raw[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(raw))
        return "\n".join(z.read(n).decode("utf-8", "replace") for n in z.namelist())
    return raw.decode("utf-8", "replace")


def is_word(w):
    if w in BAD or len(w) < 3:
        return False
    known = w in WORDS or (w.endswith("s") and w[:-1] in WORDS and len(w) > 4)
    return known and zipf_frequency(w, "en") >= (3.8 if len(w) == 3 else 2.6)


def split(name):
    """lower-case name without .com -> its best two English words, or None"""
    cuts = [(name[:i], name[i:]) for i in range(3, len(name) - 2)]
    cuts = [c for c in cuts if is_word(c[0]) and is_word(c[1])]
    return max(cuts, key=lambda c: min(zipf_frequency(w, "en") for w in c), default=None)


def score(words):
    a, b = words
    n = len(a + b)
    s = sum(min(zipf_frequency(w, "en"), 5.0) for w in words)
    s += 5 if b in TRADE else 0
    s -= 2 if a in TRADE and b not in TRADE else 0
    s -= max(0, n - 13) * 0.35
    s -= 1.5 if b.endswith(("ing", "ed", "ly")) and b not in TRADE else 0
    return round(s, 2)


def status(domain):
    for i in range(4):
        try:
            j = json.loads(fetch("https://rdap.verisign.com/com/v1/domain/" + domain))
            st = " ".join(j.get("status", []))
            for key in ("pending delete", "redemption period"):
                if key in st:
                    return key
            new = [e["eventDate"][:10] for e in j.get("events", []) if e["eventAction"] == "registration"]
            return "registered " + "".join(new)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return "AVAILABLE"
        except Exception:
            pass
        time.sleep(1 + i)
    return "unknown"


def in_use(domain, tlds=("net", "org", "co", "io", "ai", "co.uk", "com.au", "ca", "de", "us")):
    """Other extensions of the same name with DNS: a rough count of possible buyers."""
    base, hits = domain[:-4], []
    for t in tlds:
        try:
            if json.loads(fetch(f"https://dns.google/resolve?type=NS&name={base}.{t}", 6)).get("Answer"):
                hits.append(t)
        except Exception:
            FAILED.append(f"{base}.{t}")  # not counted as a buyer, but reported at the end
    return hits


def load(source):
    if source not in LISTS:
        return text_of(open(source, "rb").read())
    cache = os.path.join(tempfile.gettempdir(), f"drops-{source}-{time.strftime('%Y-%m-%d', time.gmtime())}.csv")
    if not os.path.exists(cache):
        data = fetch(f"https://pendingdelete.net/datasets/com/{LISTS[source]}.csv", 60)
        with open(cache, "wb") as f:
            f.write(data)
    return text_of(open(cache, "rb").read())


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("sources", nargs="*", default=["tomorrow"], help="tomorrow, today, yesterday or file names")
    p.add_argument("--check", type=int, default=300, help="how many names to keep")
    p.add_argument("--out", default="drops.csv")
    a = p.parse_args()
    raw = "\n".join(load(s) for s in a.sources).lower()
    names = set(re.findall(r"(?<![\w.-])([a-z0-9-]+)\.com(?![\w.-])", raw))
    if not names:
        sys.exit("no .com names found")
    good = []
    for n in names:
        if n.isalpha() and 7 <= len(n) <= 22 and (w := split(n)):
            good.append((score(w), "".join(x.capitalize() for x in w) + ".com"))
    good.sort(key=lambda x: (-x[0], x[1]))
    print(f"{len(names)} .com names -> {len(good)} two-word names", flush=True)
    with cf.ThreadPoolExecutor(70) as ex:  # quick look at every name, then a full look at the ones in use
        first = list(ex.map(lambda x: in_use(x[1].lower(), ("net", "org")), good))
        used = [g for g, u in zip(good, first) if u]
        full = dict(zip((d for _, d in used), ex.map(lambda x: in_use(x[1].lower()), used)))
    best = sorted(((round(s + 2.5 * min(len(full.get(d, [])), 5), 2), d, " ".join(full.get(d, []))) for s, d in good), reverse=True)[: a.check]
    with cf.ThreadPoolExecutor(20) as ex:
        st = list(ex.map(lambda r: status(r[1].lower()), best))
    taken = [f"{d} ({t})" for (_, d, _), t in zip(best, st) if t.startswith("registered")]
    rows = [(s, d, t, len(u.split()), u) for (s, d, u), t in zip(best, st) if not t.startswith("registered")]
    with open(a.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["score", "domain", "status", "other_extensions", "which"])
        w.writerows(rows)
    print(f"{len(rows)} open or about to drop -> {a.out}")
    for r in rows[:40]:
        print(*r)
    if FAILED:
        print(f"WARNING: {len(FAILED)} lookups failed, so some names may show too few extensions")
    if taken:
        print("already taken:", ", ".join(taken[:10]))


if __name__ == "__main__":
    main()
