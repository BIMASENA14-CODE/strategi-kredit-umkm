"""Langkah 3: adakah kolom yang membocorkan jawaban?

Kolom yang baru diketahui SETELAH pinjaman berjalan tidak boleh dipakai untuk
memutuskan persetujuan. Modelnya akan terlihat hebat di laporan, tetapi gagal
saat dipakai, karena informasi itu belum ada ketika orang mengajukan pinjaman.
"""
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, roc_auc_score

from alat import ABU, BIRU, ORANYE, ambil, plt, simpan_csv, simpan_gambar

# 1. tenor bulat (12, 24, 36, ... bulan) dibandingkan dengan tenor yang tidak bulat
tenor = ambil("""
    SELECT CASE WHEN s.tenor_tercatat % 12 = 0 THEN 'Tenor bulat (kelipatan 12)' ELSE 'Tenor tidak bulat' END AS jenis_tenor,
           COUNT(*) AS jumlah_pinjaman, AVG(f.macet) AS porsi_macet
    FROM fct_pinjaman f JOIN stg_pinjaman s USING (id_pinjaman)
    WHERE f.tahun_fiskal BETWEEN 2001 AND 2008
    GROUP BY 1 ORDER BY 1
""")
print(tenor.round(3).to_string(index=False))

# 2. latih model yang sama persis, dengan dan tanpa kolom tenor
data = ambil("""
    SELECT f.*, s.tenor_tercatat, s.kode_sektor
    FROM fct_pinjaman f JOIN stg_pinjaman s USING (id_pinjaman)
    WHERE f.tahun_fiskal BETWEEN 2001 AND 2007
    ORDER BY f.id_pinjaman
""")
FITUR_AMAN = ["plafon", "porsi_jaminan", "jumlah_karyawan", "kode_sektor"]
for kolom in ["status_usaha", "waralaba", "lokasi", "jenis_kredit", "dokumen_ringkas", "jarak_bank"]:
    data[kolom + "_kode"] = data[kolom].astype("category").cat.codes
    FITUR_AMAN.append(kolom + "_kode")

latih = data[data["tahun_fiskal"] <= 2005]
uji = data[data["tahun_fiskal"] == 2007]
baris_hasil = []
for nama, fitur in [("Tanpa tenor (jujur)", FITUR_AMAN), ("Dengan tenor (bocor)", FITUR_AMAN + ["tenor_tercatat"])]:
    model = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.06, max_leaf_nodes=15, random_state=0)
    model.fit(latih[fitur], latih["macet"])
    peluang = model.predict_proba(uji[fitur])[:, 1]
    baris_hasil.append({"model": nama, "auc": roc_auc_score(uji["macet"], peluang),
                        "akurasi": accuracy_score(uji["macet"], peluang > 0.5)})
hasil = pd.DataFrame(baris_hasil)
print(hasil.round(3).to_string(index=False))

simpan_csv(tenor, "bukti_tenor.csv")
simpan_csv(hasil, "bukti_kebocoran.csv")

gambar, (kiri, kanan) = plt.subplots(1, 2, figsize=(10.5, 4))
batang = kiri.bar(["Kelipatan 12", "Tidak bulat"], tenor["porsi_macet"] * 100, color=[ABU, ORANYE], width=0.6)
kiri.bar_label(batang, fmt="%.1f%%")
kiri.set_ylabel("Pinjaman macet (%)")
kiri.set_title("Tenor berubah setelah pinjaman macet")
batang = kanan.bar(["Tanpa tenor\n(jujur)", "Dengan tenor\n(bocor)"], hasil["auc"], color=[BIRU, ORANYE], width=0.6)
kanan.bar_label(batang, fmt="%.2f")
kanan.axhline(0.5, color="black", lw=0.8, ls="--")
kanan.set_ylim(0.4, 1.05)
kanan.set_ylabel("AUC di data 2007 (0,5 = menebak)")
kanan.set_title("Model terlihat hebat karena bocor")
simpan_gambar(gambar, "kebocoran_data.png")
