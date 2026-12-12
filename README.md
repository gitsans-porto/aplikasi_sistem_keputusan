# SPK Pemilihan Laptop Mahasiswa (Metode TOPSIS)

Aplikasi Sistem Pendukung Keputusan (SPK) berbasis web menggunakan Python, Streamlit, dan SQLite untuk membantu mahasiswa memilih laptop berdasarkan metode **TOPSIS** (*Technique for Order of Preference by Similarity to Ideal Solution*).

## Struktur Berkas

- `app.py`: Halaman utama pengguna untuk memilih minimal 4 alternatif laptop, menyesuaikan bobot kriteria (%) serta tipe atribut (`benefit`/`cost`), dan menjalankan perhitungan TOPSIS.
- `pages/admin.py`: Halaman admin (akses melalui `/admin`) untuk menambah, mengedit, dan menghapus data laptop maupun kriteria di SQLite.
- `topsis.py`: Modul perhitungan metode TOPSIS berbasis vektorisasi NumPy dan Pandas.
- `database.py` & `schema.sql`: Pengelola basis data SQLite (`spk_laptop.db`) yang menyimpan tabel `kriteria`, `alternatif`, dan `nilai_alternatif`.
- `.streamlit/config.toml`: Konfigurasi Streamlit (`showSidebarNavigation = false`) agar halaman utama tetap bersih dari menu admin.

## Cara Menjalankan Aplikasi

1. Masuk ke folder proyek dan jalankan Streamlit:
   ```powershell
   streamlit run app.py
   ```
   Jika perintah `streamlit` tidak dikenali langsung, gunakan:
   ```powershell
   python -m streamlit run app.py
   ```
2. Akses halaman pengguna di `http://localhost:8501/`.
3. Akses halaman admin untuk pengelolaan data di `http://localhost:8501/admin`.

---

## Alur Kerja Sistem

1. **Pemilihan Alternatif oleh Pengguna (`app.py`):**
   - Saat halaman pertama kali dibuka, daftar pilihan laptop dalam keadaan kosong.
   - Pengguna memilih minimal **4 alternatif laptop** (ditampilkan lengkap dengan merek/seri dan model spesifiknya).
   - Begitu minimal 4 laptop dipilih, tabel **Matriks Keputusan** otomatis terisi dari basis data SQLite (`spk_laptop.db`), termasuk skor benchmark Geekbench 6 untuk `Prosesor` dan `Kartu Grafis (GPU)`.
2. **Pengaturan Bobot dan Atribut:**
   - Pengguna dapat menggeser slider bobot setiap kriteria secara fleksibel dari `1.00%` hingga `100.00%` tanpa harus menjumlahkannya secara manual menjadi tepat `100%`.
   - Pengguna juga dapat memastikan tipe tiap kriteria (`benefit` untuk kriteria yang semakin besar semakin baik, atau `cost` untuk kriteria seperti `Harga` yang semakin kecil semakin baik).
3. **Perhitungan dan Hasil:**
   - Saat tombol **Hitung** ditekan, sistem memanggil fungsi `topsis(data, bobot, tipe, detail=True)` di `topsis.py`, lalu menampilkan tabel peringkat (`D+`, `D-`, `V`, `Ranking`), grafik batang nilai `V`, rekomendasi terbaik, serta rincian matriks `R`, `Y`, `A+`, dan `A-`.

---

## Langkah Perhitungan TOPSIS pada Sistem Ini

Seluruh perhitungan berada pada fungsi `topsis()` di `topsis.py`:

### 1. Menyusun Matriks Keputusan ($X$)
Data alternatif terpilih ($m$ baris laptop) dan kriteria ($n$ kolom kriteria) diubah menjadi matriks numerik:

```python
X = df.to_numpy(dtype=float)
```

### 2. Normalisasi Matriks Keputusan ($R$)
Setiap nilai $x_{ij}$ dibagi dengan akar dari jumlah kuadrat seluruh nilai pada kolom kriteria yang sama agar satuan yang berbeda (skor Geekbench, GB, Rupiah, Wh) dapat dibandingkan:

$$r_{ij} = \frac{x_{ij}}{\sqrt{\sum_{i=1}^{m} x_{ij}^2}}$$

Pada `topsis.py`:
```python
R = X / np.sqrt((X ** 2).sum(axis=0))
```

### 3. Normalisasi Bobot Slider Menjadi 100% dan Matriks Terbobot ($Y$)

