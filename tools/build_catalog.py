#!/usr/bin/env python3
"""TİTCK "Ruhsatlı Beşeri Tıbbi Ürünler Listesi" Excel dosyasını uygulamanın
ilaç kataloğuna (ReceteCepte/ilaclar_katalog.json) çevirir.

Kullanım:
    python3 Tools/build_catalog.py <indirilen.xlsx> [çıktı.json]

Excel: https://www.titck.gov.tr/dinamikmodul/85 (her hafta güncellenir)
Çıktı biçimi: [{"brand": "...", "ingredient": "...", "atc": "..."}]
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xlsx_rows

# Evde kullanılmayan hastane ürünleri: serum, diyaliz, kontrast madde, radyofarmasötik.
HOSPITAL_ATC = ("B05", "V08", "V09", "V10", "V07")
HOSPITAL_WORDS = re.compile(
    r"SETL[Iİ]|SETS[Iİ]Z|[Iİ]NFÜZYON|INFUZYON|D[Iİ]YAL[Iİ]Z|[Iİ]RR[Iİ]GASYON|TORBA|"
    r"[Iİ]ZOTON[Iİ]K|HEMOF[Iİ]LTRASYON|PARENTERAL|KONSANTRE"
)

# Eczaneye/hastaneye satılan toplu ambalajlar ("500 ADET", "1000 TABLET"); evde kullanılmaz.
BULK_PACK = re.compile(r"(\d+)\s*(ADET|TABLET|KAPS[UÜ]L|AMPUL|FLAKON)\s*$")
BULK_PACK_MIN = 250

# Resmi listede olmayan ama eczanede sık satılan ürünler (pastil, vitamin vb.).
EXTRAS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ek_ilaclar.json")

# Resmi listede eksik/kısaltılmış yazılmış etkin madde adlarının düzeltmeleri.
INGREDIENT_FIXES = {
    "mikofenolik": "mikofenolik asit",
}

def clean(text):
    return re.sub(r"\s+", " ", (text or "").replace("\n", " ")).strip()

def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    source = sys.argv[1]
    default_out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ReceteCepte", "ilaclar_katalog.json")
    target = sys.argv[2] if len(sys.argv) > 2 else default_out

    sheet = sorted(xlsx_rows.sheets(source))[0]
    header = None
    items, seen = [], set()
    stats = {"rows": 0, "suspended": 0, "hospital": 0, "bulk": 0, "duplicate": 0, "extras": 0}
    for row in xlsx_rows.rows(source, sheet):
        if header is None:
            if "ÜRÜN ADI" in row and "ETKİN MADDE" in row:
                header = {name: i for i, name in enumerate(row) if name}
                status_col = next(i for i, name in enumerate(row) if name.startswith("RUHSATI ASKIDA"))
            continue
        def cell(i):
            return clean(row[i]) if i < len(row) else ""
        name = cell(header["ÜRÜN ADI"])
        if not name:
            continue
        stats["rows"] += 1
        if cell(status_col) not in ("", "0"):
            stats["suspended"] += 1
            continue
        atc = cell(header["ATC KODU"]).upper()
        if atc.startswith(HOSPITAL_ATC) or HOSPITAL_WORDS.search(name.upper()):
            stats["hospital"] += 1
            continue
        bulk = BULK_PACK.search(name.upper())
        if bulk and int(bulk.group(1)) >= BULK_PACK_MIN:
            stats["bulk"] += 1
            continue
        key = name.upper()
        if key in seen:
            stats["duplicate"] += 1
            continue
        seen.add(key)
        ingredient = cell(header["ETKİN MADDE"]).lower()
        ingredient = INGREDIENT_FIXES.get(ingredient, ingredient)
        items.append({"brand": name, "ingredient": ingredient, "atc": atc})

    if os.path.exists(EXTRAS_FILE):
        with open(EXTRAS_FILE, encoding="utf-8") as f:
            for extra in json.load(f):
                if extra["brand"].upper() not in seen:
                    seen.add(extra["brand"].upper())
                    items.append(extra)
                    stats["extras"] += 1

    items.sort(key=lambda x: x["brand"])
    with open(target, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(items)} ilaç yazıldı → {os.path.normpath(target)} ({os.path.getsize(target)//1024} KB)")
    print("Atlananlar:", stats)

if __name__ == "__main__":
    main()
