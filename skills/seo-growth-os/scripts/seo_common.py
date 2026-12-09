#!/usr/bin/env python3
"""Shared helpers for the SEO Growth OS scripts (standard library only).

Not a command-line tool: the other scripts in this folder import it.
Covers: Turkish-safe text folding, locale-tolerant number parsing, reading
Search Console exports (CSV with any common delimiter, the CSV zip that
Search Console downloads, or XLSX), CTR curves, SERP pixel widths, a
Google-style robots.txt evaluator and a polite HTTP fetcher.
"""
from __future__ import annotations

import csv
import gzip
import http.client
import io
import math
import re
import socket
import ssl
import threading
import time
import unicodedata
import urllib.error
import urllib.request
import zipfile
import zlib
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit
from xml.etree import ElementTree as ET

DEFAULT_UA = "SEOGrowthOS-Audit/1.0 (+site audit authorized by the site owner)"

# ---------------------------------------------------------------------------
# Text folding: case- and accent-insensitive, safe for Turkish dotted/dotless i
# ---------------------------------------------------------------------------

_TR_I = str.maketrans({"ı": "i", "İ": "i", "I": "i"})


def fold(text) -> str:
    """'Tıklamalar' -> 'tiklamalar', 'GÖSTERİMLER' -> 'gosterimler'."""
    if text is None:
        return ""
    s = str(text).translate(_TR_I)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return " ".join(s.lower().split())


# ---------------------------------------------------------------------------
# Number parsing (handles 1.234 / 1,234 / 4,5 / %3,21 / 3.21%)
# ---------------------------------------------------------------------------

_EMPTY = {"", "-", "--", "—", "n/a", "na", "null", "none", "nan"}


def parse_number(raw, kind: str = "float"):
    """Parse a number from an export cell.

    kind='int'    counts; '.' or ',' followed by groups of three digits are thousands separators
    kind='amount' money or volume: like 'float', but 1.850 or 1,850 means one thousand eight hundred fifty
    kind='float'  decimals; a single ',' is treated as a decimal comma
    kind='pct'    returns a fraction (3.21% -> 0.0321; 0.0321 stays 0.0321)
    """
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        value = float(raw)
        if kind == "pct" and value > 1:
            value /= 100.0
        return value
    s = str(raw).strip().replace(" ", "").replace(" ", "").replace(" ", "")
    if s.lower() in _EMPTY:
        return None
    is_pct = "%" in s
    s = s.replace("%", "")
    if kind == "int":
        if re.fullmatch(r"[+-]?\d{1,3}([.,]\d{3})+", s):
            s = re.sub(r"[.,]", "", s)
        else:
            s = s.replace(",", ".")
    else:
        if kind == "amount" and re.fullmatch(r"[+-]?\d{1,3}([.,]\d{3})+", s):
            s = re.sub(r"[.,]", "", s)
        if "," in s and "." in s:
            if s.rfind(",") > s.rfind("."):
                s = s.replace(".", "").replace(",", ".")
            else:
                s = s.replace(",", "")
        elif "," in s:
            s = s.replace(",", ".")
    try:
        value = float(s)
    except ValueError:
        return None
    if kind == "pct" and (is_pct or value > 1):
        value /= 100.0
    return value


# ---------------------------------------------------------------------------
# Reading tables: CSV/TSV (any common delimiter), Search Console CSV zip, XLSX
# ---------------------------------------------------------------------------

def _decode(data: bytes) -> str:
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16")
    for enc in ("utf-8-sig", "cp1254", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _rows_from_text(text: str) -> list[list[str]]:
    first = next((ln for ln in text.splitlines() if ln.strip()), "")
    counts = {d: first.count(d) for d in (",", ";", "\t")}
    delimiter = max(counts, key=counts.get) if max(counts.values()) > 0 else ","
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    return [row for row in reader if any(cell.strip() for cell in row)]


_XNS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}


def _col_index(ref: str) -> int:
    n = 0
    for ch in ref:
        if ch.isalpha():
            n = n * 26 + (ord(ch.upper()) - 64)
    return max(n - 1, 0)


def _pick(names: list[str], hints) -> str | None:
    if hints:
        for name in names:
            folded = fold(name)
            if any(h in folded for h in hints):
                return name
    return None


