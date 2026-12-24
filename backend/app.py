"""Flask API: Elektronik Cihaz Değerlendirme Karar Destek Sistemi."""
import json
import os

from flask import Flask, jsonify, request, send_from_directory

import database as db
from ahp import build_matrix, calculate_ahp
from decision import ALTERNATIVES, CRITERIA, DEVICE_TYPES, FAULT_LEVELS, analyze

DIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend", "dist")
app = Flask(__name__, static_folder=None)
N = len(CRITERIA)
PAIRS = [(i, j) for i in range(N) for j in range(i + 1, N)]


@app.after_request
def cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    resp.headers["Access-Control-Allow-Methods"] = "GET,POST,PUT,DELETE,OPTIONS"
    return resp


class ApiError(Exception):
    def __init__(self, message, status=400, fields=None):
        self.message, self.status, self.fields = message, status, fields or {}


@app.errorhandler(ApiError)
def handle_api_error(e):
    return jsonify({"error": e.message, "fields": e.fields}), e.status


@app.errorhandler(404)
def not_found(_e):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Kaynak bulunamadı."}), 404
    index = os.path.join(DIST, "index.html")
    if os.path.exists(index):
        return send_from_directory(DIST, "index.html")
    return jsonify({"error": "Sayfa bulunamadı. Arayüz için frontend klasörünü çalıştırın."}), 404


@app.errorhandler(500)
def server_error(_e):
    return jsonify({"error": "Beklenmeyen bir sunucu hatası oluştu."}), 500


# ---------------------------------------------------------------- doğrulama
def validate_device(data):
    errors, clean = {}, {}
    if not isinstance(data, dict):
        raise ApiError("Geçersiz istek gövdesi.")

    def text(key, label, required=True, maxlen=200):
        v = str(data.get(key) or "").strip()
        if required and not v:
            errors[key] = f"{label} zorunludur."
        elif len(v) > maxlen:
            errors[key] = f"{label} en fazla {maxlen} karakter olabilir."
        clean[key] = v

    def number(key, label, lo, hi, integer=False):
        raw = data.get(key)
        try:
            if raw is None or str(raw).strip() == "":
                raise ValueError
            v = float(raw)
            if integer and v != int(v):
                raise ValueError
        except (TypeError, ValueError):
            errors[key] = f"{label} için geçerli bir {'tam sayı' if integer else 'sayı'} giriniz."
            return
        if not lo <= v <= hi:
            errors[key] = f"{label} {lo} ile {hi} arasında olmalıdır."
            return
        clean[key] = int(v) if integer else v

    text("name", "Cihaz adı")
    text("brand_model", "Marka ve model")
    text("notes", "Açıklama", required=False, maxlen=1000)
    if data.get("device_type") not in DEVICE_TYPES:
        errors["device_type"] = "Geçerli bir cihaz türü seçiniz."
    else:
        clean["device_type"] = data["device_type"]
    if data.get("fault_status") not in FAULT_LEVELS:
        errors["fault_status"] = "Geçerli bir arıza durumu seçiniz."
    else:
        clean["fault_status"] = data["fault_status"]
    number("age", "Cihaz yaşı", 0, 40)
    number("cosmetic_condition", "Kozmetik durum", 1, 5, True)
    number("hardware_condition", "Donanım durumu", 1, 5, True)
    number("market_value", "İkinci el piyasa değeri", 0, 10_000_000)
    number("repair_cost", "Tamir maliyeti", 0, 10_000_000)
    number("repair_days", "Tamir süresi", 0, 365, True)
    if not errors and clean["fault_status"] != "Yok" and clean["market_value"] <= 0:
        errors["market_value"] = "Arızalı cihazlar için piyasa değeri 0'dan büyük olmalıdır."
    if errors:
        raise ApiError("Formda hatalar var. Lütfen işaretli alanları düzeltin.", 400, errors)
    return clean


def parse_comparisons(raw):
    """{'0-1': 3, ...} -> (matris, karşılaştırma sözlüğü)"""
    if not isinstance(raw, dict):
        raise ApiError("AHP karşılaştırmaları geçersiz.")
    upper, comps = {}, {}
    for i, j in PAIRS:
        key = f"{i}-{j}"
        try:
            v = float(raw[key])
        except (KeyError, TypeError, ValueError):
            raise ApiError(f"'{CRITERIA[i][1]} / {CRITERIA[j][1]}' karşılaştırması eksik veya geçersiz.")
        if not (1 / 9 - 1e-9 <= v <= 9 + 1e-9):
            raise ApiError("Karşılaştırma değerleri 1/9 ile 9 arasında olmalıdır.")
        upper[(i, j)], comps[key] = v, v
    return build_matrix(N, upper), comps


