import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

TABEL = "kajian"
HARI_INI = datetime.now(ZoneInfo("Asia/Jakarta")).date()

# hanya kolom yang dipakai tampilan, sisanya tidak ikut diekspor
KOLOM = ["id", "judul_kajian", "pengisi_kajian", "nama_masjid",
         "kecamatan", "kota", "tanggal", "hari", "jam",
         "sumber", "link_online"]

def ambil_semua(url, key):
    semua, mulai, ukuran = [], 0, 1000
    while True:
        r = requests.get(
            f"{url}/rest/v1/{TABEL}",
            headers={"apikey": key,
                     "Range-Unit": "items",
                     "Range": f"{mulai}-{mulai + ukuran - 1}"},
            params={"select": ",".join(KOLOM),
                    "tanggal": f"gte.{HARI_INI.isoformat()}",
                    "order": "tanggal.asc,jam.asc"},
            timeout=30,
        )
        r.raise_for_status()
        batch = r.json()
        semua.extend(batch)
        if len(batch) < ukuran:
            break
        mulai += ukuran
    return semua

def bersihkan(baris):
    hasil = {}
    for k in KOLOM:
        v = baris.get(k)
        if v is None or str(v).strip() in ("", "None", "nan"):
            hasil[k] = ""
        else:
            hasil[k] = str(v).strip()
    return hasil

def main():
    url = os.environ["SUPABASE_URL"].strip().rstrip("/")
    key = os.environ["SUPABASE_KEY"].strip()
    data = [bersihkan(b) for b in ambil_semua(url, key)]
    # buang baris yang judul dan masjidnya sama-sama kosong
    data = [d for d in data
            if d["judul_kajian"] or d["nama_masjid"]]
    keluaran = {
        "dibuat_pada": datetime.now(
            ZoneInfo("Asia/Jakarta")).isoformat(timespec="seconds"),
        "total": len(data),
        "kajian": data,
    }
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(keluaran, f, ensure_ascii=False, indent=1)
    print(f"data.json tertulis: {len(data)} jadwal")

if __name__ == "__main__":
    main()
