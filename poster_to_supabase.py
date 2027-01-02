from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
INBOX_DIR = BASE_DIR / "poster_inbox"
PROCESSED_DIR = BASE_DIR / "poster_processed"
FAILED_DIR = BASE_DIR / "poster_failed"
HASH_FILE = BASE_DIR / ".poster_hashes.json"
TABLE_NAME = "kajian_usulan"

ALLOWED_COLUMNS = {
    "judul_kajian",
    "pengisi_kajian",
    "nama_masjid",
    "kecamatan",
    "kota",
    "tanggal",
    "hari",
    "jam",
    "sumber",
    "link_online",
    "status",
}

HARI_ID = {
    0: "Senin",
    1: "Selasa",
    2: "Rabu",
    3: "Kamis",
    4: "Jumat",
    5: "Sabtu",
    6: "Ahad",
}

SEED_POSTER2_36: list[dict[str, Any]] = [
    {"judul_kajian": "Kajian Aqidah Tematik", "pengisi_kajian": "Ust. Farid Nu'man Hasan, S.S", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-01", "hari": "Jumat", "jam": "Ba'da Maghrib", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Konsep hidup seorang Muslim", "pengisi_kajian": "Ust. Mujahid Nur Islami, S.Pd.I", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-02", "hari": "Sabtu", "jam": "Ba'da Shubuh", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Majlis Tafsir Al-Quran", "pengisi_kajian": "Ust. Kh. Muslih Abdul Karim, Ma", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-02", "hari": "Sabtu", "jam": "Ba'da Maghrib", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Fikih Siroh Nabawiyyah", "pengisi_kajian": "Ust. Iman Matin, Lc., M.Pd", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-03", "hari": "Ahad", "jam": "Ba'da Shubuh", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Prinsip Al-Quran Yang Ditinggalkan", "pengisi_kajian": "Ust. Fathuddin Ja'far, M.A", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-03", "hari": "Ahad", "jam": "Ba'da Maghrib", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Tadabbur Al-Qur'ani", "pengisi_kajian": "Ust. Herfi G Faizi, Lc, M.Ag", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-06", "hari": "Rabu", "jam": "Dhuha", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Kajian Muslimah : Fiqih", "pengisi_kajian": "Ust. Abdullah Haidir, Lc.", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-07", "hari": "Kamis", "jam": "Dhuha", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Tadabbur Al-Quran Tematik", "pengisi_kajian": "Kh Dr. Muhammad Rahman, Lc., M.A", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-08", "hari": "Jumat", "jam": "Ba'da Maghrib", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Kajian Aqidah Aswaja", "pengisi_kajian": "Ust. Darwo Maryono, S.Pd.I, M.Ag", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-09", "hari": "Sabtu", "jam": "Ba'da Shubuh", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Kontemporer Tematik", "pengisi_kajian": "Ustadz Badruzaman Lc.", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-09", "hari": "Sabtu", "jam": "Ba'da Maghrib", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Kitab al-Nashāih al-Dīniyyah", "pengisi_kajian": "Ust. Dr. Muhammad Ardiansyah", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-10", "hari": "Ahad", "jam": "Ba'da Shubuh", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Kitab Al-Riyadh Al-Shalihin", "pengisi_kajian": "Ust. Dr. Abdul Rochim, Lc., M.A", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-10", "hari": "Ahad", "jam": "Ba'da Maghrib", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Thibbun Nabawi", "pengisi_kajian": "Ust. Abdurrahman Dhani Lc.", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-11", "hari": "Senin", "jam": "Dhuha", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Aqidah Ahlussunah Waljama'ah", "pengisi_kajian": "Ust. Sulam Mustareja", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-12", "hari": "Selasa", "jam": "Ba'da Maghrib", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Tadabbur Al-Qur'ani", "pengisi_kajian": "Ust. Herfi G Faizi, Lc, M.Ag", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-13", "hari": "Rabu", "jam": "Dhuha", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Kajian Muslimah : Fiqih", "pengisi_kajian": "Ust. Abdullah Haidir, Lc.", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-14", "hari": "Kamis", "jam": "Dhuha", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Kajian Aqidah Tematik", "pengisi_kajian": "Ust. Farid Nu'man Hasan, S.S", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-15", "hari": "Jumat", "jam": "Ba'da Maghrib", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Kajian Al-Adzkar", "pengisi_kajian": "Gus Yusron (KH Muhammad Yusron Shidqi, MA)", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-16", "hari": "Sabtu", "jam": "Ba'da Shubuh", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Fiqih Manhaji Asy-Syafi'iyah", "pengisi_kajian": "Ust. Hidayatullah Asy-Syirbuniy, Lc.", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-16", "hari": "Sabtu", "jam": "Ba'da Maghrib", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Fikih Siroh Nabawiyyah", "pengisi_kajian": "Ust. Iman Matin, Lc., M.Pd", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-17", "hari": "Ahad", "jam": "Ba'da Shubuh", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Fikih Perbandingan Mazhab", "pengisi_kajian": "Ust. Muhammad Arif Sulle, Lc.", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-17", "hari": "Ahad", "jam": "Ba'da Maghrib", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Tadabbur Al-Qur'ani", "pengisi_kajian": "Ust. Herfi G Faizi, Lc, M.Ag", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-20", "hari": "Rabu", "jam": "Dhuha", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Kajian Muslimah : Fiqih", "pengisi_kajian": "Ust. Abdullah Haidir, Lc.", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-21", "hari": "Kamis", "jam": "Dhuha", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Ensiklopedia Akhir Jaman", "pengisi_kajian": "Ust. M Ihsan Tandjung, Lc.", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-22", "hari": "Jumat", "jam": "Ba'da Maghrib", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Tadabbur Al-Qur'an", "pengisi_kajian": "Ust. DR. K.H. Amang Syafrudin, Lc., M.M.", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-23", "hari": "Sabtu", "jam": "Ba'da Shubuh", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Tarhib Ramadhan", "pengisi_kajian": "Ust. Abdurrahman Dhani Lc.", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-23", "hari": "Sabtu", "jam": "Dhuha ( Pukul 09 - 11 wib)", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Serial Kisah Teladan para Tabi'in", "pengisi_kajian": "Ust. Nur Fajri Ramadhan, Lc., M.A", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-23", "hari": "Sabtu", "jam": "Ba'da Maghrib", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Kitab al-Nashāih al-Dīniyyah", "pengisi_kajian": "Ust. Dr. Muhammad Ardiansyah", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-24", "hari": "Ahad", "jam": "Ba'da Shubuh", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Tafsir Ijmali Surah Al-Qur'an", "pengisi_kajian": "Ust. Imamuddin Mukhtar, B.Sh. M.S.I", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-24", "hari": "Ahad", "jam": "Ba'da Maghrib", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Kajian tematik", "pengisi_kajian": "Ust. Najmi Umar Bakkar", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-26", "hari": "Selasa", "jam": "Ba'da Maghrib", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Tadabbur Al-Qur'ani", "pengisi_kajian": "Ust. Herfi G Faizi, Lc, M.Ag", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-27", "hari": "Rabu", "jam": "Dhuha", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Kontemporer Tematik", "pengisi_kajian": "Fahmi Bahreisy, Lc., M. A", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-29", "hari": "Jumat", "jam": "Ba'da Maghrib", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Ngaji Ngopi: Tarhib Ramadhan", "pengisi_kajian": "Ust. Hidayatullah Asy-Syirbuniy, Lc.", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-30", "hari": "Sabtu", "jam": "Ba'da Shubuh", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Kajian Kitab Al-Hikam", "pengisi_kajian": "KH. Mukhlis Yusuf Arbi, Lc., MA.", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-30", "hari": "Sabtu", "jam": "Ba'da Maghrib", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Kesehatan", "pengisi_kajian": "Drg. Aan Mi'dad Arrizza, Sp.KG., M.Ag.", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-31", "hari": "Ahad", "jam": "Ba'da Shubuh", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
    {"judul_kajian": "Kajian Pendidikan Islam", "pengisi_kajian": "Ust. Abdullah Muadz", "nama_masjid": "Masjid Daarussalaam", "kecamatan": "Cimanggis", "kota": "Kota Depok", "tanggal": "2027-01-31", "hari": "Ahad", "jam": "Ba'da Maghrib", "link_online": None, "sumber": "poster:poster2.jpeg", "status": "menunggu"},
]


def load_env_map() -> dict[str, str]:
    env_map: dict[str, str] = {}
    env_file = BASE_DIR / ".env"
    if env_file.exists():
        for raw in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env_map[k.strip()] = v.strip().strip('"').strip("'")
    for k in (
        "SUPABASE_URL",
        "SUPABASE_SERVICE_ROLE_KEY",
        "SUPABASE_KEY",
        "SUPABASE_ANON_KEY",
        "GEMINI_API_KEY",
        "GEMINI_MODEL",
    ):
        if os.environ.get(k):
            env_map[k] = os.environ[k].strip()
    return env_map


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_hashes() -> set[str]:
    if not HASH_FILE.exists():
        return set()
    try:
        data = json.loads(HASH_FILE.read_text(encoding="utf-8"))
        return set(data) if isinstance(data, list) else set()
    except Exception:
        return set()


def save_hashes(hashes: set[str]) -> None:
    HASH_FILE.write_text(json.dumps(sorted(hashes), indent=2), encoding="utf-8")


def guess_mime(path: Path) -> str:
    ext = path.suffix.lower()
    if ext == ".png":
        return "image/png"
    if ext == ".webp":
        return "image/webp"
    return "image/jpeg"


def build_calendar_strip_payloads(path: Path, strips: int) -> list[tuple[bytes, str, str]]:
    raw_bytes = path.read_bytes()
    mime = guess_mime(path)
    if strips <= 1:
        return [(raw_bytes, mime, "full")]

    try:
        from PIL import Image
    except ImportError:
        print("[WARN] Pillow belum terpasang; kirim poster penuh tanpa slicing.")
        return [(raw_bytes, mime, "full")]

    with Image.open(io.BytesIO(raw_bytes)) as im:
        im = im.convert("RGB")
        w, h = im.size
        if h < 400:
            return [(raw_bytes, mime, "full")]

        header_h = int(h * 0.19)
        footer_h = int(h * 0.06)
        body_top = header_h
        body_bottom = max(body_top + 1, h - footer_h)
        body_h = body_bottom - body_top

        header_img = im.crop((0, 0, w, header_h))
        payloads: list[tuple[bytes, str, str]] = []
        for i in range(strips):
            y0 = body_top + (body_h * i) // strips
            y1 = body_top + (body_h * (i + 1)) // strips
            seg = im.crop((0, y0, w, y1))

            canvas = Image.new("RGB", (w, header_h + seg.height), (255, 255, 255))
            canvas.paste(header_img, (0, 0))
            canvas.paste(seg, (0, header_h))

            buf = io.BytesIO()
            canvas.save(buf, format="JPEG", quality=92)
            payloads.append((buf.getvalue(), "image/jpeg", f"strip_{i+1}_of_{strips}"))
        return payloads


def _clean_text(val: Any) -> str | None:
    if val is None:
        return None
    s = re.sub(r"\s+", " ", str(val)).strip()
    return s if s else None


def _parse_json_loose(text: str) -> Any:
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return json.loads(cleaned)


def extract_poster(
    image_path: Path,
    env_map: dict[str, str],
    raw_bytes: bytes | None = None,
    mime_type: str | None = None,
    strip_label: str = "full",
) -> list[dict[str, Any]]:
    api_key = env_map.get("GEMINI_API_KEY", "")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY tidak ditemukan di environment maupun .env")

    model = env_map.get("GEMINI_MODEL", "gemini-3.8-flash")
    payload_bytes = raw_bytes if raw_bytes is not None else image_path.read_bytes()
    mime = mime_type or guess_mime(image_path)
    b64 = base64.b64encode(payload_bytes).decode("ascii")

    prompt = (
        "Ekstrak SEMUA jadwal kajian dari gambar poster ini menjadi JSON array murni (tanpa markdown). "
        "Jangan meringkas atau menggabungkan beberapa sesi menjadi satu item. "
        "Jika gambar adalah strip kalender, ambil hanya sesi yang terlihat pada baris kalender di strip ini. "
        "Tiap item memakai key: judul_kajian, pengisi_kajian, nama_masjid, kecamatan, kota, "
        "tanggal (YYYY-MM-DD), hari (Senin/Selasa/Rabu/Kamis/Jumat/Sabtu/Ahad), jam, link_online."
    )

    body = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime, "data": b64}},
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0,
            "maxOutputTokens": 8192,
            "responseMimeType": "application/json",
        },
    }

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={urllib.parse.quote(api_key)}"
    data = json.dumps(body).encode("utf-8")

    last_err: Exception | None = None
    for attempt in range(1, 4):
        try:
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw_resp = json.loads(resp.read().decode("utf-8"))
            parts = raw_resp["candidates"][0]["content"]["parts"]
            text = "".join(p.get("text", "") for p in parts if isinstance(p, dict))
            parsed = _parse_json_loose(text)
            if isinstance(parsed, dict):
                for k in ("kajian", "items", "jadwal", "data"):
                    if isinstance(parsed.get(k), list):
                        return [x for x in parsed[k] if isinstance(x, dict)]
                return [parsed]
            if isinstance(parsed, list):
                return [x for x in parsed if isinstance(x, dict)]
            return []
        except Exception as exc:
            last_err = exc
            if attempt < 3:
                time.sleep(2 * attempt)
    raise RuntimeError(f"Gagal extract_poster ({strip_label}): {last_err}")


