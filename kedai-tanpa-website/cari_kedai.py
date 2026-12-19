"""Agent Pencari: senarai kedai dengan ulasan baik tetapi tiada website sendiri.

Guna Google Places API (New) Text Search sahaja; scraping laman Google Maps
melanggar terma Google. Kunci API dibaca dari env GOOGLE_PLACES_API_KEY.

Contoh:
    python cari_kedai.py "kedai makan di Bangi"
    python cari_kedai.py "bengkel kereta Kajang" --min-rating 4.3 --min-ulasan 80
    python cari_kedai.py "x" --dari-fail contoh_respons.json
"""

import argparse
import csv
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

API_URL = "https://places.googleapis.com/v1/places:searchText"

# Medan ini masuk SKU "Text Search Enterprise": 1,000 panggilan percuma sebulan.
FIELD_MASK = ",".join([
    "places.id",
    "places.displayName",
    "places.formattedAddress",
    "places.rating",
    "places.userRatingCount",
    "places.websiteUri",
    "places.nationalPhoneNumber",
    "places.googleMapsUri",
    "places.businessStatus",
    "places.primaryTypeDisplayName",
    "nextPageToken",
])

# Pautan media sosial / pautan pintas tidak dikira sebagai website sendiri.
DOMAIN_SOSIAL = (
    "facebook.com", "fb.com", "fb.me", "instagram.com", "tiktok.com",
    "linktr.ee", "wa.me", "whatsapp.com", "api.whatsapp.com", "twitter.com",
    "x.com", "shopee.com.my", "lazada.com.my", "grabfood", "foodpanda",
    "beacons.ai", "bio.link", "linkin.bio", "sites.google.com", "business.site",
)

MAX_HALAMAN = 3  # API pulangkan paling banyak 60 hasil (3 x 20) untuk satu carian.

KOLUM = [
    "place_id", "nama", "jenis", "rating", "bil_ulasan", "status_website",
    "pautan_sedia_ada", "telefon", "alamat", "pautan_maps",
    "status_jualan", "tarikh_hubungi", "nota",
]


def jenis_website(uri):
    """Pulangkan 'tiada', 'sosial_sahaja' atau 'ada'."""
    if not uri:
        return "tiada"
    host = (urlparse(uri if "://" in uri else "https://" + uri).hostname or "").lower()
    if any(host == d or host.endswith("." + d) if "." in d else d in host for d in DOMAIN_SOSIAL):
        return "sosial_sahaja"
    return "ada"


def panggil_api(kunci, query, page_token=None):
    badan = {"textQuery": query, "regionCode": "MY", "languageCode": "ms", "pageSize": 20}
    if page_token:
        badan["pageToken"] = page_token
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(badan).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-Goog-Api-Key": kunci,
            "X-Goog-FieldMask": FIELD_MASK,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        mesej = e.read().decode("utf-8", "replace")
        sys.exit(f"Ralat Places API {e.code}: {mesej[:500]}")


def ambil_semua(kunci, query, halaman):
    tempat, token = [], None
    for i in range(halaman):
        data = panggil_api(kunci, query, token)
        tempat.extend(data.get("places", []))
        token = data.get("nextPageToken")
        print(f"  halaman {i + 1}: {len(data.get('places', []))} tempat", file=sys.stderr)
        if not token:
            break
        time.sleep(2)  # token halaman seterusnya perlukan masa untuk aktif
    return tempat


def tapis(tempat, min_rating, min_ulasan, termasuk_sosial):
    hasil, dilihat = [], set()
    for p in tempat:
        pid = p.get("id")
        if not pid or pid in dilihat:
            continue
        dilihat.add(pid)
        if p.get("businessStatus", "OPERATIONAL") != "OPERATIONAL":
            continue
        rating = p.get("rating") or 0
        ulasan = p.get("userRatingCount") or 0
        if rating < min_rating or ulasan < min_ulasan:
            continue
        status = jenis_website(p.get("websiteUri"))
        if status == "ada" or (status == "sosial_sahaja" and not termasuk_sosial):
            continue
        hasil.append({
            "place_id": pid,
            "nama": (p.get("displayName") or {}).get("text", ""),
            "jenis": (p.get("primaryTypeDisplayName") or {}).get("text", ""),
            "rating": rating,
            "bil_ulasan": ulasan,
            "status_website": status,
            "pautan_sedia_ada": p.get("websiteUri", ""),
            "telefon": p.get("nationalPhoneNumber", ""),
            "alamat": p.get("formattedAddress", ""),
            "pautan_maps": p.get("googleMapsUri", ""),
            "status_jualan": "baru",
            "tarikh_hubungi": "",
            "nota": "",
        })
    # Kedai paling "laris" dahulu: bilangan ulasan, kemudian rating.
    hasil.sort(key=lambda r: (r["bil_ulasan"], r["rating"]), reverse=True)
    return hasil


def tulis_csv(baris, laluan):
    laluan.parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig supaya Excel papar huruf dengan betul
    with open(laluan, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=KOLUM)
        w.writeheader()
        w.writerows(baris)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Cari kedai berulasan baik tanpa website.")
    ap.add_argument("query", help='Carian, cth: "kedai makan di Bangi"')
    ap.add_argument("--min-rating", type=float, default=4.2)
    ap.add_argument("--min-ulasan", type=int, default=50)
    ap.add_argument("--had", type=int, default=20, help="Bilangan kedai maksimum dalam senarai")
    ap.add_argument("--halaman", type=int, default=MAX_HALAMAN, choices=range(1, MAX_HALAMAN + 1))
    ap.add_argument("--tanpa-sosial", action="store_true",
                    help="Buang kedai yang ada pautan FB/IG sahaja (default: dimasukkan)")
    ap.add_argument("--keluar", type=Path, help="Fail CSV output (default: data/<tarikh>_<query>.csv)")
    ap.add_argument("--dari-fail", type=Path, help="Baca respons JSON dari fail (ujian luar talian)")
    a = ap.parse_args(argv)

    if a.dari_fail:
        tempat = json.loads(a.dari_fail.read_text(encoding="utf-8")).get("places", [])
    else:
        kunci = os.environ.get("GOOGLE_PLACES_API_KEY")
        if not kunci:
            sys.exit("Set dahulu env GOOGLE_PLACES_API_KEY (lihat README.md).")
        print(f"Mencari: {a.query}", file=sys.stderr)
        tempat = ambil_semua(kunci, a.query, a.halaman)

    baris = tapis(tempat, a.min_rating, a.min_ulasan, not a.tanpa_sosial)[: a.had]

    if a.keluar:
        keluar = a.keluar
    else:
        slug = "".join(c if c.isalnum() else "-" for c in a.query.lower()).strip("-")[:40]
        keluar = Path(__file__).parent / "data" / f"{dt.date.today():%Y-%m-%d}_{slug}.csv"
    tulis_csv(baris, keluar)

    print(f"{len(tempat)} tempat ditemui, {len(baris)} layak -> {keluar}")
    if not a.dari_fail:
        from log_agent import catat
        catat("Pencari", f"Cari \"{a.query}\"", f"{len(tempat)} tempat ditemui, {len(baris)} layak (rating ≥{a.min_rating}, ≥{a.min_ulasan} ulasan)", keluar)
    return baris


if __name__ == "__main__":
    main()
