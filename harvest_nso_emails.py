#!/usr/bin/env python3
"""
Harvest publicly published contact emails from National Statistics Office (NSO) websites.

Input : none needed (a built-in list of 53 NSO websites is used), or optionally a spreadsheet/CSV with
        "Country" and "Website" columns.
Output: nso_emails_found.csv   one row per (country, email) with where it was seen
        nso_site_status.csv    one row per country: ok / no email found / blocked by robots.txt / error

Behaviour (deliberately polite):
  * identifies itself with a User-Agent and respects robots.txt (pages disallowed are skipped and reported)
  * waits --delay seconds between requests to the same site, and fetches at most --max-pages pages per site
  * only follows links on the same host that look like contact / about pages
  * decodes the usual email obfuscations on public pages (Cloudflare data-cfemail, "name [at] domain [dot] org")
  * keeps only institutional-looking addresses by default (generic mailboxes such as info@, contact@, dg@);
    personal-looking addresses are listed but flagged, or dropped with --generic-only

Usage:
  python harvest_nso_emails.py                      # built-in list, no input file needed
  python harvest_nso_emails.py African_NSO_Contacts.xlsx
  python harvest_nso_emails.py African_NSO_Contacts.xlsx --only Ghana Uganda --max-pages 8
  python harvest_nso_emails.py African_NSO_Contacts.xlsx --render        # JavaScript-heavy sites (needs Playwright)

Install: pip install requests beautifulsoup4 openpyxl   (and for --render: pip install playwright && playwright install chromium)
"""
import argparse
import csv
import html
import re
import sys
import time
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

USER_AGENT = "NSO-contact-research/1.0 (institutional contact lookup for a UN training survey; polite crawler)"
CONTACT_HINTS = re.compile(
    r"contact|contacts|contactez|nous-contacter|contacto|contato|fale|about|a-propos|apropos|"
    r"acerca|sobre|who-we-are|footer|reach|get-in-touch|feedback|help|اتصل|تواصل|عن",
    re.I,
)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}")
OBFUSCATED_RE = re.compile(
    r"([A-Za-z0-9._%+\-]+)\s*(?:\[|\(|\{)?\s*(?:at|AT|arobase|@)\s*(?:\]|\)|\})?\s*"
    r"([A-Za-z0-9\-]+(?:\s*(?:\[|\(|\{)?\s*(?:dot|DOT|point|\.)\s*(?:\]|\)|\})?\s*[A-Za-z0-9\-]+)+)"
)
BAD_SUFFIX = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css", ".js")
GENERIC = {
    "info", "infos", "contact", "contacts", "contactus", "enquiries", "inquiries", "enquiry", "mail", "office",
    "admin", "secretariat", "secretary", "dg", "director", "directorgeneral", "sg", "statgeneral", "geral",
    "stats", "statistics", "stat", "statistiques", "data", "dissemination", "publications", "communication",
    "comm", "press", "media", "pr", "feedback", "helpdesk", "support", "registry", "reception", "direction",
    "presidence", "president", "ons", "ins", "nbs", "nso", "bureau",
}


def cf_decode(hexstr: str) -> str:
    """Decode a Cloudflare data-cfemail value (public-page email protection)."""
    key = int(hexstr[:2], 16)
    return "".join(chr(int(hexstr[i:i + 2], 16) ^ key) for i in range(2, len(hexstr), 2))