def normalize_and_validate_record(
    raw: dict[str, Any],
    sumber: str,
    auto_approve: bool = False,
) -> tuple[dict[str, Any], bool]:
    rec = {
        "judul_kajian": _clean_text(raw.get("judul_kajian") or raw.get("judul")),
        "pengisi_kajian": _clean_text(raw.get("pengisi_kajian") or raw.get("pemateri") or raw.get("ustadz")),
        "nama_masjid": _clean_text(raw.get("nama_masjid") or raw.get("masjid") or raw.get("tempat")),
        "kecamatan": _clean_text(raw.get("kecamatan")),
        "kota": _clean_text(raw.get("kota") or raw.get("kabupaten_kota")),
        "tanggal": _clean_text(raw.get("tanggal")),
        "hari": _clean_text(raw.get("hari")),
        "jam": _clean_text(raw.get("jam") or raw.get("waktu")),
        "link_online": _clean_text(raw.get("link_online")),
        "sumber": sumber,
        "status": "menunggu",
    }

    if rec["tanggal"] and re.fullmatch(r"\d{4}-\d{2}-\d{2}", rec["tanggal"]):
        try:
            dt = date.fromisoformat(rec["tanggal"])
            rec["hari"] = HARI_ID[dt.weekday()]
        except ValueError:
            rec["tanggal"] = None
    else:
        rec["tanggal"] = None

    complete = all(
        rec.get(f)
        for f in ("judul_kajian", "pengisi_kajian", "nama_masjid", "kota", "tanggal", "hari", "jam")
    )
    not_summary = not (rec["judul_kajian"] or "").lower().startswith("jadwal kajian ")
    if auto_approve and complete and not_summary:
        rec["status"] = "disetujui"

    filtered = {k: v for k, v in rec.items() if k in ALLOWED_COLUMNS}
    return filtered, complete


