"""Cihaz özelliklerinden beş alternatifin kriter değerlerini üretir ve TOPSIS uygular.

Tüm varsayımlar ASSUMPTIONS içinde açıkça listelenir; rastgele değer üretilmez.
"""
from topsis import calculate_topsis

ALTERNATIVES = {
    "direct_sale": "Direkt satış",
    "repair_sale": "Tamir edip satış",
    "parts_sale": "Parça olarak satış",
    "donation": "Bağış",
    "recycling": "E-atık geri dönüşümü",
}

# (kod, ad, fayda mı?, birim)
CRITERIA = [
    ("economic", "Net ekonomik kazanç", True, "TL"),
    ("risk", "Tamir riski ve süresi", False, "puan (0-100)"),
    ("environmental", "Çevresel fayda", True, "puan (0-100)"),
    ("social", "Sosyal fayda", True, "puan (0-100)"),
]

DEVICE_TYPES = ["Laptop", "Telefon", "Tablet", "Masaüstü Bilgisayar", "Monitör", "Diğer"]
FAULT_LEVELS = ["Yok", "Hafif", "Orta", "Ağır", "Çalışmıyor", "Güvenlik riski"]

# Arıza düzeyi indeksine göre şiddet (0-4) ve satış değer katsayısı
SEVERITY = [0, 1, 2, 3, 4, 4]
SALE_DISCOUNT = [1.0, 0.85, 0.65, 0.45, 0.25, 0.0]
REPAIR_RISK_BASE = [10, 20, 35, 55, 70, 70]

COMMISSION = 0.08          # satış komisyonu / platform gideri
REPAIR_EXTRA = 0.10        # tamirde test, temizlik, nakliye gibi ek giderler (tamir maliyetinin oranı)
PARTS_COST = 0.15          # söküm, ilan ve kargo giderleri (parça brüt gelirinin oranı)
PARTS_RATIO = {"Laptop": 0.45, "Telefon": 0.40, "Tablet": 0.35,
               "Masaüstü Bilgisayar": 0.50, "Monitör": 0.30, "Diğer": 0.25}
MATERIAL_VALUE = {"Laptop": 150, "Telefon": 60, "Tablet": 80,
                  "Masaüstü Bilgisayar": 200, "Monitör": 70, "Diğer": 40}

ASSUMPTIONS = [
    "Girilen piyasa değeri, cihazın sorunsuz çalışır haldeki tahmini ikinci el değeridir.",
    f"Satışlarda %{int(COMMISSION * 100)} komisyon/platform gideri varsayılmıştır.",
    f"Tamirde, tamir maliyetinin %{int(REPAIR_EXTRA * 100)}'u kadar ek gider (test, temizlik, nakliye) varsayılmıştır.",
    f"Parça satışında brüt gelirin %{int(PARTS_COST * 100)}'i söküm/ilan/kargo gideri sayılmıştır; "
    "parça değeri cihaz türüne göre piyasa değerinin %25-%50'si, donanım durumuna göre %20-%100'ü kadardır.",
    "Arıza düzeyine göre direkt satış değeri: Yok %100, Hafif %85, Orta %65, Ağır %45, Çalışmıyor %25.",
    "Geri dönüşüm geliri cihaz türüne göre sabit bir geri kazanım değeridir (ör. Laptop 150 TL, Telefon 60 TL).",
    "Bağışın doğrudan parasal getirisi 0 TL kabul edilmiştir.",
    "Çevresel ve sosyal fayda puanları, cihazın kalan ömrü (yaş) ve kullanılabilirlik skoru ile hesaplanan 0-100 arası göstergelerdir.",
]


def _clamp(x, lo, hi):
    return max(lo, min(hi, x))


def _usability(d, fixed=False):
    """0-1 arası kullanılabilirlik skoru. fixed=True: arıza giderilmiş durum."""
    sev = 0 if fixed else SEVERITY[FAULT_LEVELS.index(d["fault_status"])]
    return 0.5 * d["hardware_condition"] / 5 + 0.2 * d["cosmetic_condition"] / 5 + 0.3 * (1 - sev / 4)


def _risk(base, days, extra=0.0):
    return _clamp(base + 20 * min(days, 60) / 60 + extra, 0, 100)


