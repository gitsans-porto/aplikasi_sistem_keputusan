import sqlite3
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "spk_laptop.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_connection() as conn:
        conn.executescript(schema_sql)
        cek = conn.execute("SELECT COUNT(*) AS jml FROM kriteria").fetchone()["jml"]
        if cek == 0:
            _isi_data_awal(conn)


def _isi_data_awal(conn: sqlite3.Connection) -> None:
    # 6 kriteria default sesuai Tabel 4.2 dan Tabel 4.6 laporan
    kriteria_awal = [
        ("C1", "Prosesor", "benefit", 18.06, "Skor Geekbench"),
        ("C2", "RAM", "benefit", 18.45, "GB"),
        ("C3", "Harga", "cost", 14.66, "Rupiah"),
        ("C4", "Penyimpanan", "benefit", 17.48, "GB"),
        ("C5", "Baterai", "benefit", 15.36, "Wh"),
        ("C6", "Kartu Grafis (GPU)", "benefit", 15.98, "Skor Geekbench"),
    ]
    id_kriteria = {}
    for kode, nama, tipe, bobot, satuan in kriteria_awal:
        cur = conn.execute(
            "INSERT INTO kriteria (kode, nama, tipe, bobot, satuan) VALUES (?, ?, ?, ?, ?)",
            (kode, nama, tipe, bobot, satuan),
        )
        id_kriteria[nama] = cur.lastrowid

    # 4 alternatif laptop beserta nilai pada Tabel 4.3 dan Tabel 5.1 laporan
    alternatif_awal = [
        ("Lenovo LOQ", "LOQ 15IRX9 (83DV01ASID)"),
        ("Apple MacBook", "MacBook Air 13 inci M4 (CPU 10-core, GPU 8-core)"),
        ("HP Victus", "Victus 15-fa2666TX (B6NR1PA)"),
        ("ASUS TUF Gaming", "TUF Gaming A15 FA506NCQ (R735B6T-HM)"),
    ]
    id_alternatif = {}
    for nama, model in alternatif_awal:
        cur = conn.execute(
            "INSERT INTO alternatif (nama, model) VALUES (?, ?)",
            (nama, model),
        )
        id_alternatif[nama] = cur.lastrowid

    matriks_awal = {
        "Lenovo LOQ": {
            "Prosesor": 12701,
            "RAM": 16,
            "Harga": 20738000,
            "Penyimpanan": 512,
            "Baterai": 60.0,
            "Kartu Grafis (GPU)": 53532,
        },
        "Apple MacBook": {
            "Prosesor": 14978,
            "RAM": 16,
            "Harga": 21556000,
            "Penyimpanan": 256,
            "Baterai": 53.8,
            "Kartu Grafis (GPU)": 30872,
        },
        "HP Victus": {
            "Prosesor": 8158,
            "RAM": 16,
            "Harga": 16782999,
            "Penyimpanan": 512,
            "Baterai": 52.5,
            "Kartu Grafis (GPU)": 53532,
        },
        "ASUS TUF Gaming": {
            "Prosesor": 9426,
            "RAM": 16,
            "Harga": 15563000,
            "Penyimpanan": 512,
            "Baterai": 48.0,
            "Kartu Grafis (GPU)": 48398,
        },
    }

    for nama_alt, nilai_dict in matriks_awal.items():
        a_id = id_alternatif[nama_alt]
        for nama_krit, nilai in nilai_dict.items():
            conn.execute(
                "INSERT INTO nilai_alternatif (alternatif_id, kriteria_id, nilai) VALUES (?, ?, ?)",
                (a_id, id_kriteria[nama_krit], float(nilai)),
            )
    conn.commit()


def ambil_kriteria() -> pd.DataFrame:
    with get_connection() as conn:
        return pd.read_sql_query(
            "SELECT id, kode, nama, tipe, bobot, satuan FROM kriteria ORDER BY id ASC",
            conn,
        )


def ambil_alternatif() -> pd.DataFrame:
    with get_connection() as conn:
        df = pd.read_sql_query(
            "SELECT id, nama, model FROM alternatif ORDER BY id ASC",
            conn,
        )
    if not df.empty:
        df["label"] = df.apply(
            lambda r: f"{r['nama']} - {r['model']}" if str(r["model"]).strip() else str(r["nama"]),
            axis=1,
        )
    else:
        df["label"] = pd.Series(dtype=str)
    return df