def read_xlsx_rows(path, hints=None) -> tuple[str, list[list[str]]]:
    with zipfile.ZipFile(path) as zf:
        workbook = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        targets = {r.get("Id"): r.get("Target", "") for r in rels.findall("rel:Relationship", _XNS)}
        sheets = []
        for sheet in workbook.find("m:sheets", _XNS).findall("m:sheet", _XNS):
            target = targets.get(sheet.get("{%s}id" % _XNS["r"]), "").lstrip("/")
            if not target.startswith("xl/"):
                target = "xl/" + target
            sheets.append((sheet.get("name", ""), target))
        if not sheets:
            raise SystemExit(f"No worksheets found in {path}")
        chosen = _pick([n for n, _ in sheets], hints) or sheets[0][0]
        target = dict(sheets)[chosen]
        shared = []
        if "xl/sharedStrings.xml" in zf.namelist():
            sroot = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sroot.findall("m:si", _XNS):
                shared.append("".join(t.text or "" for t in si.iter("{%s}t" % _XNS["m"])))
        root = ET.fromstring(zf.read(target))
    rows = []
    for row in root.iter("{%s}row" % _XNS["m"]):
        cells = {}
        for c in row.findall("m:c", _XNS):
            idx = _col_index(c.get("r", "A"))
            ctype = c.get("t")
            v = c.find("m:v", _XNS)
            if ctype == "s" and v is not None:
                value = shared[int(v.text)]
            elif ctype == "inlineStr":
                node = c.find("m:is", _XNS)
                value = "".join(t.text or "" for t in node.iter("{%s}t" % _XNS["m"])) if node is not None else ""
            elif ctype == "b":
                value = "TRUE" if v is not None and v.text == "1" else "FALSE"
            else:
                value = v.text if v is not None and v.text is not None else ""
            cells[idx] = value
        if cells:
            rows.append([cells.get(i, "") for i in range(max(cells) + 1)])
    return chosen, rows


TABLE_HINTS = {"query": ("quer", "sorgu"), "page": ("page", "sayfa")}


def read_table(path, prefer: str | None = None) -> tuple[list[str], list[dict], str]:
    """Return (header, rows as dicts, description of what was read)."""
    p = Path(path)
    if not p.exists():
        raise SystemExit(f"Input not found: {p}")
    suffix = p.suffix.lower()
    hints = TABLE_HINTS.get(prefer) if prefer else TABLE_HINTS["query"]
    if suffix == ".xlsx":
        sheet, rows = read_xlsx_rows(p, hints)
        description = f"{p.name} [sheet: {sheet}]"
    elif suffix == ".zip":
        with zipfile.ZipFile(p) as zf:
            members = [m for m in zf.namelist() if m.lower().endswith((".csv", ".tsv", ".txt"))]
            if not members:
                raise SystemExit(f"No CSV files inside {p}")
            chosen = _pick(members, hints) or members[0]
            rows = _rows_from_text(_decode(zf.read(chosen)))
        description = f"{p.name} [{chosen}]"
    else:
        rows = _rows_from_text(_decode(p.read_bytes()))
        description = p.name
    header_idx = next((i for i, r in enumerate(rows) if sum(1 for c in r if str(c).strip()) >= 2), None)
    if header_idx is None:
        return [], [], description
    header = [str(h).strip() for h in rows[header_idx]]
    records = []
    for r in rows[header_idx + 1:]:
        records.append({header[i]: (r[i] if i < len(r) else "") for i in range(len(header))})
    return header, records, description


# ---------------------------------------------------------------------------
# Search Console normalization
# ---------------------------------------------------------------------------

COLUMN_ALIASES = {
    "query": ["query", "queries", "top queries", "search query", "keyword", "keywords", "sorgu", "sorgular",
              "en cok yapilan sorgular", "en populer sorgular", "anahtar kelime", "anahtar kelimeler"],
    "page": ["page", "pages", "top pages", "url", "landing page", "address", "sayfa", "sayfalar",
             "en populer sayfalar", "en cok ziyaret edilen sayfalar", "acilis sayfasi"],
    "clicks": ["clicks", "url clicks", "tiklamalar", "tiklama"],
    "impressions": ["impressions", "gosterimler", "gosterim"],
    "ctr": ["ctr", "url ctr", "to", "tiklama orani"],
    "position": ["position", "avg. position", "average position", "avg position", "avg_position", "konum", "pozisyon",
                 "ortalama konum", "ortalama pozisyon"],
    "date": ["date", "tarih", "day", "gun"],
    "device": ["device", "cihaz", "cihazlar"],
    "country": ["country", "countries", "ulke", "ulkeler"],
}
_HINTS = [
    ("clicks", ("tikla", "click")),
    ("impressions", ("goster", "impression")),
    ("position", ("konum", "position", "pozisyon")),
    ("query", ("sorgu", "query", "keyword", "anahtar")),
    ("page", ("sayfa", "page", "url", "landing")),
]