def evaluate_alternatives(d):
    """Her alternatif için uygunluk, kriter değerleri ve hesap ayrıntılarını döndürür."""
    fault_idx = FAULT_LEVELS.index(d["fault_status"])
    sev = SEVERITY[fault_idx]
    mv = float(d["market_value"])
    cos_f = 0.8 + 0.05 * (d["cosmetic_condition"] - 1)
    hw = d["hardware_condition"]
    age = float(d["age"])
    life = _clamp(1 - age / 12, 0.15, 1.0)
    safety = d["fault_status"] == "Güvenlik riski"
    repair_cost = float(d["repair_cost"])
    repair_days = float(d["repair_days"])
    u_now, u_fix = _usability(d), _usability(d, fixed=True)
    out = {}

    def add(code, eligible, reason, econ, risk, env, soc, days, detail):
        out[code] = {
            "code": code, "name": ALTERNATIVES[code], "eligible": eligible,
            "exclusion_reason": None if eligible else reason,
            "values": {"economic": round(econ, 2), "risk": round(risk, 2),
                       "environmental": round(env, 2), "social": round(soc, 2)},
            "est_days": days, "detail": detail,
        }

    # 1) Direkt satış
    net = mv * cos_f * SALE_DISCOUNT[fault_idx] * (1 - COMMISSION)
    days = 7 + 3 * sev
    reason = None
    if safety:
        reason = "Güvenlik riski taşıyan cihaz doğrudan satılamaz."
    elif d["fault_status"] == "Çalışmıyor":
        reason = "Çalışmayan cihaz olduğu gibi satışa uygun değil; tamir veya parça satışı değerlendirilmelidir."
    elif mv <= 0:
        reason = "Piyasa değeri girilmediği için satış kazancı hesaplanamıyor."
    add("direct_sale", reason is None, reason, net,
        _risk(5 + 6 * sev, days), 30 + 60 * life * u_now, 15 + 35 * u_now, days,
        f"Piyasa değeri x kozmetik katsayı ({cos_f:.2f}) x arıza katsayısı "
        f"({SALE_DISCOUNT[fault_idx]:.2f}) x (1 - komisyon)")

    # 2) Tamir edip satış
    net = mv * cos_f * (1 - COMMISSION) - repair_cost * (1 + REPAIR_EXTRA)
    days = repair_days + 7
    reason = None
    if fault_idx == 0 and repair_cost <= 0:
        reason = "Cihazda arıza bulunmadığı için tamir gerekmiyor."
    elif net <= 0:
        reason = "Tamir maliyeti satış gelirini aştığı için ekonomik değil."
    elif repair_days > 90:
        reason = "Tamir süresi 90 günü aştığı için uygulanabilir değil."
    add("repair_sale", reason is None, reason, net,
        _risk(REPAIR_RISK_BASE[fault_idx], days, 10 * min(repair_cost / mv, 1) if mv > 0 else 10),
        35 + 60 * life * u_fix, 15 + 45 * u_fix, days,
        f"Piyasa değeri x kozmetik katsayı x (1 - komisyon) - tamir maliyeti x {1 + REPAIR_EXTRA:.2f}")

    # 3) Parça olarak satış
    ratio = PARTS_RATIO[d["device_type"]]
    hw_f = 0.2 + 0.2 * (hw - 1)
    gross = mv * ratio * hw_f
    net = gross * (1 - PARTS_COST)
    days = 14
    reason = None
    if net <= 0:
        reason = "Satılabilir parça değeri bulunmuyor."
    add("parts_sale", reason is None, reason, net,
        _risk(15 + 4 * (5 - hw), days, 20 if safety else 0), 30 + 4 * hw, 20, days,
        f"Piyasa değeri x parça oranı ({ratio:.2f}) x donanım katsayısı ({hw_f:.1f}) x (1 - söküm gideri)")

    # 4) Bağış
    reason = None
    if safety:
        reason = "Güvenlik riski taşıyan cihaz bağışlanamaz."
    elif sev >= 2:
        reason = "Orta ve üzeri arızalı cihazlar bağışa uygun değil."
    elif hw < 3:
        reason = "Donanım durumu bağış için yetersiz (en az 3 gerekir)."
    elif age > 10:
        reason = "Cihaz yaşı 10 yılı aştığı için bağış kapsamı dışında."
    add("donation", reason is None, reason, 0.0,
        _risk(5 + 5 * sev, 5), 30 + 65 * life * u_now, 20 + 75 * u_now, 5,
        "Parasal getiri 0 TL; sosyal fayda kullanılabilirlik skoruna göre belirlenir")

    # 5) E-atık geri dönüşümü (her zaman uygun)
    add("recycling", True, None, float(MATERIAL_VALUE[d["device_type"]]),
        _risk(2, 3), 30.0, 10.0, 3,
        f"Cihaz türüne göre sabit geri kazanım değeri ({MATERIAL_VALUE[d['device_type']]} TL)")
    return out


def _fmt(v):
    return f"{v:,.0f}".replace(",", ".")


