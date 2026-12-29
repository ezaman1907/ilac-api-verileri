#!/usr/bin/env python3
"""TİTCK "Ruhsatlı Beşeri Tıbbi Ürünler Listesi" sayfasındaki en güncel Excel'i indirir.

Kullanım: python3 tools/fetch_titck.py <hedef.xlsx>
"""
import re, sys, urllib.parse, urllib.request

PAGE = "https://www.titck.gov.tr/dinamikmodul/85"
HEADERS = {"User-Agent": "Mozilla/5.0"}

def get(url):
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "ruhsatli.xlsx"
    html = get(PAGE).decode("utf-8", "replace")
    links = re.findall(r'href="([^"]+\.xlsx[^"]*)"', html, re.I)
    if not links:
        sys.exit("Sayfada .xlsx bağlantısı bulunamadı.")
    url = urllib.parse.urljoin(PAGE, links[0].replace("&amp;", "&"))
    data = get(url)
    if len(data) < 500_000 or data[:2] != b"PK":
        sys.exit(f"İndirilen dosya Excel gibi görünmüyor ({len(data)} bayt).")
    with open(target, "wb") as f:
        f.write(data)
    print(f"İndirildi: {url} ({len(data)//1024} KB)")

if __name__ == "__main__":
    main()
