#!/usr/bin/env python3
"""Generate synthetic fixtures (fake brand 'Akme' on the reserved example.com domain) to test the SEO Growth OS scripts."""
import csv
import io
import random
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
rng = random.Random(7)
SITE = "https://www.example.com"
CURVE = [0.30, 0.16, 0.10, 0.07, 0.055, 0.042, 0.034, 0.028, 0.024, 0.02]


def true_ctr(pos):
    p = max(1, int(pos + 0.5))
    if p <= 10:
        return CURVE[p - 1]
    return 0.012 if p <= 15 else 0.007 if p <= 20 else 0.004 if p <= 30 else 0.0015


TOPICS = {"koşu ayakkabısı": "kosu-ayakkabisi", "erkek spor ayakkabı": "erkek-spor-ayakkabi",
          "kadın sneaker": "kadin-sneaker", "basketbol ayakkabısı": "basketbol-ayakkabisi",
          "yürüyüş ayakkabısı": "yuruyus-ayakkabisi", "trekking botu": "trekking-botu",
          "çocuk spor ayakkabı": "cocuk-spor-ayakkabi", "futbol kramponu": "futbol-kramponu",
          "tenis ayakkabısı": "tenis-ayakkabisi", "outdoor mont": "outdoor-mont",
          "İndirimli ayakkabı": "indirimli-ayakkabi", "su geçirmez bot": "su-gecirmez-bot"}
COMMERCIAL = ["", " fiyatları", " indirim", " modelleri", " beyaz", " siyah", " 42 numara", " kampanya",
              " en ucuz", " online"]
INFO = [" nasıl seçilir", " ölçü tablosu", " yorumları", " en iyi markalar", " bakımı", " hangi numara"]
rows = []


def add(q, page, impr, pos, factor=1.0):
    ctr = min(0.95, true_ctr(pos) * factor * rng.uniform(0.8, 1.2))
    impr = max(1, int(impr))
    rows.append({"query": q, "page": page, "clicks": int(round(impr * ctr)), "impressions": impr,
                 "position": round(pos, 1)})


for topic, slug in TOPICS.items():
    cat, guide = f"{SITE}/kategori/{slug}/", f"{SITE}/blog/{slug}-rehberi/"
    base = rng.uniform(2, 16)
    for m in COMMERCIAL:
        impr, pos = rng.lognormvariate(6.5, 1.0), max(1.0, base + rng.uniform(-3, 6))
        add(topic + m, cat, impr, pos, 0.35 if rng.random() < 0.15 else 1.0)
        if rng.random() < 0.2:
            add(topic + m, guide, impr * rng.uniform(0.3, 0.8), pos + rng.uniform(1, 8))
    for m in INFO:
        impr, pos = rng.lognormvariate(5.5, 1.0), rng.uniform(3, 25)
        add(topic + m, guide, impr, pos)
        if rng.random() < 0.25:
            add(topic + m, cat, impr * rng.uniform(0.3, 0.9), pos + rng.uniform(0, 5))
for q, impr in [("akme", 9000), ("akme ayakkabı", 3500), ("AKME mağaza", 1200), ("akmé indirim kodu", 800),
                ("akme iletişim", 400)]:
    add(q, SITE + "/", impr, rng.uniform(1.0, 1.6), 2.0)
ADJ = ["erkek", "kadın", "ucuz", "orijinal", "yeni sezon", "outlet", "hafif", "rahat", "file", "deri"]
COLORS = ["lacivert", "gri", "kırmızı", "yeşil", "bej", "turuncu", "mor", "haki", "bordo", "pembe"]
for _ in range(220):
    topic = rng.choice(list(TOPICS))
    q = f"{topic} {rng.choice(ADJ)} {rng.choice(COLORS)}"
    add(q, f"{SITE}/kategori/{TOPICS[topic]}/", rng.lognormvariate(3.2, 1.0), rng.uniform(5, 60))

# merge duplicate query+page rows created by the random long tail
merged = {}
for r in rows:
    k = (r["query"], r["page"])
    if k in merged:
        m = merged[k]
        m["position"] = round((m["position"] * m["impressions"] + r["position"] * r["impressions"]) /
                              (m["impressions"] + r["impressions"]), 1)
        m["clicks"] += r["clicks"]
        m["impressions"] += r["impressions"]
    else:
        merged[k] = dict(r)
rows = list(merged.values())