def extract_emails(page_html: str):
    soup = BeautifulSoup(page_html, "html.parser")
    found = set()
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if href.lower().startswith("mailto:"):
            for part in re.split(r"[;,]", html.unescape(href[7:]).split("?")[0]):
                part = part.strip()
                if EMAIL_RE.fullmatch(part):
                    found.add(part)
    for tag in soup.find_all(attrs={"data-cfemail": True}):
        try:
            e = cf_decode(tag["data-cfemail"])
            if EMAIL_RE.fullmatch(e):
                found.add(e)
        except ValueError:
            pass
    for a in soup.find_all("a", href=re.compile(r"/cdn-cgi/l/email-protection#", re.I)):
        try:
            e = cf_decode(a["href"].split("#", 1)[1])
            if EMAIL_RE.fullmatch(e):
                found.add(e)
        except (ValueError, IndexError):
            pass
    text = soup.get_text(" ", strip=True)
    found.update(EMAIL_RE.findall(text))
    for m in OBFUSCATED_RE.finditer(text):
        domain = re.sub(r"\s*(?:\[|\(|\{)?\s*(?:dot|DOT|point)\s*(?:\]|\)|\})?\s*", ".", m.group(2))
        domain = re.sub(r"\s+", "", domain)
        cand = f"{m.group(1)}@{domain}"
        if EMAIL_RE.fullmatch(cand):
            found.add(cand)
    return {e for e in found if not e.lower().endswith(BAD_SUFFIX) and "example" not in e.lower()
            and "yourdomain" not in e.lower() and "sentry" not in e.lower()}


def classify(email: str, site_host: str):
    local, _, domain = email.lower().partition("@")
    base = re.sub(r"[._\-0-9]+", "", local)
    kind = "generic" if (local in GENERIC or base in GENERIC) else "named/personal?"
    site_root = ".".join(site_host.lower().split(".")[-2:])
    same = domain == site_host.lower() or domain.endswith("." + site_host.lower()) or domain.endswith(site_root)
    free = domain in {"gmail.com", "yahoo.com", "yahoo.fr", "hotmail.com", "outlook.com", "live.com", "moov.mg"}
    return kind, ("same-domain" if same else ("free-mail" if free else "other-domain"))


class Fetcher:
    def __init__(self, delay: float, timeout: int, render: bool):
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "en,fr;q=0.8,pt;q=0.6,es;q=0.5"})
        self.delay, self.timeout, self.render = delay, timeout, render
        self.last = {}
        self.robots = {}
        self.pw = self.browser = None
        if render:
            from playwright.sync_api import sync_playwright
            self.pw = sync_playwright().start()
            self.browser = self.pw.chromium.launch()

    def close(self):
        if self.browser:
            self.browser.close()
            self.pw.stop()

    def allowed(self, url: str) -> bool:
        p = urlparse(url)
        root = f"{p.scheme}://{p.netloc}"
        if root not in self.robots:
            rp = RobotFileParser()
            try:
                r = self.s.get(root + "/robots.txt", timeout=self.timeout)
                if r.status_code >= 400:
                    rp.parse([])  # no robots.txt (or error): everything allowed
                else:
                    rp.parse(r.text.splitlines())
            except requests.RequestException:
                rp.parse([])
            self.robots[root] = rp
        return self.robots[root].can_fetch(USER_AGENT, url)

    def wait(self, host: str):
        gap = time.time() - self.last.get(host, 0)
        if gap < self.delay:
            time.sleep(self.delay - gap)
        self.last[host] = time.time()

    def get(self, url: str):
        host = urlparse(url).netloc
        self.wait(host)
        if self.render:
            page = self.browser.new_page(user_agent=USER_AGENT)
            try:
                page.goto(url, wait_until="networkidle", timeout=self.timeout * 1000)
                return page.url, page.content()
            finally:
                page.close()
        r = self.s.get(url, timeout=self.timeout, allow_redirects=True)
        r.raise_for_status()
        if "html" not in r.headers.get("Content-Type", "html").lower():
            raise ValueError("not HTML")
        return r.url, r.text


def candidate_links(base_url: str, page_html: str, host: str):
    soup = BeautifulSoup(page_html, "html.parser")
    out = []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith(("mailto:", "tel:", "javascript:", "#")):
            continue
        full = urljoin(base_url, href).split("#")[0]
        pu = urlparse(full)
        if pu.netloc.lower().removeprefix("www.") != host.lower().removeprefix("www."):
            continue
        if re.search(r"\.(pdf|docx?|xlsx?|zip|png|jpe?g|gif)$", pu.path, re.I):
            continue
        if CONTACT_HINTS.search(a.get_text(" ", strip=True)) or CONTACT_HINTS.search(pu.path):
            out.append(full)
    seen, uniq = set(), []
    for u in sorted(out, key=lambda x: (0 if re.search(r"contact", x, re.I) else 1, len(x))):
        if u not in seen:
            seen.add(u)
            uniq.append(u)
    return uniq