def ambil_matriks_terpilih(daftar_label_laptop: list[str]) -> pd.DataFrame:
    df_krit = ambil_kriteria()
    df_alt = ambil_alternatif()
    if not daftar_label_laptop or df_krit.empty or df_alt.empty:
        return pd.DataFrame()

    peta_nama_ke_label = dict(zip(df_alt["nama"], df_alt["label"]))
    daftar_nama_db = [
        nama for nama, lbl in peta_nama_ke_label.items() if lbl in set(daftar_label_laptop)
    ]
    if not daftar_nama_db:
        return pd.DataFrame()

    kolom_kriteria = df_krit["nama"].tolist()
    matriks = pd.DataFrame(index=daftar_label_laptop, columns=kolom_kriteria, dtype=float)
    matriks.index.name = "Laptop"

    placeholders = ",".join("?" for _ in daftar_nama_db)
    query = f"""
        SELECT a.nama AS laptop, k.nama AS kriteria, n.nilai
        FROM nilai_alternatif n
        JOIN alternatif a ON a.id = n.alternatif_id
        JOIN kriteria k ON k.id = n.kriteria_id
        WHERE a.nama IN ({placeholders})
    """
    with get_connection() as conn:
        rows = conn.execute(query, daftar_nama_db).fetchall()

    for r in rows:
        label_laptop = peta_nama_ke_label.get(r["laptop"], r["laptop"])
        matriks.loc[label_laptop, r["kriteria"]] = float(r["nilai"])

    return matriks


def tambah_kriteria(nama: str, tipe: str, bobot: float, satuan: str, nilai_default: float) -> None:
    nama_bersih = nama.strip()
    if not nama_bersih:
        raise ValueError("Nama kriteria tidak boleh kosong.")
    with get_connection() as conn:
        jml = conn.execute("SELECT COUNT(*) AS jml FROM kriteria").fetchone()["jml"]
        kode = f"C{jml + 1}"
        cur = conn.execute(
            "INSERT INTO kriteria (kode, nama, tipe, bobot, satuan) VALUES (?, ?, ?, ?, ?)",
            (kode, nama_bersih, tipe, float(bobot), satuan.strip()),
        )
        k_id = cur.lastrowid
        for alt in conn.execute("SELECT id FROM alternatif").fetchall():
            conn.execute(
                "INSERT INTO nilai_alternatif (alternatif_id, kriteria_id, nilai) VALUES (?, ?, ?)",
                (alt["id"], k_id, float(nilai_default)),
            )
        conn.commit()


def tambah_alternatif(nama: str, model: str, nilai_per_kriteria: dict[str, float]) -> None:
    nama_bersih = nama.strip()
    if not nama_bersih:
        raise ValueError("Nama laptop tidak boleh kosong.")
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO alternatif (nama, model) VALUES (?, ?)",
            (nama_bersih, model.strip()),
        )
        a_id = cur.lastrowid
        krit_rows = conn.execute("SELECT id, nama FROM kriteria").fetchall()
        for kr in krit_rows:
            nilai = float(nilai_per_kriteria.get(kr["nama"], 0.0))
            conn.execute(
                "INSERT INTO nilai_alternatif (alternatif_id, kriteria_id, nilai) VALUES (?, ?, ?)",
                (a_id, kr["id"], nilai),
            )
        conn.commit()


def ambil_detail_alternatif(alternatif_id: int) -> tuple[str, str, dict[str, float]]:
    with get_connection() as conn:
        alt = conn.execute(
            "SELECT nama, model FROM alternatif WHERE id = ?",
            (int(alternatif_id),),
        ).fetchone()
        if alt is None:
            raise ValueError("Alternatif laptop tidak ditemukan.")
        rows = conn.execute(
            """
            SELECT k.nama AS kriteria, n.nilai
            FROM nilai_alternatif n
            JOIN kriteria k ON k.id = n.kriteria_id
            WHERE n.alternatif_id = ?
            """,
            (int(alternatif_id),),
        ).fetchall()
    nilai_map = {r["kriteria"]: float(r["nilai"]) for r in rows}
    return str(alt["nama"]), str(alt["model"]), nilai_map


def perbarui_alternatif(
    alternatif_id: int,
    nama: str,
    model: str,
    nilai_per_kriteria: dict[str, float],
) -> None:
    nama_bersih = nama.strip()
    if not nama_bersih:
        raise ValueError("Nama laptop tidak boleh kosong.")
    with get_connection() as conn:
        conn.execute(
            "UPDATE alternatif SET nama = ?, model = ? WHERE id = ?",
            (nama_bersih, model.strip(), int(alternatif_id)),
        )
        krit_rows = conn.execute("SELECT id, nama FROM kriteria").fetchall()
        for kr in krit_rows:
            nilai = float(nilai_per_kriteria.get(kr["nama"], 0.0))
            conn.execute(
                """
                INSERT INTO nilai_alternatif (alternatif_id, kriteria_id, nilai)
                VALUES (?, ?, ?)
                ON CONFLICT(alternatif_id, kriteria_id) DO UPDATE SET nilai = excluded.nilai
                """,
                (int(alternatif_id), kr["id"], nilai),
            )
        conn.commit()


def hapus_alternatif(alternatif_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM alternatif WHERE id = ?", (int(alternatif_id),))
        conn.commit()


def hapus_kriteria(kriteria_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM kriteria WHERE id = ?", (int(kriteria_id),))
        conn.commit()