def prev_of(rows_):
    out = []
    for r in rows_:
        p = dict(r)
        if "kosu-ayakkabisi" in r["page"]:       # ranking loss in the current period
            p["position"] = max(1.0, round(r["position"] - 3, 1))
            p["clicks"] = int(round(p["impressions"] * true_ctr(p["position"]) * rng.uniform(0.9, 1.1)))
        elif "kadin-sneaker" in r["page"]:       # CTR loss at a stable position
            p["clicks"] = int(round(r["clicks"] * 1.8)) + 1
        elif "outdoor-mont" in r["page"]:        # demand drop
            p["impressions"], p["clicks"] = r["impressions"] * 2, r["clicks"] * 2
        elif "trekking-botu" in r["page"]:       # page is new in the current period
            continue
        else:
            f = rng.uniform(0.9, 1.1)
            p["impressions"], p["clicks"] = max(1, int(r["impressions"] * f)), int(round(r["clicks"] * f))
        p["clicks"] = min(p["clicks"], p["impressions"])
        out.append(p)
    for q in ("eski sezon ayakkabı", "eski sezon indirim"):
        out.append({"query": q, "page": SITE + "/kategori/eski-sezon/", "clicks": 120, "impressions": 3000,
                    "position": 4.2})
    return out


prev_rows = prev_of(rows)


def agg(rs, key):
    acc = {}
    for r in rs:
        a = acc.setdefault(r[key], [0, 0, 0.0])
        a[0] += r["clicks"]
        a[1] += r["impressions"]
        a[2] += r["position"] * r["impressions"]
    return sorted(((k, c, i, round(p / i, 1)) for k, (c, i, p) in acc.items()), key=lambda x: -x[1])


def en_pct(c, i):
    return f"{c / i * 100:.2f}%"


def write_en(path, rs):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Query", "Page", "Clicks", "Impressions", "CTR", "Position"])
        for r in rs:
            w.writerow([r["query"], r["page"], r["clicks"], r["impressions"], en_pct(r["clicks"], r["impressions"]),
                        r["position"]])


write_en(OUT / "gsc_query_page_en.csv", rows)
write_en(OUT / "gsc_query_page_prev_en.csv", prev_rows)

# Turkish Excel re-save: semicolons, cp1254, Turkish number formats
with open(OUT / "gsc_queries_tr.csv", "w", newline="", encoding="cp1254") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["En çok yapılan sorgular", "Tıklamalar", "Gösterimler", "TO", "Konum"])
    for q, c, i, p in agg(rows, "query"):
        w.writerow([q, f"{c:,}".replace(",", "."), f"{i:,}".replace(",", "."),
                    "%" + f"{c / i * 100:.2f}".replace(".", ","), f"{p:.1f}".replace(".", ",")])


def table_csv(header, data):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(header)
    for k, c, i, p in data:
        w.writerow([k, c, i, en_pct(c, i), p])
    return buf.getvalue().encode("utf-8")


def ui_zip(path, rs):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("Chart.csv", "Date,Clicks,Impressions,CTR,Position\n2026-11-01,100,5000,2%,9.1\n")
        z.writestr("Queries.csv", table_csv(["Top queries", "Clicks", "Impressions", "CTR", "Position"],
                                            agg(rs, "query")))
        z.writestr("Pages.csv", table_csv(["Top pages", "Clicks", "Impressions", "CTR", "Position"], agg(rs, "page")))
        z.writestr("Countries.csv", "Country,Clicks,Impressions,CTR,Position\nTürkiye,900,40000,2.25%,8.7\n")
        z.writestr("Devices.csv", "Device,Clicks,Impressions,CTR,Position\nMobile,700,30000,2.33%,8.9\n")
        z.writestr("Filters.csv", "Filter,Value\nSearch type,Web\nDate,Last 3 months\n")


ui_zip(OUT / "gsc_ui_export.zip", rows)
ui_zip(OUT / "gsc_ui_export_prev.zip", prev_rows)


def col_ref(i):
    s, i = "", i + 1
    while i:
        i, rem = divmod(i - 1, 26)
        s = chr(65 + rem) + s
    return s


def write_xlsx(path, sheets):
    shared, index = [], {}

    def sst(v):
        if v not in index:
            index[v] = len(shared)
            shared.append(v)
        return index[v]

    sheet_xml = []
    for n, (name, data, use_shared) in enumerate(sheets):
        out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
               '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>']
        for ri, row in enumerate(data, 1):
            cells = []
            for ci, v in enumerate(row):
                ref = f"{col_ref(ci)}{ri}"
                if isinstance(v, (int, float)):
                    cells.append(f'<c r="{ref}"><v>{v}</v></c>')
                elif use_shared:
                    cells.append(f'<c r="{ref}" t="s"><v>{sst(str(v))}</v></c>')
                else:
                    cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(str(v))}</t></is></c>')
            out.append(f'<row r="{ri}">{"".join(cells)}</row>')
        out.append("</sheetData></worksheet>")
        sheet_xml.append("".join(out))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                   + "".join(f'<Override PartName="/xl/worksheets/sheet{i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                             for i in range(len(sheets)))
                   + '<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/></Types>')
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml",
                   '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
                   + "".join(f'<sheet name="{escape(name)}" sheetId="{i + 1}" r:id="rId{i + 1}"/>'
                             for i, (name, _, _) in enumerate(sheets)) + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   + "".join(f'<Relationship Id="rId{i + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i + 1}.xml"/>'
                             for i in range(len(sheets)))
                   + f'<Relationship Id="rId{len(sheets) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/></Relationships>')
        for i, xml in enumerate(sheet_xml):
            z.writestr(f"xl/worksheets/sheet{i + 1}.xml", xml)
        z.writestr("xl/sharedStrings.xml",
                   '<?xml version="1.0" encoding="UTF-8"?><sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                   f'count="{len(shared)}" uniqueCount="{len(shared)}">'
                   + "".join(f"<si><t>{escape(s)}</t></si>" for s in shared) + "</sst>")


