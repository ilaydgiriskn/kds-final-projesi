"""SQLite veritabanı: şema, bağlantı ve demo verisi."""
import json
import os
import sqlite3

DB_PATH = os.environ.get("KDS_DB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "kds.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS devices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    device_type TEXT NOT NULL,
    brand_model TEXT NOT NULL,
    age REAL NOT NULL,
    cosmetic_condition INTEGER NOT NULL,
    hardware_condition INTEGER NOT NULL,
    fault_status TEXT NOT NULL,
    market_value REAL NOT NULL,
    repair_cost REAL NOT NULL,
    repair_days INTEGER NOT NULL,
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS criteria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    is_benefit INTEGER NOT NULL,
    position INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS ahp_comparisons (
    criterion_i INTEGER NOT NULL REFERENCES criteria(id),
    criterion_j INTEGER NOT NULL REFERENCES criteria(id),
    value REAL NOT NULL,
    PRIMARY KEY (criterion_i, criterion_j)
);
CREATE TABLE IF NOT EXISTS analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id INTEGER NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    matrix_json TEXT NOT NULL,
    weights_json TEXT NOT NULL,
    cr REAL NOT NULL,
    lambda_max REAL NOT NULL,
    result_json TEXT NOT NULL,
    recommended TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS decisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    analysis_id INTEGER NOT NULL UNIQUE REFERENCES analyses(id) ON DELETE CASCADE,
    device_id INTEGER NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
    chosen TEXT NOT NULL,
    note TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);
"""

# Varsayılan AHP karşılaştırmaları (i < j), Saaty ölçeği; sırayla:
# ekonomik, risk, çevresel, sosyal
DEFAULT_COMPARISONS = {(0, 1): 3, (0, 2): 2, (0, 3): 3, (1, 2): 1 / 2, (1, 3): 1, (2, 3): 2}

DEMO_DEVICES = [
    ("Ofis Laptopu", "Laptop", "Lenovo ThinkPad T480", 6, 4, 4, "Yok", 9500, 0, 0, "Sorunsuz çalışıyor, batarya %80."),
    ("Öğrenci Telefonu", "Telefon", "Samsung Galaxy S10", 5, 3, 4, "Orta", 4500, 1200, 5, "Ekran çatlak, dokunmatik zaman zaman yanıt vermiyor."),
    ("Eski Masaüstü", "Masaüstü Bilgisayar", "Dell OptiPlex 7010", 11, 3, 3, "Hafif", 3000, 400, 3, "RAM yuvasında sorun, yavaş açılıyor."),
    ("Sınıf Tableti", "Tablet", "Apple iPad Air 2", 9, 3, 3, "Orta", 2800, 900, 4, "Batarya şişmeye başlamış olabilir, şarj tutmuyor."),
    ("Arızalı Monitör", "Monitör", "LG 24MK430H", 7, 2, 3, "Ağır", 2200, 1800, 10, "Panelde dikey çizgiler var."),
    ("Anakart Arızalı Laptop", "Laptop", "HP Pavilion 15", 8, 2, 2, "Çalışmıyor", 6000, 4800, 14, "Açılmıyor, anakart arızası teşhis edildi."),
    ("Şişmiş Bataryalı Telefon", "Telefon", "Xiaomi Redmi Note 7", 7, 2, 2, "Güvenlik riski", 2500, 700, 3, "Batarya belirgin şekilde şişmiş, arka kapak kalkmış."),
    ("Okul Bağış Tableti", "Tablet", "Samsung Galaxy Tab A", 8, 3, 4, "Yok", 400, 0, 0, "Sorunsuz çalışıyor, yalnızca eski sürüm."),
    ("Kırık Ekranlı Eski Monitör", "Monitör", "Philips 193V", 12, 1, 2, "Çalışmıyor", 500, 700, 7, "Açılmıyor, kasa kırık."),
    ("Yeni Nesil Laptop", "Laptop", "Apple MacBook Air M1", 3, 5, 5, "Yok", 28000, 0, 0, "Kutulu, tüm aksesuarlar mevcut."),
]


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(seed=True):
    from decision import CRITERIA
    conn = get_conn()
    conn.executescript(SCHEMA)
    if conn.execute("SELECT COUNT(*) FROM criteria").fetchone()[0] == 0:
        for pos, (code, name, benefit, _unit) in enumerate(CRITERIA):
            conn.execute("INSERT INTO criteria (code, name, is_benefit, position) VALUES (?,?,?,?)",
                         (code, name, int(benefit), pos))
        ids = [r["id"] for r in conn.execute("SELECT id FROM criteria ORDER BY position")]
        for (i, j), v in DEFAULT_COMPARISONS.items():
            conn.execute("INSERT INTO ahp_comparisons VALUES (?,?,?)", (ids[i], ids[j], v))
    if seed and conn.execute("SELECT COUNT(*) FROM devices").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO devices (name, device_type, brand_model, age, cosmetic_condition, hardware_condition,"
            " fault_status, market_value, repair_cost, repair_days, notes) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            DEMO_DEVICES)
    conn.commit()
    conn.close()