def map_columns(header: list[str]) -> dict:
    mapping: dict[str, str] = {}
    folded = [(name, fold(name)) for name in header if name]
    for std, aliases in COLUMN_ALIASES.items():
        for name, f in folded:
            if f in aliases and name not in mapping.values():
                mapping[std] = name
                break
    for std, hints in _HINTS:
        if std in mapping:
            continue
        for name, f in folded:
            if name not in mapping.values() and any(h in f for h in hints):
                mapping[std] = name
                break
    return mapping


def load_gsc(path, prefer=None, device=None, country=None) -> tuple[list[dict], dict, str]:
    """Load a Search Console export into records with query, page, clicks, impressions, position."""
    header, rows, description = read_table(path, prefer)
    mapping = map_columns(header)
    raw_position = {"sum_position", "sum_top_position"}
    if fold(mapping.get("position")) in raw_position:
        raise SystemExit("BigQuery position totals require aggregation. Export "
                         "SUM(position_total) / SUM(impressions) + 1 AS avg_position, using "
                         "sum_position for URL data or sum_top_position for site data.")
    if "impressions" not in mapping:
        raise SystemExit(f"No impressions column found in {description}. Columns: {header}")
    if "clicks" not in mapping and "ctr" not in mapping:
        raise SystemExit(f"Need a clicks or CTR column in {description}.")
    for field, value in (("device", device), ("country", country)):
        if value and field not in mapping:
            raise SystemExit(f"Cannot apply --{field}: {description} has no {field} column.")
    dev_f, cty_f = fold(device) if device else None, fold(country) if country else None
    records = []
    for r in rows:
        if dev_f and "device" in mapping and dev_f not in fold(r.get(mapping["device"])):
            continue
        if cty_f and "country" in mapping and cty_f not in fold(r.get(mapping["country"])):
            continue
        impressions = parse_number(r.get(mapping["impressions"]), "int") or 0
        if impressions <= 0:
            continue
        clicks = parse_number(r.get(mapping["clicks"]), "int") if "clicks" in mapping else None
        if clicks is None and "ctr" in mapping:
            ctr = parse_number(r.get(mapping["ctr"]), "pct")
            clicks = round(ctr * impressions) if ctr is not None else None
        if clicks is None:
            raise SystemExit(f"Missing or invalid clicks and CTR on a row with impressions in {description}.")
        records.append({
            "query": (r.get(mapping["query"]) or "").strip() if "query" in mapping else "",
            "page": (r.get(mapping["page"]) or "").strip() if "page" in mapping else "",
            "clicks": int(clicks or 0),
            "impressions": int(impressions),
            "position": parse_number(r.get(mapping["position"]), "float") if "position" in mapping else None,
        })
    return records, mapping, description


def aggregate(records: list[dict], keys=("query", "page")) -> list[dict]:
    """Sum clicks and impressions per key; impression-weighted average position."""
    acc: dict[tuple, list] = {}
    for r in records:
        k = tuple(r[key] for key in keys)
        a = acc.setdefault(k, [0, 0, 0.0, 0])
        a[0] += r["clicks"]
        a[1] += r["impressions"]
        if r.get("position") is not None:
            a[2] += r["position"] * r["impressions"]
            a[3] += r["impressions"]
    out = []
    for k, (clicks, impressions, pos_sum, pos_impr) in acc.items():
        rec = dict(zip(keys, k))
        rec.update({
            "clicks": clicks,
            "impressions": impressions,
            "position": pos_sum / pos_impr if pos_impr else None,
            "ctr": clicks / impressions if impressions else 0.0,
        })
        out.append(rec)
    return out


def strip_accents(text: str) -> str:
    """Remove diacritics but keep case and regex escapes intact ('Akmé' -> 'Akme', 'İ' -> 'I')."""
    s = str(text).translate(str.maketrans({"ı": "i", "İ": "I"}))
    s = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in s if not unicodedata.combining(ch))


