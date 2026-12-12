import streamlit as st
import pandas as pd
from topsis import topsis
from database import (
    init_db,
    ambil_kriteria,
    ambil_alternatif,
    ambil_matriks_terpilih,
    tambah_kriteria,
    tambah_alternatif,
)

st.set_page_config(page_title="SPK Pemilihan Laptop (TOPSIS)", layout="wide")
init_db()

st.title("SPK Pemilihan Laptop (TOPSIS)")

df_kriteria = ambil_kriteria()
df_alternatif = ambil_alternatif()
semua_laptop = df_alternatif["nama"].tolist()

# 1. User memilih minimal 4 alternatif laptop dari database
pilihan_laptop = st.multiselect(
    "Pilih Alternatif Laptop (minimal 4 laptop):",
    options=semua_laptop,
    default=semua_laptop,
)

# Tambah alternatif laptop baru ke SQLite (opsional)
with st.expander("Tambah Alternatif Laptop ke Database"):
    with st.form("form_tambah_laptop", clear_on_submit=True):
        c_nama, c_model = st.columns(2)
        nama_baru = c_nama.text_input("Nama Seri Laptop", placeholder="Contoh: ASUS Vivobook")
        model_baru = c_model.text_input("Model Spesifik", placeholder="Contoh: Vivobook 14 A1404ZA")

        nilai_input = {}
        kol_nilai = st.columns(3)
        for idx, (_, row_k) in enumerate(df_kriteria.iterrows()):
            satuan = f" ({row_k['satuan']})" if row_k["satuan"] else ""
            nilai_input[row_k["nama"]] = kol_nilai[idx % 3].number_input(
                f"{row_k['kode']} - {row_k['nama']}{satuan}",
                min_value=0.0,
                value=0.0,
                step=1.0,
                key=f"alt_baru_{row_k['id']}",
            )

        if st.form_submit_button("Simpan Laptop ke Database"):
            try:
                tambah_alternatif(nama_baru, model_baru, nilai_input)
                st.success(f"Laptop '{nama_baru}' berhasil disimpan ke database.")
                st.rerun()
            except Exception as exc:
                st.error(f"Gagal menyimpan laptop: {exc}")

# Tambah kriteria baru ke SQLite (opsional, default 6 kriteria dari laporan)
with st.expander("Tambah Kriteria Baru ke Database (Default 6 Kriteria)"):
    with st.form("form_tambah_kriteria", clear_on_submit=True):
        k1, k2, k3, k4 = st.columns([2, 1, 1, 1])
        krit_nama = k1.text_input("Nama Kriteria", placeholder="Contoh: Berat")
        krit_tipe = k2.selectbox("Tipe", ["benefit", "cost"])
        krit_bobot = k3.slider("Bobot (%)", 1.0, 100.0, 10.0, step=0.5)
        krit_satuan = k4.text_input("Satuan", placeholder="Contoh: Kg")
        krit_default = st.number_input(
            "Nilai default untuk laptop yang sudah ada di database",
            min_value=0.0,
            value=1.0,
            step=0.5,
        )
        if st.form_submit_button("Tambah Kriteria"):
            try:
                tambah_kriteria(krit_nama, krit_tipe, krit_bobot, krit_satuan, krit_default)
                st.success(f"Kriteria '{krit_nama}' berhasil ditambahkan.")
                st.rerun()
            except Exception as exc:
                st.error(f"Gagal menambah kriteria: {exc}")

if len(pilihan_laptop) < 4:
    st.warning(f"Saat ini baru {len(pilihan_laptop)} laptop dipilih. Pilih minimal 4 alternatif laptop untuk melanjutkan perhitungan TOPSIS.")
else:
    # Kolom-kolom kriteria otomatis terisi dari database sesuai laptop yang dipilih
    data = ambil_matriks_terpilih(pilihan_laptop)
    st.subheader("Matriks Keputusan (Otomatis Terisi dari Database)")
    data = st.data_editor(data, num_rows="dynamic")

    st.subheader("Pengaturan Bobot Kriteria (%) & Tipe Atribut")
    peta_bobot_db = dict(zip(df_kriteria["nama"], df_kriteria["bobot"]))
    peta_tipe_db = dict(zip(df_kriteria["nama"], df_kriteria["tipe"]))

    bobot, tipe = {}, {}
    for k in data.columns:
        c1, c2 = st.columns([2, 1])
        bobot_awal = float(peta_bobot_db.get(k, 15.0))
        tipe_awal = peta_tipe_db.get(k, "benefit")
        bobot[k] = c1.slider(
            f"Bobot {k} (%)",
            min_value=1.0,
            max_value=100.0,
            value=bobot_awal,
            step=0.01,
            format="%.2f%%",
            key=f"bobot_{k}",
        )
        tipe[k] = c2.selectbox(
            f"Tipe {k}",
            ["benefit", "cost"],
            index=1 if tipe_awal == "cost" else 0,
            key=f"tipe_{k}",
        )

    total_persen = sum(bobot.values())
    st.caption(f"Total bobot slider: {total_persen:.2f}% (otomatis dinormalisasi menjadi 100% saat perhitungan TOPSIS).")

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