def load_saved_comparisons(conn):
    ids = [r["id"] for r in conn.execute("SELECT id FROM criteria ORDER BY position")]
    pos = {cid: k for k, cid in enumerate(ids)}
    comps = {}
    for r in conn.execute("SELECT * FROM ahp_comparisons"):
        comps[f"{pos[r['criterion_i']]}-{pos[r['criterion_j']]}"] = r["value"]
    return comps


def ahp_payload(comps):
    matrix, comps = parse_comparisons(comps)
    res = calculate_ahp(matrix)
    res["matrix"] = matrix.tolist()
    res["comparisons"] = comps
    res["criteria"] = [{"code": c[0], "name": c[1], "benefit": c[2]} for c in CRITERIA]
    res["warning"] = None if res["consistent"] else (
        f"Tutarlılık oranı (CR = {res['cr']:.3f}) 0,10 sınırını aşıyor. Karşılaştırmalarınız tutarsız; "
        "lütfen kriter önem derecelerini gözden geçirin.")
    return res


def row_to_device(r):
    return dict(r)


# ---------------------------------------------------------------- uçlar
@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/meta")
def meta():
    return {"device_types": DEVICE_TYPES, "fault_levels": FAULT_LEVELS, "alternatives": ALTERNATIVES,
            "criteria": [{"code": c[0], "name": c[1], "benefit": c[2]} for c in CRITERIA]}


@app.get("/api/devices")
def list_devices():
    conn = db.get_conn()
    rows = conn.execute("SELECT * FROM devices ORDER BY id DESC").fetchall()
    out = []
    for r in rows:
        d = row_to_device(r)
        a = conn.execute("SELECT id, recommended FROM analyses WHERE device_id=? ORDER BY id DESC LIMIT 1",
                         (r["id"],)).fetchone()
        dec = conn.execute("SELECT chosen FROM decisions WHERE device_id=? ORDER BY id DESC LIMIT 1",
                           (r["id"],)).fetchone() if a else None
        d["latest_analysis_id"] = a["id"] if a else None
        d["recommended"] = a["recommended"] if a else None
        d["decision"] = dec["chosen"] if dec else None
        d["status"] = "Karar verildi" if dec else ("Analiz edildi" if a else "Kayıtlı")
        out.append(d)
    conn.close()
    return jsonify(out)


@app.post("/api/devices")
def create_device():
    c = validate_device(request.get_json(silent=True))
    conn = db.get_conn()
    cur = conn.execute(
        "INSERT INTO devices (name, device_type, brand_model, age, cosmetic_condition, hardware_condition,"
        " fault_status, market_value, repair_cost, repair_days, notes) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (c["name"], c["device_type"], c["brand_model"], c["age"], c["cosmetic_condition"],
         c["hardware_condition"], c["fault_status"], c["market_value"], c["repair_cost"],
         c["repair_days"], c["notes"]))
    conn.commit()
    row = conn.execute("SELECT * FROM devices WHERE id=?", (cur.lastrowid,)).fetchone()
    conn.close()
    return jsonify(row_to_device(row)), 201


def get_device_or_404(conn, device_id):
    row = conn.execute("SELECT * FROM devices WHERE id=?", (device_id,)).fetchone()
    if not row:
        raise ApiError("Cihaz bulunamadı.", 404)
    return row


@app.get("/api/devices/<int:device_id>")
def get_device(device_id):
    conn = db.get_conn()
    d = row_to_device(get_device_or_404(conn, device_id))
    conn.close()
    return jsonify(d)