def brand_matcher(pattern: str | None):
    """Return a function query -> bool for branded queries (accent- and case-insensitive regex)."""
    if not pattern:
        return lambda q: False
    try:
        rx = re.compile(strip_accents(pattern), re.IGNORECASE)
    except re.error as exc:
        raise SystemExit(f"Invalid --brand regex {pattern!r}: {exc}")
    return lambda q: bool(rx.search(fold(q)))


# ---------------------------------------------------------------------------
# CTR curve
# ---------------------------------------------------------------------------

BUCKETS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11-15", "16-20", "21-30", "31+"]

# Conservative non-branded fallback (fractions). Replace with the site's own curve
# from gsc_opportunities.py whenever data allows.
DEFAULT_CTR_CURVE = {
    "1": 0.26, "2": 0.14, "3": 0.095, "4": 0.068, "5": 0.051, "6": 0.040, "7": 0.032,
    "8": 0.026, "9": 0.022, "10": 0.019, "11-15": 0.011, "16-20": 0.0065, "21-30": 0.0035, "31+": 0.0015,
}


def bucket_of(position) -> str | None:
    if position is None:
        return None
    p = max(1, int(math.floor(float(position) + 0.5)))
    if p <= 10:
        return str(p)
    if p <= 15:
        return "11-15"
    if p <= 20:
        return "16-20"
    if p <= 30:
        return "21-30"
    return "31+"


def ctr_for_position(position, curve: dict | None = None) -> float:
    curve = curve or DEFAULT_CTR_CURVE
    b = bucket_of(position)
    return float(curve.get(b, DEFAULT_CTR_CURVE.get(b, 0.0))) if b else 0.0


# ---------------------------------------------------------------------------
# SERP pixel widths (Arial metrics, units per 1000 em). Approximation of Google's
# desktop rendering: titles about 20 px, descriptions about 14 px.
# ---------------------------------------------------------------------------

TITLE_FONT_PX, DESC_FONT_PX = 20, 14
TITLE_PX_LIMIT, DESC_PX_LIMIT = 580, 920

_W = {" ": 278, "!": 278, '"': 355, "#": 556, "$": 556, "%": 889, "&": 667, "'": 191, "(": 333, ")": 333,
      "*": 389, "+": 584, ",": 278, "-": 333, ".": 278, "/": 278, ":": 278, ";": 278, "<": 584, "=": 584,
      ">": 584, "?": 556, "@": 1015, "[": 278, "\\": 278, "]": 278, "^": 469, "_": 556, "`": 333,
      "{": 334, "|": 260, "}": 334, "~": 584, "ı": 278, "–": 556, "—": 1000, "…": 1000,
      "‘": 222, "’": 222, "“": 333, "”": 333, "•": 350, "·": 278, "₺": 556,
      "€": 556, "©": 737, "®": 737, "™": 1000, "×": 584}
_W.update({d: 556 for d in "0123456789"})
_W.update(dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ",
                   [667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778, 667, 778, 722,
                    667, 611, 722, 667, 944, 667, 667, 611])))
_W.update(dict(zip("abcdefghijklmnopqrstuvwxyz",
                   [556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333,
                    500, 278, 556, 500, 722, 500, 500, 500])))


def _char_width(ch: str) -> int:
    w = _W.get(ch)
    if w is not None:
        return w
    base = unicodedata.normalize("NFKD", ch)[:1]
    if base and base in _W:
        return _W[base]
    if unicodedata.category(ch).startswith("M"):
        return 0
    return 1000 if ord(ch) > 0x2000 else 556


def text_width_px(text: str, font_px: int) -> float:
    return sum(_char_width(ch) for ch in (text or "")) * font_px / 1000.0


def truncate_to_px(text: str, limit_px: float, font_px: int) -> str:
    if text_width_px(text, font_px) <= limit_px:
        return text
    budget = limit_px - text_width_px("…", font_px)
    out, used = [], 0.0
    for ch in text:
        w = _char_width(ch) * font_px / 1000.0
        if used + w > budget:
            break
        out.append(ch)
        used += w
    return "".join(out).rstrip() + "…"


# ---------------------------------------------------------------------------
# robots.txt (RFC 9309 / Google semantics: exact product-token group match, groups
# for the same token combined, longest matching rule wins, allow wins ties,
# * and $ wildcards)
# ---------------------------------------------------------------------------

_AGENT_TOKEN = re.compile(r"[A-Za-z_\-]+|\*")