def analyze(device, weights):
    """Cihaz + AHP ağırlıkları -> TOPSIS sıralaması ve gerekçeler."""
    evaluated = evaluate_alternatives(device)
    eligible = [a for a in evaluated.values() if a["eligible"]]
    excluded = [a for a in evaluated.values() if not a["eligible"]]
    codes = [c[0] for c in CRITERIA]
    matrix = [[a["values"][c] for c in codes] for a in eligible]
    t = calculate_topsis(matrix, weights, [c[2] for c in CRITERIA],
                         [a["name"] for a in eligible], [c[1] for c in CRITERIA])

    ranking = []
    for i, a in enumerate(eligible):
        per = t["per_criterion"][i]
        strong = [CRITERIA[j][1] for j in range(len(codes)) if per[j] >= 0.7]
        weak = [CRITERIA[j][1] for j in range(len(codes)) if per[j] <= 0.3]
        ranking.append({
            **a, "topsis_score": t["scores"][i], "d_plus": t["d_plus"][i], "d_minus": t["d_minus"][i],
            "rank": t["ranks"][i], "strengths": strong, "weaknesses": weak,
            "criterion_closeness": dict(zip(codes, per)),
        })
    ranking.sort(key=lambda r: (r["rank"], -r["values"]["economic"]))
    for pos, r in enumerate(ranking, 1):
        r["rank"] = pos

    for r in ranking:
        r["reason"] = _reason(r, len(ranking), device)
    for r in ranking[:3]:
        r["pros"], r["cons"] = _pros_cons(r, device)

    best = ranking[0]
    recommendation = (
        f"Sistem önerisi: {best['name']}. TOPSIS puanı {best['topsis_score']:.3f} ile "
        f"{len(ranking)} uygun alternatif arasında ideal çözüme en yakın seçenektir. "
        f"Tahmini net kazanç {_fmt(best['values']['economic'])} TL. "
        + (f"Güçlü yönleri: {', '.join(best['strengths'])}. " if best["strengths"] else "")
        + "Nihai karar kullanıcıya aittir."
    )
    return {
        "criteria": [{"code": c[0], "name": c[1], "benefit": c[2], "unit": c[3]} for c in CRITERIA],
        "weights": list(map(float, weights)),
        "ranking": ranking,
        "excluded": excluded,
        "decision_matrix": matrix,
        "topsis": {k: t[k] for k in ("normalized", "weighted", "ideal", "anti_ideal")},
        "recommendation": recommendation,
        "recommended": best["code"],
        "assumptions": ASSUMPTIONS,
    }


def _reason(r, total, device):
    v = r["values"]
    text = (f"{r['rank']}. sırada: TOPSIS puanı {r['topsis_score']:.3f} "
            f"(ideale uzaklık {r['d_plus']:.3f}, negatif ideale uzaklık {r['d_minus']:.3f}). "
            f"Net ekonomik kazanç {_fmt(v['economic'])} TL, risk/süre puanı {v['risk']:.0f}, "
            f"çevresel fayda {v['environmental']:.0f}, sosyal fayda {v['social']:.0f}. ")
    if r["strengths"]:
        text += f"Güçlü olduğu kriterler: {', '.join(r['strengths'])}. "
    if r["weaknesses"]:
        text += f"Zayıf olduğu kriterler: {', '.join(r['weaknesses'])}. "
    if not r["strengths"] and not r["weaknesses"]:
        text += "Kriterlerde dengeli bir profil sergiliyor. "
    return text.strip()


def _pros_cons(r, device):
    v = r["values"]
    pros, cons = [], []
    names = {c[0]: c[1] for c in CRITERIA}
    for code, per in r["criterion_closeness"].items():
        if per >= 0.7:
            pros.append(f"{names[code]} açısından alternatifler arasında üst düzeyde.")
        elif per <= 0.3:
            cons.append(f"{names[code]} açısından alternatifler arasında zayıf.")
    if v["economic"] > 0:
        pros.append(f"Tahmini net kazanç {_fmt(v['economic'])} TL.")
    else:
        cons.append("Doğrudan parasal getirisi yok veya çok düşük.")
    if r["est_days"] <= 7:
        pros.append(f"Hızlı uygulanabilir (~{r['est_days']:.0f} gün).")
    elif r["est_days"] >= 30:
        cons.append(f"Uzun süre gerektirir (~{r['est_days']:.0f} gün).")
    if v["risk"] >= 50:
        cons.append("Risk/süre puanı yüksek.")
    if r["code"] == "repair_sale":
        cons.append(f"{_fmt(device['repair_cost'])} TL tamir yatırımı gerektirir ve tamir başarısızlık riski taşır.")
    if r["code"] == "parts_sale":
        cons.append("Söküm ve çok sayıda parça için ayrı ilan/satış yönetimi gerekir.")
    if r["code"] == "recycling":
        pros.append("Veri güvenliği ve yasal e-atık yükümlülüğü açısından risksiz.")
    if r["code"] == "donation":
        pros.append("Toplumsal yarar sağlar.")
    return pros, cons