q_sheet = [["Sorgular", "Tıklamalar", "Gösterimler", "TO", "Konum"]] + \
          [[q, c, i, round(c / i, 4), p] for q, c, i, p in agg(rows, "query")]
p_sheet = [["Sayfalar", "Tıklamalar", "Gösterimler", "TO", "Konum"]] + \
          [[k, c, i, round(c / i, 4), p] for k, c, i, p in agg(rows, "page")]
write_xlsx(OUT / "gsc_export_tr.xlsx", [("Grafik", [["Tarih", "Tıklamalar"], ["2026-11-01", 100]], True),
                                         ("Sorgular", q_sheet, True), ("Sayfalar", p_sheet, False)])

with open(OUT / "keyword_plan_tr.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["Anahtar kelime", "Hacim", "Mevcut pozisyon", "Hedef pozisyon", "Küme", "AI bakışı",
                "Dönüşüm oranı", "Değer"])
    w.writerows([
        ["koşu ayakkabısı", "14.800", "8,3", "3", "Koşu", "evet", "%2,5", "1.850"],
        ["erkek koşu ayakkabısı", "6.600", "12", "4", "Koşu", "hayır", "", ""],
        ["koşu ayakkabısı nasıl seçilir", "2.900", "", "5", "Rehber", "evet", "%0,4", ""],
        ["trekking botu", "5.400", "23", "6", "Outdoor", "hayır", "", ""],
        ["su geçirmez bot", "3.600", "2", "1", "Outdoor", "evet", "", ""],
        ["kadın sneaker", "22.200", "15", "5", "Sneaker", "hayır", "", ""],
        ["basketbol ayakkabısı", "8.100", "6,5", "3", "Basketbol", "evet", "", ""],
        ["boş satır", "", "", "", "", "", "", ""],
        ["futbol kramponu", "9.900", "35", "8", "Futbol", "hayır", "3%", "2200"],
        ["en iyi koşu ayakkabısı", "1K – 10K", "", "4", "Rehber", "evet", "", ""],
    ])

with open(OUT / "rewrites.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["url", "query", "current_title", "proposed_title", "proposed_description"])
    w.writerows([
        [SITE + "/kategori/kosu-ayakkabisi/", "koşu ayakkabısı", "Koşu Ayakkabısı | Akme",
         "Koşu Ayakkabısı Modelleri ve Fiyatları: 240+ Model | Akme",
         "Erkek ve kadın koşu ayakkabılarında 240+ model. Ücretsiz kargo, 30 gün iade ve beden değişimi. "
         "Ayak tipine göre seçim rehberiyle hemen inceleyin."],
        [SITE + "/kategori/basketbol-ayakkabisi/", "basketbol ayakkabısı", "Basketbol",
         "En İyi Basketbol Ayakkabısı Modelleri 2025: Nike, Adidas, Under Armour, Puma ve Daha Fazlası | Akme",
         "Basketbol ayakkabısı modelleri burada. " * 6],
        [SITE + "/kategori/trekking-botu/", "trekking botu", "", "TREKKING BOTU İNDİRİMDE - HEMEN AL | AKME",
         "Trekking botlarında sezon indirimi."],
        [SITE + "/kategori/kadin-sneaker/", "kadın sneaker", "Kadın Sneaker", "Akme | Kadın Sneaker", ""],
        [SITE + "/kategori/futbol-kramponu/", "futbol kramponu", "Krampon", "Çim Saha Ayakkabıları | Akme",
         "Çim ve halı saha için ayakkabılar, 2026 sezon modelleri ve hızlı teslimat seçenekleriyle burada."],
        [SITE + "/kategori/tenis-ayakkabisi/", "tenis ayakkabısı", "Tenis",
         "Akme Spor Mağazası Online Alışveriş Fırsatları: Tenis Ayakkabısı",
         "Tenis ayakkabısı modelleri, kort tipine göre seçim önerileri ve hızlı kargo seçenekleri Akme'de."],
        [SITE + "/kategori/outdoor-mont/", "outdoor mont", "Mont", "Akme | Kadın Sneaker",
         "Tenis ayakkabısı modelleri, kort tipine göre seçim önerileri ve hızlı kargo seçenekleri Akme'de."],
    ])
print(f"{len(rows)} query+page rows, {len(prev_rows)} previous rows; fixtures in {OUT}")