class RobotsTxt:
    def __init__(self, text: str | None):
        self.groups: list[tuple[list[str], list[tuple[bool, str]]]] = []
        self.sitemaps: list[str] = []
        agents: list[str] = []
        rules: list[tuple[bool, str]] = []
        previous = None
        for raw in (text or "").splitlines():
            line = raw.split("#", 1)[0].strip()
            if ":" not in line:
                continue
            field, value = (x.strip() for x in line.split(":", 1))
            field = field.lower()
            if field == "user-agent":
                if previous == "rule":
                    self.groups.append((agents, rules))
                    agents, rules = [], []
                m = _AGENT_TOKEN.match(value)
                agents.append(m.group(0).lower() if m else value.lower())
                previous = "agent"
            elif field in ("allow", "disallow"):
                if agents:
                    rules.append((field == "allow", value))
                    previous = "rule"
            elif field == "sitemap" and value:
                self.sitemaps.append(value)
        if agents:
            self.groups.append((agents, rules))

    def rules_for(self, token) -> tuple[list[tuple[bool, str]], str]:
        """Rules for a crawler. token: a product token or a list of tokens in priority order, e.g.
        ['applebot', 'googlebot'] (Applebot follows Googlebot rules when it has no group of its own)."""
        tokens = [t.lower() for t in ([token] if isinstance(token, str) else token)]
        for i, t in enumerate(tokens):
            matched = [rules for agents, rules in self.groups if t in agents]
            if matched:
                return ([r for group in matched for r in group],
                        "specific group" if i == 0 else f"{t} group (fallback)")
        star = [r for agents, rules in self.groups if "*" in agents for r in rules]
        has_star = any("*" in agents for agents, _ in self.groups)
        return star, ("* group" if has_star else "no matching group")

    @staticmethod
    def _regex(pattern: str):
        anchored = pattern.endswith("$")
        body = pattern[:-1] if anchored else pattern
        return re.compile("".join(".*" if ch == "*" else re.escape(ch) for ch in body) + ("$" if anchored else ""))

    def evaluate(self, token, path: str) -> tuple[bool, str, str]:
        """Return (allowed, matched rule or '', which group applied)."""
        rules, source = self.rules_for(token)
        best = None
        for allow, pattern in rules:
            if not pattern:
                continue
            if self._regex(pattern).match(path):
                if best is None or len(pattern) > best[0] or (len(pattern) == best[0] and allow and not best[1]):
                    best = (len(pattern), allow, pattern)
        if best is None:
            return True, "", source
        return best[1], ("Allow: " if best[1] else "Disallow: ") + best[2], source


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def _gunzip(data: bytes) -> bytes:
    try:
        return gzip.decompress(data)
    except Exception:
        try:
            return zlib.decompressobj(31).decompress(data)
        except Exception:
            return data


