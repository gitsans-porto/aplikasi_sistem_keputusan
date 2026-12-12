import streamlit as st
import pandas as pd
from topsis import topsis
from database import (
    init_db,
    ambil_kriteria,
    ambil_alternatif,
    ambil_matriks_terpilih,
)

st.set_page_config(page_title="SPK Pemilihan Laptop (TOPSIS)", layout="wide")
init_db()

st.title("SPK Pemilihan Laptop (TOPSIS)")

df_kriteria = ambil_kriteria()
df_alternatif = ambil_alternatif()
semua_laptop = df_alternatif["label"].tolist()

# 1. User memilih minimal 4 alternatif laptop dari database
pilihan_laptop = st.multiselect(
    "Pilih Alternatif Laptop (minimal 4 laptop):",
    options=semua_laptop,
    default=[],
    placeholder="Pilih minimal 4 alternatif laptop...",
)

if len(pilihan_laptop) < 4:
    st.warning(
        f"Saat ini baru {len(pilihan_laptop)} laptop dipilih. "
        "Pilih minimal 4 alternatif laptop untuk melanjutkan perhitungan TOPSIS."
    )
else:
    # Kolom-kolom kriteria otomatis terisi dari database sesuai laptop yang dipilih
    data = ambil_matriks_terpilih(pilihan_laptop)
    st.subheader("Pilihan Laptop & Spesifikasinya")
    data = st.data_editor(data, num_rows="dynamic")

    st.subheader("Tentukan Kepentingan dan Tipe Atribut")
    peta_bobot_db = dict(zip(df_kriteria["nama"], df_kriteria["bobot"]))
    peta_tipe_db = dict(zip(df_kriteria["nama"], df_kriteria["tipe"]))

    def _sinkron_dari_slider(nama_krit: str) -> None:
        st.session_state[f"num_{nama_krit}"] = st.session_state[f"bobot_{nama_krit}"]

    def _sinkron_dari_input(nama_krit: str) -> None:
        st.session_state[f"bobot_{nama_krit}"] = st.session_state[f"num_{nama_krit}"]

    bobot, tipe = {}, {}
    for k in data.columns:
        c1, c2, c3 = st.columns([2.2, 0.9, 1.1])
        bobot_awal = min(100.0, max(1.0, float(peta_bobot_db.get(k, 15.0))))
        tipe_awal = peta_tipe_db.get(k, "benefit")

        if f"bobot_{k}" not in st.session_state:
            st.session_state[f"bobot_{k}"] = bobot_awal
        if f"num_{k}" not in st.session_state:
            st.session_state[f"num_{k}"] = float(st.session_state[f"bobot_{k}"])

        c1.slider(
            f"Bobot {k} (%)",
            min_value=1.0,
            max_value=100.0,
            step=0.01,
            format="%.2f%%",
            key=f"bobot_{k}",
            on_change=_sinkron_dari_slider,
            args=(k,),
        )
        c2.number_input(
            f"Manual {k} (%)",
            min_value=1.0,
            max_value=100.0,
            step=0.01,
            format="%.2f",
            key=f"num_{k}",
            on_change=_sinkron_dari_input,
            args=(k,),
        )
        bobot[k] = float(st.session_state[f"bobot_{k}"])
        tipe[k] = c3.selectbox(
            f"Tipe {k}",
            ["benefit", "cost"],
            index=1 if tipe_awal == "cost" else 0,
            key=f"tipe_{k}",
        )

    total_persen = sum(bobot.values())
    st.caption(
        f"Total bobot slider: {total_persen:.2f}% "
        "(otomatis dinormalisasi menjadi 100% saat perhitungan TOPSIS)."
    )

    if st.button("Hitung", type="primary"):
        if data.isna().any().any():
            st.error("Terdapat sel kosong pada tabel matriks keputusan. Lengkapi semua nilai terlebih dahulu.")
        elif (data == 0).all(axis=0).any():
            st.error("Ada kolom kriteria yang seluruh nilainya 0 sehingga normalisasi tidak dapat dihitung.")
        else:
            hasil, langkah = topsis(data, bobot, tipe, detail=True)
            st.subheader("Hasil perankingan")
            st.dataframe(hasil)
            st.bar_chart(hasil["V"])
            st.success(f"Rekomendasi terbaik: {hasil.index[0]} (V = {hasil.iloc[0]['V']:.4f})")

            with st.expander("Lihat tahapan perhitungan"):
                st.write("Matriks ternormalisasi (R)")
                st.dataframe(langkah["R"])
                st.write("Matriks terbobot (Y)")
                st.dataframe(langkah["Y"])
                st.write("Solusi ideal")
                st.dataframe(pd.DataFrame({"A+": langkah["A+"], "A-": langkah["A-"]}).T)
