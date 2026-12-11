import streamlit as st
import pandas as pd
from topsis import topsis

st.title("SPK Pemilihan Laptop (TOPSIS)")

data = pd.DataFrame({
    "Laptop":  ["Asus Vivobook", "Lenovo IdeaPad", "Acer Aspire"],
    "Harga":   [9_000_000, 12_000_000, 15_000_000],
    "RAM":     [8, 16, 16],
    "Storage": [512, 512, 1024],
    "Baterai": [6, 8, 10],
}).set_index("Laptop")

data = st.data_editor(data, num_rows="dynamic")

bobot, tipe = {}, {}
for k in data.columns:
    c1, c2 = st.columns(2)
    bobot[k] = c1.slider(f"Bobot {k}", 1, 5, 3)
    tipe[k] = c2.selectbox(f"Tipe {k}", ["benefit", "cost"],
                           index=1 if k == "Harga" else 0, key=k)

if st.button("Hitung"):
    hasil, langkah = topsis(data, bobot, tipe, detail=True)
    st.subheader("Hasil perankingan")
    st.dataframe(hasil)
    st.bar_chart(hasil["V"])
    st.success(f"Rekomendasi terbaik: {hasil.index[0]}")

    with st.expander("Lihat tahapan perhitungan"):
        st.write("Matriks ternormalisasi (R)");  st.dataframe(langkah["R"])
        st.write("Matriks terbobot (Y)");        st.dataframe(langkah["Y"])
        st.write("Solusi ideal");
        st.dataframe(pd.DataFrame({"A+": langkah["A+"], "A-": langkah["A-"]}).T)
