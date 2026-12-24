import os
import sys
import tempfile

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["KDS_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")

from ahp import build_matrix, calculate_ahp  # noqa: E402
from topsis import calculate_topsis  # noqa: E402
from decision import analyze  # noqa: E402


def test_ahp_textbook_example():
    # Üç kriter, tam tutarlı matris: ağırlıklar 0.6 / 0.3 / 0.1 oranında
    m = np.array([[1, 2, 6], [1 / 2, 1, 3], [1 / 6, 1 / 3, 1]])
    r = calculate_ahp(m)
    assert r["weights"] == pytest.approx([0.6, 0.3, 0.1], abs=1e-6)
    assert r["cr"] == pytest.approx(0, abs=1e-6)
    assert r["consistent"]


def test_ahp_inconsistent_detected():
    # A>B, B>C ama C>A -> tutarsız
    m = build_matrix(3, {(0, 1): 9, (1, 2): 9, (0, 2): 1 / 9})
    r = calculate_ahp(m)
    assert r["cr"] > 0.10
    assert not r["consistent"]
    assert sum(r["weights"]) == pytest.approx(1)


def test_ahp_known_cr():
    # Saaty örneği: lambda_max ~ 3.0183, CR ~ 0.0158
    m = np.array([[1, 3, 5], [1 / 3, 1, 3], [1 / 5, 1 / 3, 1]])
    r = calculate_ahp(m)
    assert r["lambda_max"] == pytest.approx(3.0385, abs=1e-3)
    assert r["cr"] == pytest.approx(0.0332, abs=2e-3)


def test_topsis_known_values():
    # Klasik örnek: 3 alternatif, 2 kriter (biri fayda, biri maliyet)
    x = [[250, 16], [200, 20], [300, 12]]
    res = calculate_topsis(x, [0.5, 0.5], [True, False])
    scores = res["scores"]
    # 3. alternatif hem yüksek fayda hem düşük maliyet -> en iyi
    assert np.argmax(scores) == 2
    assert all(0 <= s <= 1 for s in scores)
    # el ile: norm1 = sqrt(250²+200²+300²)=438.748 ; norm2 = sqrt(16²+20²+12²)=28.28
    v0 = 0.5 * 250 / 438.748
    assert res["weighted"][0][0] == pytest.approx(v0, abs=1e-4)


def test_topsis_weights_change_result():
    x = [[100, 10], [60, 2]]
    a = calculate_topsis(x, [0.9, 0.1], [True, False])["scores"]
    b = calculate_topsis(x, [0.1, 0.9], [True, False])["scores"]
    assert a[0] > a[1]
    assert b[1] > b[0]


def test_topsis_single_alternative():
    assert calculate_topsis([[5, 3, 2, 1]], [0.25] * 4, [True, False, True, True])["scores"] == [1.0]


def device(**kw):
    d = dict(device_type="Laptop", age=4, cosmetic_condition=4, hardware_condition=4, fault_status="Yok",
             market_value=10000, repair_cost=0, repair_days=0)
    d.update(kw)
    return d


W = [0.45, 0.15, 0.25, 0.15]


def test_healthy_device_sells_or_donates_not_repair():
    r = analyze(device(), W)
    codes = {x["code"] for x in r["ranking"]}
    assert "repair_sale" not in codes
    assert r["ranking"][0]["code"] == "direct_sale"


def test_safety_hazard_excludes_donation_and_sale():
    r = analyze(device(fault_status="Güvenlik riski", repair_cost=500, repair_days=3), W)
    excluded = {x["code"] for x in r["excluded"]}
    assert {"direct_sale", "donation"} <= excluded


def test_uneconomic_repair_excluded():
    r = analyze(device(fault_status="Çalışmıyor", market_value=3000, repair_cost=5000, repair_days=10), W)
    assert "repair_sale" in {x["code"] for x in r["excluded"]}


def test_user_weights_change_ranking_scores():
    d = device(fault_status="Hafif", repair_cost=500, repair_days=3)
    a = analyze(d, [0.9, 0.03, 0.04, 0.03])
    b = analyze(d, [0.03, 0.04, 0.9, 0.03])
    sa = {x["code"]: x["topsis_score"] for x in a["ranking"]}
    sb = {x["code"]: x["topsis_score"] for x in b["ranking"]}
    assert sa != sb


def test_device_data_changes_economics():
    a = analyze(device(market_value=5000), W)
    b = analyze(device(market_value=20000), W)
    ea = next(x for x in a["ranking"] if x["code"] == "direct_sale")["values"]["economic"]
    eb = next(x for x in b["ranking"] if x["code"] == "direct_sale")["values"]["economic"]
    assert eb > ea * 3


def test_api_flow():
    import app as appmod
    c = appmod.app.test_client()
    devs = c.get("/api/devices").get_json()
    assert len(devs) >= 5
    # doğrulama
    bad = c.post("/api/devices", json={"name": ""})
    assert bad.status_code == 400 and "name" in bad.get_json()["fields"]
    # analiz
    res = c.post("/api/analyses", json={"device_id": devs[-1]["id"]})
    assert res.status_code == 201
    body = res.get_json()
    assert len(body["result"]["ranking"]) >= 2
    top = body["result"]["ranking"][0]["code"]
    # karar onayı
    ok = c.post(f"/api/analyses/{body['id']}/decision", json={"alternative": top})
    assert ok.status_code == 200 and ok.get_json()["decision"]["chosen"] == top
    rep = c.get(f"/api/analyses/{body['id']}/report").get_json()
    assert rep["final_choice"]["code"] == top
    assert c.get("/api/dashboard").get_json()["decided_devices"] >= 1
    # tutarsız AHP uyarısı
    incons = {"0-1": 9, "0-2": 1 / 9, "0-3": 1, "1-2": 9, "1-3": 1, "2-3": 1}
    w = c.post("/api/ahp/calculate", json={"comparisons": incons}).get_json()
    assert w["warning"] and not w["consistent"]
