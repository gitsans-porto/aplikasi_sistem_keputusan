import io
import streamlit as st
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from topsis import topsis
from database import (
    init_db,
    ambil_kriteria,
    ambil_alternatif,
    ambil_matriks_terpilih,
)


def buat_excel_hasil(
    data: pd.DataFrame,
    bobot: dict,
    tipe: dict,
    hasil: pd.DataFrame,
    langkah: dict,
) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Hasil TOPSIS"

    kolom = list(data.columns)
    n_krit = len(kolom)
    kode_krit = [f"C{j + 1}" for j in range(n_krit)]
    kode_alt = [f"A{i + 1}" for i in range(len(data.index))]
    total_bobot = sum(bobot.values())
    bobot_normal = [
        round(bobot[k] / total_bobot, 4) if total_bobot > 0 else 0.0
        for k in kolom
    ]

    garis_tipis = Side(style="thin", color="000000")
    border_sel = Border(left=garis_tipis, right=garis_tipis, top=garis_tipis, bottom=garis_tipis)
    font_judul = Font(bold=True, size=11)
    font_header = Font(bold=True, size=10)
    font_tebal = Font(bold=True, size=10)
    font_normal = Font(size=10)
    fill_header = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")
    fill_juara = PatternFill(start_color="A9D08E", end_color="A9D08E", fill_type="solid")
    align_tengah = Alignment(horizontal="center", vertical="center")
    align_kiri = Alignment(horizontal="left", vertical="center")

    kol_mulai = 2
    baris = 2

    def tulis_judul_blok(teks: str, jml_kol: int) -> None:
        nonlocal baris
        ws.merge_cells(
            start_row=baris,
            start_column=kol_mulai,
            end_row=baris,
            end_column=kol_mulai + jml_kol - 1,
        )
        sel = ws.cell(row=baris, column=kol_mulai, value=teks)
        sel.font = font_judul
        sel.alignment = align_tengah
        baris += 1

    def tulis_header_matriks(label_kiri: str, daftar_kol_kanan: list[str]) -> None:
        nonlocal baris
        r1, r2 = baris, baris + 1
        ws.merge_cells(start_row=r1, start_column=kol_mulai, end_row=r2, end_column=kol_mulai)
        ws.merge_cells(
            start_row=r1,
            start_column=kol_mulai + 1,
            end_row=r1,
            end_column=kol_mulai + len(daftar_kol_kanan),
        )
        ws.cell(row=r1, column=kol_mulai, value=label_kiri)
        ws.cell(row=r1, column=kol_mulai + 1, value="Kriteria")
        for idx_k, nama_k in enumerate(daftar_kol_kanan):
            ws.cell(row=r2, column=kol_mulai + 1 + idx_k, value=nama_k)

        for r in (r1, r2):
            for c in range(kol_mulai, kol_mulai + 1 + len(daftar_kol_kanan)):
                sel = ws.cell(row=r, column=c)
                sel.font = font_header
                sel.fill = fill_header
                sel.alignment = align_tengah
                sel.border = border_sel
        baris += 2

    # 1). Matriks Keputusan (X)
    tulis_judul_blok("1). Matriks Keputusan (X)", n_krit + 1)
    tulis_header_matriks("Alternatif", kolom)

    for nama_alt, row_data in data.iterrows():
        sel_nama = ws.cell(row=baris, column=kol_mulai, value=str(nama_alt))
        sel_nama.font = font_normal
        sel_nama.alignment = align_kiri
        sel_nama.border = border_sel
        for j, val in enumerate(row_data.values):
            angka = float(val)
            sel = ws.cell(
                row=baris,
                column=kol_mulai + 1 + j,
                value=int(angka) if angka.is_integer() else angka,
            )
            sel.font = font_normal
            sel.alignment = align_tengah
            sel.border = border_sel
            sel.number_format = "#,##0" if angka.is_integer() else "#,##0.0"
        baris += 1

    sel_jk = ws.cell(row=baris, column=kol_mulai, value="Jenis Kriteria")
    sel_jk.font = font_tebal
    sel_jk.alignment = align_tengah
    sel_jk.border = border_sel
    for j, k in enumerate(kolom):
        sel = ws.cell(row=baris, column=kol_mulai + 1 + j, value=str(tipe[k]).capitalize())
        sel.font = font_normal
        sel.alignment = align_tengah
        sel.border = border_sel
    baris += 1

    sel_bw = ws.cell(row=baris, column=kol_mulai, value="Bobot (W)")
    sel_bw.font = font_tebal
    sel_bw.alignment = align_tengah
    sel_bw.border = border_sel
    for j, w_val in enumerate(bobot_normal):
        sel = ws.cell(row=baris, column=kol_mulai + 1 + j, value=w_val)
        sel.font = font_normal
        sel.alignment = align_tengah
        sel.border = border_sel
        sel.number_format = "0.0000"
    baris += 2

    # 2). Matriks Ternormalisasi (R)
    tulis_judul_blok("2). Matriks Ternormalisasi (R)", n_krit + 1)
    tulis_header_matriks("Alternatif", kode_krit)
    for kode_a, (_, row_r) in zip(kode_alt, langkah["R"].iterrows()):
        sel_k = ws.cell(row=baris, column=kol_mulai, value=kode_a)
        sel_k.font = font_tebal
        sel_k.alignment = align_tengah
        sel_k.border = border_sel
        for j, val in enumerate(row_r.values):
            sel = ws.cell(row=baris, column=kol_mulai + 1 + j, value=float(val))
            sel.font = font_normal
            sel.alignment = align_tengah
            sel.border = border_sel
            sel.number_format = "0.0000"
        baris += 1
    baris += 1

    # 3). Matriks Normalisasi Terbobot (Y)
    tulis_judul_blok("3). Matriks Normalisasi Terbobot (Y)", n_krit + 1)
    tulis_header_matriks("Alternatif", kode_krit)
    for kode_a, (_, row_y) in zip(kode_alt, langkah["Y"].iterrows()):
        sel_k = ws.cell(row=baris, column=kol_mulai, value=kode_a)
        sel_k.font = font_tebal
        sel_k.alignment = align_tengah
        sel_k.border = border_sel
        for j, val in enumerate(row_y.values):
            sel = ws.cell(row=baris, column=kol_mulai + 1 + j, value=float(val))
            sel.font = font_normal
            sel.alignment = align_tengah
            sel.border = border_sel
            sel.number_format = "0.0000"
        baris += 1
    baris += 1

    # 4). Solusi Ideal Positif dan Negatif
    tulis_judul_blok("4). Solusi Ideal Positif dan Negatif", n_krit + 1)
    tulis_header_matriks("Solusi", kode_krit)
    for label_s, seri_s in [("A+", langkah["A+"]), ("A-", langkah["A-"])]:
        sel_s = ws.cell(row=baris, column=kol_mulai, value=label_s)
        sel_s.font = font_tebal
        sel_s.alignment = align_tengah
        sel_s.border = border_sel
        for j, k in enumerate(kolom):
            sel = ws.cell(row=baris, column=kol_mulai + 1 + j, value=float(seri_s[k]))
            sel.font = font_normal
            sel.alignment = align_tengah
            sel.border = border_sel
            sel.number_format = "0.0000"
        baris += 1
    baris += 1

    # 5). Jarak Solusi Ideal (D), Nilai Preferensi (V), dan Peringkat
    tulis_judul_blok("5). Jarak Solusi Ideal (D), Nilai Preferensi (V), dan Peringkat", 5)
    header_akhir = ["Alternatif", "D+", "D-", "Nilai V", "Peringkat"]
    for j, h_teks in enumerate(header_akhir):
        sel = ws.cell(row=baris, column=kol_mulai + j, value=h_teks)
        sel.font = font_header
        sel.fill = fill_header
        sel.alignment = align_tengah
        sel.border = border_sel
    baris += 1

    for nama_alt, row_h in hasil.iterrows():
        peringkat = int(row_h["Ranking"])
        baris_vals = [
            str(nama_alt),
            float(row_h["D+"]),
            float(row_h["D-"]),
            float(row_h["V"]),
            peringkat,
        ]
        for j, val in enumerate(baris_vals):
            sel = ws.cell(row=baris, column=kol_mulai + j, value=val)
            sel.font = font_tebal if peringkat == 1 else font_normal
            sel.alignment = align_kiri if j == 0 else align_tengah
            sel.border = border_sel
            if peringkat == 1:
                sel.fill = fill_juara
            if j in (1, 2, 3):
                sel.number_format = "0.0000"
            elif j == 4:
                sel.number_format = "0"
        baris += 1

    ws.column_dimensions["A"].width = 4
    lebar_kol_b = max(
        [len("Jenis Kriteria")] + [len(str(a)) for a in data.index]
    ) + 4
    ws.column_dimensions[get_column_letter(kol_mulai)].width = min(lebar_kol_b, 48)
    for j in range(1, max(n_krit + 1, 5)):
        nama_col = kolom[j - 1] if j - 1 < len(kolom) else ""
        ws.column_dimensions[get_column_letter(kol_mulai + j)].width = max(len(nama_col) + 4, 14)

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()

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
            st.session_state["hasil_topsis"] = {
                "data": data.copy(),
                "bobot": dict(bobot),
                "tipe": dict(tipe),
                "hasil": hasil,
                "langkah": langkah,
            }

    if "hasil_topsis" in st.session_state:
        simpan = st.session_state["hasil_topsis"]
        hasil = simpan["hasil"]
        langkah = simpan["langkah"]

        st.subheader("Hasil perankingan")
        st.dataframe(hasil)
        st.bar_chart(hasil["V"])
        st.success(f"Rekomendasi terbaik: {hasil.index[0]} (V = {hasil.iloc[0]['V']:.4f})")

        excel_hasil = buat_excel_hasil(
            simpan["data"],
            simpan["bobot"],
            simpan["tipe"],
            hasil,
            langkah,
        )
        st.download_button(
            "Ekspor File Excel (.xlsx)",
            data=excel_hasil,
            file_name="hasil_topsis_laptop.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

        with st.expander("Lihat tahapan perhitungan"):
            st.write("Matriks ternormalisasi (R)")
            st.dataframe(langkah["R"])
            st.write("Matriks terbobot (Y)")
            st.dataframe(langkah["Y"])
            st.write("Solusi ideal")
            st.dataframe(pd.DataFrame({"A+": langkah["A+"], "A-": langkah["A-"]}).T)