@app.put("/api/devices/<int:device_id>")
def update_device(device_id):
    c = validate_device(request.get_json(silent=True))
    conn = db.get_conn()
    get_device_or_404(conn, device_id)
    conn.execute(
        "UPDATE devices SET name=?, device_type=?, brand_model=?, age=?, cosmetic_condition=?,"
        " hardware_condition=?, fault_status=?, market_value=?, repair_cost=?, repair_days=?, notes=? WHERE id=?",
        (c["name"], c["device_type"], c["brand_model"], c["age"], c["cosmetic_condition"],
         c["hardware_condition"], c["fault_status"], c["market_value"], c["repair_cost"],
         c["repair_days"], c["notes"], device_id))
    conn.commit()
    d = row_to_device(conn.execute("SELECT * FROM devices WHERE id=?", (device_id,)).fetchone())
    conn.close()
    return jsonify(d)


@app.delete("/api/devices/<int:device_id>")
def delete_device(device_id):
    conn = db.get_conn()
    get_device_or_404(conn, device_id)
    conn.execute("DELETE FROM devices WHERE id=?", (device_id,))
    conn.commit()
    conn.close()
    return jsonify({"deleted": device_id})


@app.get("/api/ahp")
def get_ahp():
    conn = db.get_conn()
    comps = load_saved_comparisons(conn)
    conn.close()
    return jsonify(ahp_payload(comps))


@app.post("/api/ahp/calculate")
def calc_ahp():
    body = request.get_json(silent=True) or {}
    return jsonify(ahp_payload(body.get("comparisons")))


@app.put("/api/ahp")
def save_ahp():
    body = request.get_json(silent=True) or {}
    payload = ahp_payload(body.get("comparisons"))
    conn = db.get_conn()
    ids = [r["id"] for r in conn.execute("SELECT id FROM criteria ORDER BY position")]
    conn.execute("DELETE FROM ahp_comparisons")
    for i, j in PAIRS:
        conn.execute("INSERT INTO ahp_comparisons VALUES (?,?,?)",
                     (ids[i], ids[j], payload["comparisons"][f"{i}-{j}"]))
    conn.commit()
    conn.close()
    return jsonify(payload)


@app.post("/api/analyses")
def run_analysis():
    body = request.get_json(silent=True) or {}
    try:
        device_id = int(body.get("device_id"))
    except (TypeError, ValueError):
        raise ApiError("Analiz için bir cihaz seçiniz.", 400, {"device_id": "Cihaz seçiniz."})
    conn = db.get_conn()
    device = row_to_device(get_device_or_404(conn, device_id))
    comps = body.get("comparisons") or load_saved_comparisons(conn)
    ahp = ahp_payload(comps)
    result = analyze(device, ahp["weights"])
    result["ahp"] = {k: ahp[k] for k in ("matrix", "comparisons", "weights", "lambda_max", "ci", "ri", "cr",
                                         "consistent", "warning")}
    cur = conn.execute(
        "INSERT INTO analyses (device_id, matrix_json, weights_json, cr, lambda_max, result_json, recommended)"
        " VALUES (?,?,?,?,?,?,?)",
        (device_id, json.dumps(ahp["matrix"]), json.dumps(ahp["weights"]), ahp["cr"], ahp["lambda_max"],
         json.dumps(result, ensure_ascii=False), result["recommended"]))
    conn.commit()
    out = analysis_detail(conn, cur.lastrowid)
    conn.close()
    return jsonify(out), 201


def analysis_detail(conn, analysis_id):
    a = conn.execute("SELECT * FROM analyses WHERE id=?", (analysis_id,)).fetchone()
    if not a:
        raise ApiError("Analiz bulunamadı.", 404)
    device = conn.execute("SELECT * FROM devices WHERE id=?", (a["device_id"],)).fetchone()
    dec = conn.execute("SELECT * FROM decisions WHERE analysis_id=?", (analysis_id,)).fetchone()
    return {
        "id": a["id"], "created_at": a["created_at"], "device": dict(device) if device else None,
        "result": json.loads(a["result_json"]),
        "decision": dict(dec) if dec else None,
    }