def harvest_site(f: Fetcher, country: str, site: str, max_pages: int):
    if not site.startswith("http"):
        site = "https://" + site
    host = urlparse(site).netloc
    rows, status, queue, visited, blocked, errors = [], "", [site], set(), 0, []
    # also try common contact paths
    for path in ("/contact", "/contact-us", "/contacts", "/contactez-nous", "/contacto", "/about"):
        queue.append(urljoin(site, path))
    pages = 0
    while queue and pages < max_pages:
        url = queue.pop(0)
        if url in visited:
            continue
        visited.add(url)
        if not f.allowed(url):
            blocked += 1
            continue
        try:
            final, body = f.get(url)
        except Exception as e:  # network errors, 404s on guessed paths, etc.
            if url == site or url.rstrip("/") == site.rstrip("/"):
                errors.append(f"{type(e).__name__}: {str(e)[:80]}")
            continue
        pages += 1
        for e in extract_emails(body):
            kind, dom = classify(e, host)
            rows.append(dict(country=country, email=e, kind=kind, domain=dom, found_on=final))
        if pages == 1:
            queue = candidate_links(final, body, urlparse(final).netloc)[:max_pages] + queue
    if rows:
        status = "ok"
    elif blocked and not pages:
        status = "blocked by robots.txt (check manually in a browser)"
    elif errors and not pages:
        status = "error: " + errors[0]
    else:
        status = "no email found on fetched pages (try --render or check manually)"
    return rows, dict(country=country, website=site, pages_fetched=pages, blocked_by_robots=blocked, status=status)


BUILT_IN_SITES = [
    ('Algeria', 'https://www.ons.dz'),
    ('Egypt', 'https://www.capmas.gov.eg'),
    ('Libya', 'https://bsc.ly'),
    ('Morocco', 'https://www.hcp.ma'),
    ('Tunisia', 'https://www.ins.tn'),
    ('Sudan', 'http://cbs.gov.sd'),
    ('Mauritania', 'https://ansade.mr'),
    ('Djibouti', 'https://www.instad.dj'),
    ('Somalia', 'https://www.nbs.gov.so'),
    ('Ethiopia', 'https://ess.gov.et'),
    ('Kenya', 'https://www.knbs.or.ke'),
    ('Uganda', 'https://www.ubos.org'),
    ('Tanzania', 'https://www.nbs.go.tz'),
    ('Rwanda', 'https://www.statistics.gov.rw'),
    ('Burundi', 'https://www.insbu.bi'),
    ('South Sudan', 'https://www.nbs.gov.ss'),
    ('Seychelles', 'https://www.nbs.gov.sc'),
    ('South Africa', 'https://www.statssa.gov.za'),
    ('Namibia', 'https://nsa.org.na'),
    ('Botswana', 'https://www.statsbots.org.bw'),
    ('Zimbabwe', 'https://www.zimstat.co.zw'),
    ('Zambia', 'https://www.zamstats.gov.zm'),
    ('Malawi', 'https://nsomalawi.mw'),
    ('Mozambique', 'http://www.ine.gov.mz'),
    ('Lesotho', 'http://www.bos.gov.ls'),
    ('Eswatini', 'http://www.gov.sz'),
    ('Angola', 'https://www.ine.gov.ao'),
    ('Cameroon', 'https://ins-cameroun.cm'),
    ('Chad', 'https://www.inseed.td'),
    ('Central African Republic', 'https://www.icasees.org'),
    ('Congo (Republic of the)', 'https://ins-congo.cg'),
    ('Democratic Republic of the Congo', 'https://insrdc.cd'),
    ('Gabon', 'https://new.instatgabon.org'),
    ('Equatorial Guinea', 'https://inege.org'),
    ('São Tomé and Príncipe', 'https://www.ine.st'),
    ('Madagascar', 'https://www.instat.mg'),
    ('Comoros', 'https://www.inseed-comores.org'),
    ('Mauritius', 'https://statsmauritius.govmu.org'),
    ('Benin', 'https://instad.bj'),
    ('Burkina Faso', 'https://www.insd.bf'),
    ('Cabo Verde', 'https://www.ine.cv'),
    ("Côte d'Ivoire", 'https://www.anstat.ci'),
    ('Gambia', 'https://www.gbosdata.org'),
    ('Ghana', 'https://statsghana.gov.gh'),
    ('Guinea', 'https://stat-guinee.org'),
    ('Guinea-Bissau', 'https://www.stat-guinebissau.com'),
    ('Liberia', 'https://lisgis.gov.lr'),
    ('Mali', 'https://www.instat-mali.org'),
    ('Niger', 'https://www.stat-niger.org'),
    ('Nigeria', 'https://nigerianstat.gov.ng'),
    ('Senegal', 'https://www.ansd.sn'),
    ('Sierra Leone', 'https://statistics.sl'),
    ('Togo', 'https://inseed.tg'),
]


