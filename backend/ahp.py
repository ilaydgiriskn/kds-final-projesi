"""AHP (Analytic Hierarchy Process) hesaplama modülü.

Ağırlıklar, ikili karşılaştırma matrisinin temel (principal) özvektöründen,
tutarlılık oranı (CR) ise Saaty'nin RI tablosundan hesaplanır.
"""
import numpy as np

# Saaty rastgele tutarlılık indeksi (n = matris boyutu)
RANDOM_INDEX = {1: 0.0, 2: 0.0, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24,
                7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49}
CR_THRESHOLD = 0.10


def build_matrix(n, upper):
    """Üst üçgen karşılaştırmalardan tam karşılıklı (reciprocal) matris kurar.

    upper: {(i, j): değer}  (i < j)  -> a_ij = değer, a_ji = 1/değer
    """
    m = np.ones((n, n), dtype=float)
    for (i, j), v in upper.items():
        v = float(v)
        if not (1 / 9 - 1e-9 <= v <= 9 + 1e-9):
            raise ValueError("Karşılaştırma değerleri 1/9 ile 9 arasında olmalıdır.")
        m[i, j] = v
        m[j, i] = 1.0 / v
    return m


def calculate_ahp(matrix):
    """Matris için ağırlık vektörü, lambda_max, CI ve CR döndürür."""
    a = np.asarray(matrix, dtype=float)
    n = a.shape[0]
    if a.shape != (n, n):
        raise ValueError("Karşılaştırma matrisi kare olmalıdır.")
    if np.any(a <= 0):
        raise ValueError("Matris değerleri pozitif olmalıdır.")

    eigenvalues, eigenvectors = np.linalg.eig(a)
    k = int(np.argmax(eigenvalues.real))
    lambda_max = float(eigenvalues[k].real)
    vec = np.abs(eigenvectors[:, k].real)
    weights = vec / vec.sum()

    ci = (lambda_max - n) / (n - 1) if n > 1 else 0.0
    ci = max(ci, 0.0)
    ri = RANDOM_INDEX.get(n, 1.49)
    cr = ci / ri if ri > 0 else 0.0
    return {
        "weights": weights.tolist(),
        "lambda_max": lambda_max,
        "ci": float(ci),
        "ri": ri,
        "cr": float(cr),
        "consistent": bool(cr <= CR_THRESHOLD),
    }