def _supabase_cfg(env_map: dict[str, str]) -> tuple[str, dict[str, str]]:
    url = (env_map.get("SUPABASE_URL") or "").rstrip("/")
    key = (
        env_map.get("SUPABASE_SERVICE_ROLE_KEY")
        or env_map.get("SUPABASE_KEY")
        or env_map.get("SUPABASE_ANON_KEY")
        or ""
    )
    if not url or not key:
        raise RuntimeError("SUPABASE_URL atau API key tidak ditemukan di environment maupun .env")
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "Prefer": "return=minimal",
    }
    return f"{url}/rest/v1/{TABLE_NAME}", headers


def is_duplicate_kajian(endpoint: str, headers: dict[str, str], row: dict[str, Any]) -> bool:
    if not row.get("tanggal") or not row.get("kota") or not row.get("judul_kajian"):
        return False
    qs = urllib.parse.urlencode(
        {
            "select": "id",
            "tanggal": f"eq.{row['tanggal']}",
            "kota": f"eq.{row['kota']}",
            "judul_kajian": f"eq.{row['judul_kajian']}",
            "limit": "1",
        }
    )
    req = urllib.request.Request(f"{endpoint}?{qs}", headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return bool(data)


def insert_supabase(endpoint: str, headers: dict[str, str], row: dict[str, Any]) -> None:
    body = json.dumps(row, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(endpoint, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=20) as resp:
        if resp.status not in (200, 201, 204):
            raise RuntimeError(f"HTTP {resp.status} saat insert {row.get('judul_kajian')}")


def run_seed_poster2(env_map: dict[str, str], dry_run: bool = False, auto_approve: bool = False) -> None:
    endpoint, headers = (None, None) if dry_run else _supabase_cfg(env_map)
    inserted = 0
    skipped = 0
    for idx, raw in enumerate(SEED_POSTER2_36, 1):
        row = dict(raw)
        if auto_approve:
            row["status"] = "disetujui"
        payload = {k: v for k, v in row.items() if k in ALLOWED_COLUMNS}
        if dry_run:
            print(f"[SEED-DRY #{idx}] {payload['tanggal']} | {payload['jam']} | {payload['judul_kajian']} | {payload['status']}")
            continue
        if is_duplicate_kajian(endpoint, headers, payload):
            skipped += 1
            print(f"[SEED-SKIP #{idx}] {payload['tanggal']} | {payload['judul_kajian']}")
            continue
        insert_supabase(endpoint, headers, payload)
        inserted += 1
        print(f"[SEED-OK #{idx}] {payload['tanggal']} | {payload['jam']} | {payload['judul_kajian']} | {payload['status']}")
    print(f"Seed poster2 selesai: inserted={inserted}, skipped_dup={skipped}, total={len(SEED_POSTER2_36)}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Ekstrak poster kajian ke Supabase kajian_usulan")
    parser.add_argument("--dry-run", action="store_true", help="Tampilkan hasil tanpa insert ke Supabase")
    parser.add_argument("--calendar-strips", type=int, default=0, help="Potong poster kalender menjadi N strip horizontal")
    parser.add_argument("--auto-approve", action="store_true", help="Set status=disetujui bila validasi kelengkapan lolos")
    parser.add_argument("--seed-poster2", action="store_true", help="Insert 36 sesi terverifikasi poster2.jpeg")
    parser.add_argument("--limit", type=int, default=0, help="Batasi jumlah file yang diproses per run (0 = semua)")
    args = parser.parse_args()

    env_map = load_env_map()

    if args.seed_poster2:
        run_seed_poster2(env_map=env_map, dry_run=args.dry_run, auto_approve=args.auto_approve)
        return 0

    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    FAILED_DIR.mkdir(parents=True, exist_ok=True)

    files = sorted(
        [p for p in INBOX_DIR.iterdir() if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}]
    )
    if args.limit > 0:
        files = files[: args.limit]

    if not files:
        print(f"Tidak ada poster baru di {INBOX_DIR}")
        return 0

    endpoint, headers = (None, None) if args.dry_run else _supabase_cfg(env_map)
    hashes = load_hashes()
    ok_files = 0

    for path in files:
        file_hash = sha256_file(path)
        if not args.dry_run and file_hash in hashes:
            print(f"SKIP (duplikat hash): {path.name}")
            continue

        try:
            sumber = f"poster:{path.name}"
            raw_items: list[dict[str, Any]] = []

            if args.calendar_strips > 1:
                strip_payloads = build_calendar_strip_payloads(path, args.calendar_strips)
                seen_local: set[tuple[str, str, str, str, str]] = set()
                for s_bytes, s_mime, s_label in strip_payloads:
                    part_items = extract_poster(path, env_map, raw_bytes=s_bytes, mime_type=s_mime, strip_label=s_label)
                    print(f"  [{s_label}] {path.name} -> {len(part_items)} item")
                    for obj in part_items:
                        key = (
                            str(obj.get("tanggal") or "").strip().lower(),
                            str(obj.get("kota") or "").strip().lower(),
                            str(obj.get("jam") or obj.get("waktu") or "").strip().lower(),
                            str(obj.get("judul_kajian") or obj.get("judul") or "").strip().lower(),
                            str(obj.get("pengisi_kajian") or obj.get("pemateri") or "").strip().lower(),
                        )
                        if key not in seen_local:
                            seen_local.add(key)
                            raw_items.append(obj)
                    time.sleep(1.0)
            else:
                raw_items = extract_poster(path, env_map, strip_label="full")

            if not raw_items:
                raise RuntimeError("Ekstraksi mengembalikan 0 item")

            inserted_item = 0
            skipped_item = 0
            for idx, raw in enumerate(raw_items, 1):
                payload, complete = normalize_and_validate_record(raw, sumber=sumber, auto_approve=args.auto_approve)
                if args.dry_run:
                    print(f"[DRY-RUN #{idx} ok={complete} status={payload['status']}] {path.name} -> {json.dumps(payload, ensure_ascii=False)}")
                    continue
                if is_duplicate_kajian(endpoint, headers, payload):
                    skipped_item += 1
                    continue
                insert_supabase(endpoint, headers, payload)
                inserted_item += 1

            if not args.dry_run:
                hashes.add(file_hash)
                save_hashes(hashes)
                shutil.move(str(path), str(PROCESSED_DIR / path.name))
                print(f"OK: {path.name} masuk ke {TABLE_NAME} ({inserted_item} baru, {skipped_item} duplikat)")
            ok_files += 1
        except Exception as exc:
            print(f"FAIL: {path.name} -> {exc}")
            if not args.dry_run:
                shutil.move(str(path), str(FAILED_DIR / path.name))

    print(f"Selesai. Diproses: {ok_files}/{len(files)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

