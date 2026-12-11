import numpy as np
import pandas as pd


def topsis(df: pd.DataFrame, bobot: dict, tipe: dict, detail: bool = False):
    """
    df    : DataFrame alternatif (baris) x kriteria (kolom), nilai numerik
    bobot : {"Harga": 35, "RAM": 25, ...}  -> otomatis dinormalisasi ke total 1
    tipe  : {"Harga": "cost", "RAM": "benefit", ...}
    detail: True -> kembalikan juga matriks R, Y, A+ dan A-
    """
    kolom = list(df.columns)
    X = df.to_numpy(dtype=float)
    w = np.array([bobot[k] for k in kolom], dtype=float)
    w = w / w.sum()                                   # sum(w) = 1
    is_cost = np.array([tipe[k] == "cost" for k in kolom])

    # Langkah 2: normalisasi
    R = X / np.sqrt((X ** 2).sum(axis=0))
    # Langkah 3: normalisasi terbobot
    Y = R * w
    # Langkah 4: solusi ideal
    a_pos = np.where(is_cost, Y.min(axis=0), Y.max(axis=0))
    a_neg = np.where(is_cost, Y.max(axis=0), Y.min(axis=0))
    # Langkah 5: jarak Euclidean
    d_pos = np.sqrt(((Y - a_pos) ** 2).sum(axis=1))
    d_neg = np.sqrt(((Y - a_neg) ** 2).sum(axis=1))
    # Langkah 6: preferensi
    v = d_neg / (d_pos + d_neg)

    hasil = pd.DataFrame({"D+": d_pos, "D-": d_neg, "V": v}, index=df.index)
    hasil["Ranking"] = hasil["V"].rank(ascending=False, method="min").astype(int)
    hasil = hasil.sort_values("Ranking")

    if not detail:
        return hasil
    langkah = {
        "R": pd.DataFrame(R, index=df.index, columns=kolom),
        "Y": pd.DataFrame(Y, index=df.index, columns=kolom),
        "A+": pd.Series(a_pos, index=kolom),
        "A-": pd.Series(a_neg, index=kolom),
    }
    return hasil, langkah