def load_sites(path: str):
    if path.lower().endswith((".xlsx", ".xlsm")):
        import openpyxl
        wb = openpyxl.load_workbook(path, data_only=True)
        ws = wb["NSO contacts"] if "NSO contacts" in wb.sheetnames else wb.active
        head = [c.value for c in ws[1]]
        ci, wi = head.index("Country"), head.index("Website")
        return [(r[ci], r[wi]) for r in ws.iter_rows(min_row=2, values_only=True) if r[ci] and r[wi]]
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return [(r["Country"], r["Website"]) for r in csv.DictReader(fh) if r.get("Country") and r.get("Website")]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", nargs="?", default=None,
                    help="optional spreadsheet or CSV with Country and Website columns; if omitted, the built-in list of NSO websites is used")
    ap.add_argument("--only", nargs="*", help="limit to these country names")
    ap.add_argument("--max-pages", type=int, default=6)
    ap.add_argument("--delay", type=float, default=2.0, help="seconds between requests to the same site")
    ap.add_argument("--timeout", type=int, default=20)
    ap.add_argument("--render", action="store_true", help="render pages with Playwright (JavaScript sites)")
    ap.add_argument("--generic-only", action="store_true", help="drop addresses that look personal")
    ap.add_argument("--out", default="nso_emails_found.csv")
    ap.add_argument("--status-out", default="nso_site_status.csv")
    a = ap.parse_args()

    import os
    if a.input is None:
        sites = list(BUILT_IN_SITES)
    elif not os.path.exists(a.input):
        sys.exit(f"Input file not found: {a.input}")
    else:
        sites = load_sites(a.input)
    if a.only:
        want = {c.lower() for c in a.only}
        sites = [s for s in sites if s[0].lower() in want]
    f = Fetcher(a.delay, a.timeout, a.render)
    all_rows, statuses = [], []
    try:
        for i, (country, site) in enumerate(sites, 1):
            print(f"[{i}/{len(sites)}] {country}: {site}", file=sys.stderr)
            rows, st = harvest_site(f, country, site, a.max_pages)
            if a.generic_only:
                rows = [r for r in rows if r["kind"] == "generic"]
            seen, dedup = set(), []
            for r in rows:
                if r["email"].lower() not in seen:
                    seen.add(r["email"].lower())
                    dedup.append(r)
            all_rows += dedup
            st["emails_found"] = len(dedup)
            statuses.append(st)
            print(f"    -> {len(dedup)} email(s); {st['status']}", file=sys.stderr)
    finally:
        f.close()
    with open(a.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["country", "email", "kind", "domain", "found_on"])
        w.writeheader()
        w.writerows(all_rows)
    with open(a.status_out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["country", "website", "pages_fetched", "blocked_by_robots", "emails_found", "status"])
        w.writeheader()
        w.writerows(statuses)
    print(f"Done: {len(all_rows)} addresses from {len(sites)} sites -> {a.out}, {a.status_out}", file=sys.stderr)


if __name__ == "__main__":
    main()