@app.get("/api/analyses")
def list_analyses():
    conn = db.get_conn()
    rows = conn.execute(
        "SELECT a.id, a.created_at, a.recommended, a.cr, d.name AS device_name, d.device_type, "
        "d.id AS device_id, dec.chosen FROM analyses a JOIN devices d ON d.id=a.device_id "
        "LEFT JOIN decisions dec ON dec.analysis_id=a.id ORDER BY a.id DESC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.get("/api/analyses/<int:analysis_id>")
def get_analysis(analysis_id):
    conn = db.get_conn()
    out = analysis_detail(conn, analysis_id)
    conn.close()
    return jsonify(out)


@app.post("/api/analyses/<int:analysis_id>/decision")
def confirm_decision(analysis_id):
    body = request.get_json(silent=True) or {}
    chosen = body.get("alternative")
    conn = db.get_conn()
    detail = analysis_detail(conn, analysis_id)
    eligible = [r["code"] for r in detail["result"]["ranking"]]
    if chosen not in eligible:
        conn.close()
        raise ApiError("Seçilen alternatif bu analiz için uygun alternatifler arasında değil.", 400)
    note = str(body.get("note") or "")[:500]
    conn.execute("DELETE FROM decisions WHERE analysis_id=?", (analysis_id,))
    conn.execute("INSERT INTO decisions (analysis_id, device_id, chosen, note) VALUES (?,?,?,?)",
                 (analysis_id, detail["device"]["id"], chosen, note))
    conn.commit()
    out = analysis_detail(conn, analysis_id)
    conn.close()
    return jsonify(out)


@app.get("/api/analyses/<int:analysis_id>/report")
def report(analysis_id):
    conn = db.get_conn()
    detail = analysis_detail(conn, analysis_id)
    conn.close()
    r = detail["result"]
    ranking = r["ranking"]
    chosen = detail["decision"]["chosen"] if detail["decision"] else None
    return jsonify({
        "analysis_id": detail["id"], "created_at": detail["created_at"], "device": detail["device"],
        "criteria": [{"name": c["name"], "benefit": c["benefit"], "weight": w}
                     for c, w in zip(r["criteria"], r["weights"])],
        "ahp": r["ahp"], "ranking": ranking, "excluded": r["excluded"],
        "recommendation": r["recommendation"], "recommended": r["recommended"],
        "assumptions": r["assumptions"],
        "final_choice": {"code": chosen, "name": ALTERNATIVES.get(chosen), "note": detail["decision"]["note"],
                         "decided_at": detail["decision"]["created_at"]} if chosen else None,
        "agrees_with_system": (chosen == ranking[0]["code"]) if chosen else None,
    })


@app.get("/api/dashboard")
def dashboard():
    conn = db.get_conn()
    devices = conn.execute("SELECT * FROM devices").fetchall()
    counts = {"sale": 0, "donation": 0, "recycling": 0}
    dist = {k: 0 for k in ALTERNATIVES}
    analyzed = decided = 0
    for d in devices:
        a = conn.execute("SELECT id, recommended FROM analyses WHERE device_id=? ORDER BY id DESC LIMIT 1",
                         (d["id"],)).fetchone()
        if not a:
            continue
        analyzed += 1
        dec = conn.execute("SELECT chosen FROM decisions WHERE analysis_id=?", (a["id"],)).fetchone()
        if dec:
            decided += 1
        eff = dec["chosen"] if dec else a["recommended"]
        dist[eff] += 1
        if eff in ("direct_sale", "repair_sale", "parts_sale"):
            counts["sale"] += 1
        elif eff == "donation":
            counts["donation"] += 1
        else:
            counts["recycling"] += 1
    recent = conn.execute(
        "SELECT a.id, a.created_at, a.recommended, d.name AS device_name, dec.chosen FROM analyses a "
        "JOIN devices d ON d.id=a.device_id LEFT JOIN decisions dec ON dec.analysis_id=a.id "
        "ORDER BY a.id DESC LIMIT 6").fetchall()
    total_value = conn.execute("SELECT COALESCE(SUM(market_value),0) FROM devices").fetchone()[0]
    conn.close()
    return jsonify({
        "total_devices": len(devices), "analyzed_devices": analyzed, "decided_devices": decided,
        "sale_devices": counts["sale"], "donation_devices": counts["donation"],
        "recycling_devices": counts["recycling"], "total_value": total_value,
        "distribution": [{"code": k, "name": ALTERNATIVES[k], "value": v} for k, v in dist.items()],
        "recent": [dict(r) for r in recent],
    })


@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
def frontend(path):
    full = os.path.join(DIST, path)
    if path and os.path.isfile(full):
        return send_from_directory(DIST, path)
    if os.path.exists(os.path.join(DIST, "index.html")):
        return send_from_directory(DIST, "index.html")
    return jsonify({"message": "KDS API çalışıyor. Arayüz için frontend klasöründe 'npm run dev' çalıştırın."})


db.init_db()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