def fetch(url: str, user_agent: str = DEFAULT_UA, timeout: float = 15.0, max_bytes: int = 5_000_000,
          accept: str = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8") -> dict:
    """GET without following redirects. Returns status, headers, body, elapsed_ms, truncated, error."""
    req = urllib.request.Request(url, headers={"User-Agent": user_agent, "Accept": accept,
                                               "Accept-Encoding": "gzip"})
    started = time.perf_counter()
    try:
        resp = _OPENER.open(req, timeout=timeout)
        status, headers = resp.status, resp.headers
        body = resp.read(max_bytes + 1)
    except urllib.error.HTTPError as exc:
        status, headers = exc.code, exc.headers
        try:
            body = exc.read(max_bytes + 1)
        except Exception:
            body = b""
    except (urllib.error.URLError, socket.timeout, ConnectionError, ssl.SSLError,
            http.client.HTTPException, OSError, ValueError) as exc:
        return {"status": None, "headers": {}, "body": b"", "truncated": False,
                "elapsed_ms": (time.perf_counter() - started) * 1000, "error": str(getattr(exc, "reason", exc))}
    elapsed = (time.perf_counter() - started) * 1000
    truncated = len(body) > max_bytes
    body = body[:max_bytes]
    if (headers.get("Content-Encoding") or "").lower() == "gzip" or body[:2] == b"\x1f\x8b":
        body = _gunzip(body)
    return {"status": status, "headers": headers, "body": body, "truncated": truncated,
            "elapsed_ms": elapsed, "error": None}


def fetch_follow(url: str, user_agent: str = DEFAULT_UA, max_hops: int = 5, **kwargs) -> tuple[dict, list]:
    """Fetch and follow redirects (for robots.txt and sitemaps). Returns (final response, chain)."""
    chain = []
    current = url
    for _ in range(max_hops + 1):
        res = fetch(current, user_agent, **kwargs)
        chain.append((current, res["status"]))
        location = res["headers"].get("Location") if res["headers"] else None
        if res["status"] in (301, 302, 303, 307, 308) and location:
            current = urljoin(current, location)
            continue
        res["final_url"] = current
        return res, chain
    res["final_url"] = current
    return res, chain


def decode_body(body: bytes, headers) -> str:
    content_type = (headers.get("Content-Type") or "") if headers else ""
    m = re.search(r"charset=([\w-]+)", content_type, re.I)
    encoding = m.group(1) if m else None
    if not encoding:
        m2 = re.search(rb"<meta[^>]+charset=[\"']?([\w-]+)", body[:4096], re.I)
        encoding = m2.group(1).decode("ascii", "ignore") if m2 else "utf-8"
    try:
        return body.decode(encoding, errors="replace")
    except LookupError:
        return body.decode("utf-8", errors="replace")


class RateLimiter:
    """Global minimum interval between request starts, shared across threads."""

    def __init__(self, min_interval: float):
        self.min_interval = max(0.0, min_interval)
        self._lock = threading.Lock()
        self._next = 0.0

    def wait(self):
        with self._lock:
            now = time.monotonic()
            if now < self._next:
                time.sleep(self._next - now)
                now = self._next
            self._next = now + self.min_interval


def normalize_url(url: str, base: str | None = None) -> str | None:
    """Absolute URL without fragment; lowercase scheme and host; default ports removed."""
    if not url:
        return None
    try:
        absolute = urljoin(base, url.strip()) if base else url.strip()
        parts = urlsplit(absolute)
    except ValueError:
        return None
    if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
        return None
    netloc = parts.hostname.lower()
    try:
        port = parts.port
    except ValueError:
        return None
    if port and not ((parts.scheme == "http" and port == 80) or (parts.scheme == "https" and port == 443)):
        netloc += f":{port}"
    return urlunsplit((parts.scheme.lower(), netloc, parts.path or "/", parts.query, ""))


# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------

def ensure_dir(path) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def write_csv(path, rows: list[dict], fieldnames: list[str]):
    """UTF-8 with BOM so Excel opens accented and non-Latin characters correctly."""
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: _fmt(row.get(k)) for k in fieldnames})


def _fmt(value):
    if isinstance(value, float):
        return f"{value:.6g}" if abs(value) < 1 else f"{value:.2f}"
    if isinstance(value, (list, tuple, set)):
        return " | ".join(str(v) for v in value)
    return value


_PCT_KEY = re.compile(r"(?:^|_)(?:ctr|share|cvr|rate)(?:_|$)")
_POS_KEY = re.compile(r"(?:^|_)(?:pos|position)(?:_|$)")
_COUNT_KEY = re.compile(r"click|impr|volume|value|gain|conv|opportunit|^m\d+$|^cum_|^inc_")


def format_cell(key: str, v) -> str:
    """Format by column name: *_ctr/share/rate as %, position with one decimal, counts as integers."""
    k = key.lower()
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        if math.isnan(v):
            return ""
        if _PCT_KEY.search(k) and not _COUNT_KEY.search(k):
            return f"{v * 100:.2f}%"
        if _POS_KEY.search(k):
            return f"{v:.1f}"
        if _COUNT_KEY.search(k) or abs(v) >= 100:
            return f"{v:,.0f}"
        return f"{v:,.2f}".rstrip("0").rstrip(".")
    if isinstance(v, int):
        return f"{v:,}"
    return str(v if v is not None else "").replace("|", "/").replace("\n", " ")[:90]


def md_table(rows: list[dict], columns: list[tuple[str, str]], limit: int = 15) -> str:
    """columns: [(key, header)]; cells are formatted by format_cell."""
    if not rows:
        return "_none_\n"
    head = "| " + " | ".join(h for _, h in columns) + " |"
    sep = "|" + "|".join("---" for _ in columns) + "|"
    lines = [head, sep]
    for row in rows[:limit]:
        lines.append("| " + " | ".join(format_cell(key, row.get(key)) for key, _ in columns) + " |")
    return "\n".join(lines) + "\n"
