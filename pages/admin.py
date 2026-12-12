import streamlit as st
from database import (
    init_db,
    ambil_kriteria,
    ambil_alternatif,
    tambah_kriteria,
    tambah_alternatif,
    hapus_alternatif,
    hapus_kriteria,
)

st.set_page_config(page_title="Admin - SPK Pemilihan Laptop", layout="wide")
init_db()

st.title("Halaman Admin - Pengelolaan Database SPK Laptop")
st.caption("Halaman khusus pengembangan untuk mengelola alternatif laptop dan kriteria di SQLite.")

df_kriteria = ambil_kriteria()
df_alternatif = ambil_alternatif()

# 1. Tambah Alternatif Laptop ke Database
st.subheader("Tambah Alternatif Laptop ke Database")
with st.form("form_tambah_laptop", clear_on_submit=True):
    c_nama, c_model = st.columns(2)
    nama_baru = c_nama.text_input("Nama Seri / Brand Laptop", placeholder="Contoh: ASUS Vivobook")
    model_baru = c_model.text_input("Model Spesifik", placeholder="Contoh: Vivobook 14 A1404ZA")

    nilai_input = {}
    if not df_kriteria.empty:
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

    if st.form_submit_button("Simpan Laptop ke Database", type="primary"):
        try:
            tambah_alternatif(nama_baru, model_baru, nilai_input)
            st.success(f"Laptop '{nama_baru} - {model_baru}' berhasil disimpan ke database.")
            st.rerun()
        except Exception as exc:
            st.error(f"Gagal menyimpan laptop: {exc}")

st.divider()

# 2. Tambah Kriteria Baru ke Database
st.subheader("Tambah Kriteria Baru ke Database (Default 6 Kriteria)")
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

st.divider()

# 3. Daftar & Hapus Data di Database
kol_a, kol_k = st.columns(2)

with kol_a:
    st.subheader("Daftar Laptop di Database")
    st.dataframe(df_alternatif[["id", "nama", "model", "label"]], hide_index=True, use_container_width=True)
    if not df_alternatif.empty:
        opsi_hapus_a = {r["label"]: int(r["id"]) for _, r in df_alternatif.iterrows()}
        pilih_hapus_a = st.selectbox("Pilih Laptop untuk Dihapus", options=list(opsi_hapus_a.keys()))
        if st.button("Hapus Laptop Terpilih"):
            hapus_alternatif(opsi_hapus_a[pilih_hapus_a])
            st.success(f"Laptop '{pilih_hapus_a}' berhasil dihapus.")
            st.rerun()

with kol_k:
    st.subheader("Daftar Kriteria di Database")
    st.dataframe(df_kriteria[["kode", "nama", "tipe", "bobot", "satuan"]], hide_index=True, use_container_width=True)
    if not df_kriteria.empty:
        opsi_hapus_k = {f"{r['kode']} - {r['nama']}": int(r["id"]) for _, r in df_kriteria.iterrows()}
        pilih_hapus_k = st.selectbox("Pilih Kriteria untuk Dihapus", options=list(opsi_hapus_k.keys()))
        if st.button("Hapus Kriteria Terpilih"):
            hapus_kriteria(opsi_hapus_k[pilih_hapus_k])
            st.success(f"Kriteria '{pilih_hapus_k}' berhasil dihapus.")
            st.rerun()
