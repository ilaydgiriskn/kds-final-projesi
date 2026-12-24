"""TOPSIS yöntemi: ideal çözüme yakınlık puanı hesaplama."""
import numpy as np
import pandas as pd


def calculate_topsis(matrix, weights, benefit, alternatives=None, criteria=None):
    """
    matrix : m alternatif x n kriter karar matrisi
    weights: n kriter ağırlığı (AHP çıktısı)
    benefit: n elemanlı bool listesi (True = fayda, False = maliyet kriteri)
    """
    x = np.asarray(matrix, dtype=float)
    w = np.asarray(weights, dtype=float)
    m, n = x.shape
    if len(w) != n or len(benefit) != n:
        raise ValueError("Ağırlık ve kriter sayıları karar matrisiyle uyuşmuyor.")
    w = w / w.sum()

    # 1) Vektör normalizasyonu
    norms = np.sqrt((x ** 2).sum(axis=0))
    norms[norms == 0] = 1.0
    r = x / norms
    # 2) Ağırlıklı normalize matris
    v = r * w
    # 3) İdeal ve negatif ideal çözümler
    b = np.asarray(benefit, dtype=bool)
    ideal = np.where(b, v.max(axis=0), v.min(axis=0))
    anti = np.where(b, v.min(axis=0), v.max(axis=0))
    # 4) Öklid uzaklıkları
    d_plus = np.sqrt(((v - ideal) ** 2).sum(axis=1))
    d_minus = np.sqrt(((v - anti) ** 2).sum(axis=1))
    denom = d_plus + d_minus
    # İdeal = negatif ideal ise (tek alternatif / aynı değerler) puan 1 kabul edilir
    scores = np.where(denom > 1e-12, d_minus / np.where(denom == 0, 1, denom), 1.0)

    # Kriter bazında ideale yakınlık (açıklama üretimi için): 0 = en kötü, 1 = en iyi
    span = np.abs(ideal - anti)
    per_criterion = np.where(span > 1e-12, np.abs(v - anti) / np.where(span == 0, 1, span), 1.0)

    alt_names = alternatives or [f"A{i + 1}" for i in range(m)]
    crit_names = criteria or [f"C{j + 1}" for j in range(n)]
    table = pd.DataFrame({
        "alternative": alt_names,
        "d_plus": d_plus,
        "d_minus": d_minus,
        "score": scores,
    })
    table["rank"] = table["score"].rank(ascending=False, method="min").astype(int)

    return {
        "normalized": r.tolist(),
        "weighted": v.tolist(),
        "ideal": ideal.tolist(),
        "anti_ideal": anti.tolist(),
        "d_plus": d_plus.tolist(),
        "d_minus": d_minus.tolist(),
        "scores": scores.tolist(),
        "ranks": table["rank"].tolist(),
        "per_criterion": per_criterion.tolist(),
        "criteria": crit_names,
    }