Pada antarmuka, setiap kriteria memiliki slider `1.00%` sampai `100.00%` yang dapat digeser bebas. Karena pengguna bebas menggeser tiap slider, jumlah seluruh bobot slider bisa kurang dari `100%` atau lebih dari `100%` (misalnya **`242.60%`**).

Agar tetap memenuhi syarat matematis TOPSIS ($\sum_{j=1}^{n} w_j = 1$ atau total `100%`), sistem membagi nilai masing-masing slider ($b_j$) dengan jumlah total seluruh slider ($\sum_{k=1}^{n} b_k$):

$$w_j = \frac{b_j}{\sum_{k=1}^{n} b_k}$$

Pada `topsis.py`, proses ini dilakukan dalam satu baris:
```python
w = np.array([bobot[k] for k in kolom], dtype=float)
w = w / w.sum()  # Memastikan sum(w) = 1 (setara 100%)
```

#### Contoh Kasus Nyata: Total Bobot Slider 242.60% Dinormalisasi ke 100%

Misalkan pengguna menggeser keenam slider hingga totalnya **`242.60%`**:

| Kriteria | Nilai Slider ($b_j$) | Perhitungan Normalisasi ($b_j / 242.60$) | Bobot Desimal ($w_j$) | Bobot Efektif (%) |
| :--- | :---: | :---: | :---: | :---: |
| Prosesor | `38.35%` | `38.35 / 242.60` | `0.1581` | `15.81%` |
| RAM | `73.97%` | `73.97 / 242.60` | `0.3049` | `30.49%` |
| Harga | `25.60%` | `25.60 / 242.60` | `0.1055` | `10.55%` |
| Penyimpanan | `54.61%` | `54.61 / 242.60` | `0.2251` | `22.51%` |
| Baterai | `14.58%` | `14.58 / 242.60` | `0.0601` | `6.01%` |
| Kartu Grafis (GPU) | `35.49%` | `35.49 / 242.60` | `0.1463` | `14.63%` |
| **Total** | **`242.60%`** | | **`1.0000`** | **`100.00%`** |

Proporsi kepentingan antarkriteria tetap sama persis (misalnya `RAM` tetap sekitar dua kali lebih penting dibanding `Kartu Grafis (GPU)`), sementara total bobotnya dijamin tepat `1.0000` (`100%`).

Setelah bobot ternormalisasi, matriks terbobot dihitung dengan:

$$y_{ij} = w_j \times r_{ij}$$

```python
Y = R * w
```

### 4. Menentukan Solusi Ideal Positif ($A^+$) dan Solusi Ideal Negatif ($A^-$)
- Jika kriteria bertipe **benefit**: $y_j^+ = \max(y_{ij})$ dan $y_j^- = \min(y_{ij})$.
- Jika kriteria bertipe **cost** (seperti `Harga`): $y_j^+ = \min(y_{ij})$ dan $y_j^- = \max(y_{ij})$.

```python
a_pos = np.where(is_cost, Y.min(axis=0), Y.max(axis=0))
a_neg = np.where(is_cost, Y.max(axis=0), Y.min(axis=0))
```

### 5. Menghitung Jarak Euclidean ($D_i^+$ dan $D_i^-$)
Jarak setiap alternatif ke solusi ideal positif dan negatif dihitung per baris (`axis=1`):

$$D_i^+ = \sqrt{\sum_{j=1}^{n} (y_{ij} - y_j^+)^2}, \qquad D_i^- = \sqrt{\sum_{j=1}^{n} (y_{ij} - y_j^-)^2}$$

```python
d_pos = np.sqrt(((Y - a_pos) ** 2).sum(axis=1))
d_neg = np.sqrt(((Y - a_neg) ** 2).sum(axis=1))
```

### 6. Menghitung Nilai Preferensi ($V_i$) dan Perankingan
Nilai kedekatan relatif terhadap solusi ideal berada pada rentang `0` sampai `1`:

$$V_i = \frac{D_i^-}{D_i^- + D_i^+}$$

```python
v = d_neg / (d_pos + d_neg)
hasil["Ranking"] = hasil["V"].rank(ascending=False, method="min").astype(int)
```

Alternatif dengan nilai $V_i$ terbesar menempati **Peringkat 1**. Jika ada alternatif dengan nilai $V_i$ yang sama persis, `method="min"` memberikan peringkat setara kepada keduanya.
