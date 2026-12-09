#!/usr/bin/env python3
"""Synthetic local test site (fake brand, fake content) for site_audit.py and ai_access_check.py.

Standalone:  python -B tests/test_site.py 8765     (GET /__shutdown stops it)
In tests:    server, base_url = test_site.start()  (ephemeral port, background thread)

Each route exercises one audit check (redirect loop, noindex in sitemap, hreflang errors, client-side
rendering shell, a WAF-style challenge for one crawler user agent, and so on). See route().
"""
import gzip
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

B = "http://127.0.0.1:8765"  # replaced by make_server()
FILLER = ("Bu sayfa test amaçlı yazılmış örnek bir içeriktir ve gerçek bir siteye ait değildir. Koşu ayakkabısı "
          "seçerken ayak tipi, zemin ve mesafe birlikte düşünülmelidir. ").split()


def words(n):
    return " ".join((FILLER * (n // len(FILLER) + 1))[:n])


def page(path, title, body, desc="Koşu ayakkabısı seçimi için ayak tipi, zemin ve mesafeye göre pratik öneriler "
         "ve karşılaştırmalar.", canonical="self", robots=None, lang="tr", viewport=True, head=""):
    p = ["<!DOCTYPE html>", f'<html lang="{lang}">' if lang else "<html>", "<head>", '<meta charset="utf-8">']
    if viewport:
        p.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    if title is not None:
        p.append(f"<title>{title}</title>")
    if desc:
        p.append(f'<meta name="description" content="{desc}">')
    if robots:
        p.append(f'<meta name="robots" content="{robots}">')
    if canonical == "self":
        p.append(f'<link rel="canonical" href="{B}{path}">')
    elif canonical:
        p.append(f'<link rel="canonical" href="{canonical}">')
    nav = '<nav><a href="/">Ana sayfa</a> <a href="/hakkimizda">Hakkımızda</a> <a href="/blog/">Blog</a></nav>'
    p += [head, "</head>", "<body>", nav, body, "</body></html>"]
    return "\n".join(p)


def ld(obj):
    return f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'


HOME_LINKS = ["/hakkimizda", "/blog/", "/kategori/kosu/", "/redirect-1", "/kirik-link", "/private/gizli",
              "/noindex-sayfa", "/xrobots-sayfa", "/canonical-kotu", "/yavas", "/hata", "/csr", "/yenile",
              "/viewport-yok", "/nofollow", "/dongu-a", "/gzip-sayfa", "/eski-sayfa", "/buyuk-sayfa",
              "/nosnippet-sayfa", "/en/", "/kategori/kosu/?sort=fiyat", "/app.js", "mailto:info@example.com",
              "https://external.example.org/sayfa"]


def route(path):
    """Return (status, headers, body)."""
    if path == "/robots.txt":
        return 200, {"Content-Type": "text/plain"}, (
            "User-agent: *\nDisallow: /private/\nDisallow: /*?sort=\nAllow: /private/acik$\n\n"
            "User-agent: Googlebot\nUser-agent: Bingbot\nDisallow: /private/\n\n"
            "User-agent: GPTBot\nUser-agent: CCBot\nDisallow: /\n\n"
            "User-agent: PerplexityBot\nDisallow: /blog/\n\n"
            f"Sitemap: {B}/sitemap.xml\n")
    if path == "/sitemap.xml":
        return 200, {"Content-Type": "application/xml"}, (
            '<?xml version="1.0" encoding="UTF-8"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            f"<sitemap><loc>{B}/sitemap-sayfalar.xml</loc></sitemap>"
            f"<sitemap><loc>{B}/sitemap-urunler.xml.gz</loc></sitemap></sitemapindex>")
    if path == "/sitemap-sayfalar.xml":
        locs = ["/", "/hakkimizda", "/blog/", "/blog/yazi-1", "/sahipsiz", "/noindex-sayfa", "/eski-sayfa", "/yok",
                "/private/gizli", "/canonicalized"]
        return 200, {"Content-Type": "application/xml"}, (
            '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + "".join(f"<url><loc>{B}{loc}</loc></url>" for loc in locs) + "</urlset>")
    if path == "/sitemap-urunler.xml.gz":
        xml = ('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               + "".join(f"<url><loc>{B}/urun/{i}</loc></url>" for i in range(1, 6)) + "</urlset>")
        return 200, {"Content-Type": "application/x-gzip"}, gzip.compress(xml.encode())
    if path == "/":
        head = (ld({"@context": "https://schema.org", "@graph": [
            {"@type": "Organization", "name": "Akme Test", "url": B},
            {"@type": "WebSite", "name": "Akme Test", "url": B}]})
            + f'<link rel="alternate" hreflang="tr" href="{B}/"><link rel="alternate" hreflang="en" href="{B}/en/">'
            f'<link rel="alternate" hreflang="x-default" href="{B}/">')
        links = " ".join(f'<a href="{u}">{u}</a>' for u in HOME_LINKS)
        return 200, {}, page(path, "Akme Test: Koşu ve Outdoor Ayakkabıları, Ücretsiz Kargo",
                             f"<h1>Akme Test Mağazası</h1><p>{words(320)}</p>{links}", head=head)
    if path == "/hakkimizda":
        return 200, {}, page(path, "Hakkımızda | Akme Test", f"<h1>Hakkımızda</h1><p>{words(400)}</p>")
    if path == "/blog/":
        return 200, {}, page(path, "Blog: Koşu ve Ayakkabı Rehberleri | Akme Test",
                             f'<h1>Blog</h1><p>{words(200)}</p><a href="/blog/yazi-1">Yazı 1</a> '
                             f'<a href="/blog/yazi-2">Yazı 2</a>')
    if path == "/blog/yazi-1":
        head = '<script type="application/ld+json">{"@context": "https://schema.org", "@type": "Article",}</script>'
        return 200, {}, page(path, "Koşu Ayakkabısı Nasıl Seçilir? Ayak Tipi, Zemin, Mesafe ve Bütçeye Göre Kapsamlı "
                             "Rehber ve Öneriler", f'<h1>Koşu Ayakkabısı</h1><h1>Rehber</h1><p>{words(900)}</p>'
                             '<img src="/a.jpg"><img src="/b.jpg" alt="Koşu">', desc=None, head=head)
    if path == "/blog/yazi-2":
        head = f'<link rel="alternate" hreflang="english" href="{B}/en/yazi-2">'
        return 200, {}, page(path, "Hakkımızda | Akme Test", f"<h1>Kısa yazı</h1><p>{words(60)}</p>", head=head)
    if path == "/kategori/kosu/":
        items = " ".join(f'<a href="/urun/{i}">Ürün {i}</a>' for i in range(1, 6))
        return 200, {}, page(path, "Koşu Ayakkabısı Modelleri ve Fiyatları | Akme Test",
                             f'<h1>Koşu Ayakkabıları</h1><p>{words(250)}</p>{items} <a href="/derin/1">Daha fazla</a>')
    if path.startswith("/urun/"):
        n = path.rsplit("/", 1)[-1]
        head = ld({"@context": "https://schema.org", "@type": "Product", "name": f"Ürün {n}",
                   "offers": {"@type": "Offer", "price": "1999.90", "priceCurrency": "TRY"}})
        return 200, {}, page(path, f"Ürün {n} Koşu Ayakkabısı | Akme Test",
                             f'<h1>Ürün {n}</h1><p>{words(180)}</p><img src="/u{n}.jpg" alt="Ürün" width="400" height="400">',
                             desc="Bu ürün hakkında bilgi alın, hemen sipariş verin ve ücretsiz kargodan yararlanın.",
                             head=head)
    if path.startswith("/derin/"):
        n = int(path.rsplit("/", 1)[-1])
        nxt = f'<a href="/derin/{n + 1}">Sonraki</a>' if n < 6 else ""
        return 200, {}, page(path, f"Derin Sayfa {n}: Koşu Rehberi Arşivi | Akme Test",
                             f"<h1>Derin {n}</h1><p>{words(200)}</p>{nxt}")
    if path == "/noindex-sayfa":
        return 200, {}, page(path, "Noindex Sayfa | Akme Test", f"<h1>Noindex</h1><p>{words(200)}</p>",
                             robots="noindex, follow")
    if path == "/xrobots-sayfa":
        return 200, {"X-Robots-Tag": "noindex"}, page(path, "X-Robots Sayfa | Akme Test",
                                                      f"<h1>X</h1><p>{words(200)}</p>")
    if path == "/canonicalized":
        return 200, {}, page(path, "Canonicalized | Akme Test", f"<h1>C</h1><p>{words(200)}</p>", canonical=B + "/")
    if path == "/canonical-kotu":
        return 200, {}, page(path, "Kötü Canonical | Akme Test", f"<h1>C</h1><p>{words(200)}</p>",
                             canonical=B + "/yok")
    if path == "/yavas":
        time.sleep(1.7)
        return 200, {}, page(path, "Yavaş Sayfa | Akme Test", f"<h1>Yavaş</h1><p>{words(200)}</p>")
    if path == "/hata":
        return 500, {}, "<h1>Internal Server Error</h1>"
    if path == "/csr":
        return 200, {}, page(path, "Uygulama | Akme Test", '<div id="root"></div><script src="/app.js"></script>')
    if path == "/yenile":
        return 200, {}, page(path, "Yenile | Akme Test", f"<h1>Yenile</h1><p>{words(200)}</p>",
                             head='<meta http-equiv="refresh" content="0; url=/hakkimizda">')
    if path == "/viewport-yok":
        return 200, {}, page(path, "Viewport Yok | Akme Test", f"<h1>V</h1><p>{words(200)}</p>", canonical=None,
                             lang=None, viewport=False)
    if path == "/nofollow":
        return 200, {}, page(path, "Nofollow | Akme Test",
                             f'<h1>N</h1><p>{words(200)}</p><a rel="nofollow" href="/hakkimizda">H</a>'
                             '<a rel="nofollow" href="/blog/">B</a>')
    if path == "/dongu-a":
        return 301, {"Location": "/dongu-b"}, ""
    if path == "/dongu-b":
        return 301, {"Location": "/dongu-a"}, ""
    if path == "/eski-sayfa":
        return 301, {"Location": "/hakkimizda"}, ""
    if path == "/redirect-1":
        return 302, {"Location": "/redirect-2"}, ""
    if path == "/redirect-2":
        return 301, {"Location": B + "/hakkimizda"}, ""
    if path == "/gzip-sayfa":
        body = page(path, "Gzip Sayfa | Akme Test", f"<h1>Gzip</h1><p>{words(300)}</p>")
        return 200, {"Content-Encoding": "gzip"}, gzip.compress(body.encode("utf-8"))
    if path == "/buyuk-sayfa":
        return 200, {}, page(path, "Büyük Sayfa | Akme Test", f"<h1>Büyük</h1><p>{words(20000)}</p>")
    if path == "/nosnippet-sayfa":
        return 200, {}, page(path, "Nosnippet | Akme Test", f"<h1>N</h1><p>{words(200)}</p>",
                             robots="nosnippet, max-snippet:0")
    if path == "/en/":
        head = f'<link rel="alternate" hreflang="en" href="{B}/en/">'
        return 200, {}, page(path, "Akme Test: Running and Outdoor Shoes", f"<h1>Akme</h1><p>{words(250)}</p>",
                             lang="en", head=head)
    if path in ("/sahipsiz", "/private/gizli"):
        return 200, {}, page(path, f"{path} | Akme Test", f"<h1>{path}</h1><p>{words(200)}</p>")
    if path == "/app.js":
        return 200, {"Content-Type": "application/javascript"}, "console.log('x');"
    return 404, {}, "<h1>404</h1>"


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        if os.environ.get("TEST_SITE_LOG"):
            sys.stderr.write("%s %s\n" % (self.headers.get("User-Agent", "")[:40], fmt % args))

    def do_GET(self):
        ua = self.headers.get("User-Agent", "")
        if self.path == "/__shutdown":
            self._send(200, {}, "bye")
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        if "Bytespider" in ua:
            return self._send(403, {}, "Forbidden")
        if "OAI-SearchBot" in ua:
            return self._send(403, {}, "<html><head><title>Just a moment...</title></head><body>cf-chl challenge"
                                       "</body></html>")
        if "Claude-User" in ua and self.path != "/robots.txt":
            return self._send(200, {}, "<html><body>ok</body></html>")
        status, headers, body = route(self.path)
        self._send(status, headers, body)

    def _send(self, status, headers, body):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(status)
        if "Content-Type" not in headers:
            self.send_header("Content-Type", "text/html; charset=utf-8")
        for k, v in headers.items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def make_server(port: int = 0) -> ThreadingHTTPServer:
    global B
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    B = f"http://127.0.0.1:{srv.server_address[1]}"
    return srv


def start(port: int = 0):
    """Serve in a background thread. Returns (server, base_url); call server.shutdown() to stop."""
    srv = make_server(port)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, B


if __name__ == "__main__":
    server = make_server(int(sys.argv[1]) if len(sys.argv) > 1 else 8765)
    print(f"Test site on {B}", flush=True)
    server.serve_forever()
