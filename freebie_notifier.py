"""
Bedava oyun / loot ve PUBG haberlerini takip edip ntfy ile telefona bildirim atar.

Kurulum:
    pip install requests
Çalıştırma:
    NTFY_TOPIC=senin-tahmin-edilemez-konun python freebie_notifier.py
    (Windows PowerShell: $env:NTFY_TOPIC="konun"; python freebie_notifier.py)
"""
import os
import sqlite3
import sys
import time

import requests

NTFY_TOPIC = os.environ.get("NTFY_TOPIC")
NTFY_URL = "https://ntfy.sh"
DB_PATH = os.environ.get("DB_PATH", "seen.db")
PUBG_APPID = 578080
TIMEOUT = 15


# ---------- Kaynaklar: her biri {id, title, message, url, tag} listesi döndürür ----------

def fetch_gamerpower(kind):
    """kind: 'game' veya 'loot' (skin/kozmetik/DLC kampanyaları)."""
    r = requests.get(
        "https://www.gamerpower.com/api/giveaways",
        params={"type": kind, "platform": "pc"},
        timeout=TIMEOUT,
    )
    if r.status_code != 200:  # kampanya yoksa API 201 dönebiliyor
        return []
    items = []
    for g in r.json():
        end = g.get("end_date", "N/A")
        worth = g.get("worth", "N/A")
        items.append({
            "id": f"gp-{g['id']}",
            "title": g["title"],
            "message": f"Değer: {worth} | Bitiş: {end}\n{g.get('description', '')[:200]}",
            "url": g.get("open_giveaway_url") or g.get("gamerpower_url"),
            "tag": "video_game" if kind == "game" else "gift",
        })
    return items


def fetch_pubg_news():
    r = requests.get(
        "https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/",
        params={"appid": PUBG_APPID, "count": 10, "maxlength": 250},
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    items = []
    for n in r.json()["appnews"]["newsitems"]:
        items.append({
            "id": f"pubg-{n['gid']}",
            "title": f"PUBG: {n['title']}",
            "message": n.get("contents", "")[:250],
            "url": n["url"],
            "tag": "newspaper",
        })
    return items


SOURCES = {
    "gamerpower-game": lambda: fetch_gamerpower("game"),
    "gamerpower-loot": lambda: fetch_gamerpower("loot"),
    "pubg-news": fetch_pubg_news,
}


# ---------- Tekrar önleme (SQLite) ----------

def open_db():
    db = sqlite3.connect(DB_PATH)
    db.execute("CREATE TABLE IF NOT EXISTS seen (id TEXT PRIMARY KEY, ts REAL)")
    return db


def is_seen(db, item_id):
    return db.execute("SELECT 1 FROM seen WHERE id = ?", (item_id,)).fetchone() is not None


def mark_seen(db, item_id):
    db.execute("INSERT OR IGNORE INTO seen VALUES (?, ?)", (item_id, time.time()))
    db.commit()


# ---------- Bildirim ----------

def notify(item):
    # JSON ile yayınlıyoruz, böylece Türkçe karakterler başlıkta sorun çıkarmaz
    payload = {
        "topic": NTFY_TOPIC,
        "title": item["title"],
        "message": item["message"] or item["title"],
        "tags": [item["tag"]],
    }
    if item.get("url"):
        payload["click"] = item["url"]
    r = requests.post(NTFY_URL, json=payload, timeout=TIMEOUT)
    r.raise_for_status()


# ---------- Ana akış ----------

def main():
    if not NTFY_TOPIC:
        sys.exit("NTFY_TOPIC ortam değişkenini ayarla (tahmin edilmesi zor bir isim seç).")

    db = open_db()
    first_run = db.execute("SELECT COUNT(*) FROM seen").fetchone()[0] == 0
    new_count = 0

    for name, fetch in SOURCES.items():
        try:
            items = fetch()
        except Exception as e:  # bir kaynak patlarsa diğerleri devam etsin
            print(f"[{name}] hata: {e}")
            continue

        for item in items:
            if is_seen(db, item["id"]):
                continue
            if not first_run:
                try:
                    notify(item)
                except Exception as e:
                    print(f"[{name}] bildirim gönderilemedi: {e}")
                    continue  # seen'e yazma, bir sonraki turda tekrar dene
                new_count += 1
            mark_seen(db, item["id"])

    if first_run:
        print("İlk çalıştırma: mevcut kayıtlar 'görüldü' işaretlendi, bildirim atılmadı.")
        notify({
            "title": "Freebie Notifier hazır",
            "message": "Kurulum tamam. Bundan sonra yeni kampanya ve PUBG haberleri gelecek.",
            "url": None,
            "tag": "white_check_mark",
        })
    else:
        print(f"{new_count} yeni bildirim gönderildi.")


if __name__ == "__main__":
    main()
