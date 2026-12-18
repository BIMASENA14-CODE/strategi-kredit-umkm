"""Langkah 4: scorecard kredit, cara yang umum dipakai bank.

Yang ditebak adalah macet dalam 36 bulan. Model dilatih dengan pinjaman tahun
2001-2003, karena pada Oktober 2006 nasib 36 bulannya sudah diketahui. Setelah itu
diuji pada 2006, 2007, dan 2008. Jadi tidak ada informasi masa depan yang terpakai.

Skor tinggi = risiko rendah. Skor 600 berarti 30 pinjaman lancar untuk tiap 1 macet,
dan setiap naik 20 poin perbandingannya menjadi dua kali lipat.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.tree import DecisionTreeClassifier

from alat import ABU, BIRU, FOLDER_UTAMA, ORANYE, ambil, plt, simpan_csv, simpan_gambar

TAHUN_LATIH = [2001, 2002, 2003]
TAHUN_UJI = [2006, 2007, 2008]
FITUR_ANGKA = ["plafon", "porsi_jaminan", "jumlah_karyawan"]
FITUR_KATEGORI = ["sektor", "wilayah", "status_usaha", "waralaba", "lokasi", "jenis_kredit", "dokumen_ringkas", "jarak_bank"]
IV_MINIMAL = 0.02                     # di bawah ini fitur dianggap tidak membantu
SKOR_DASAR, PERBANDINGAN_DASAR, POIN_GANDA = 600, 30, 20

data = ambil("""
    SELECT f.*, s.sektor, w.wilayah
    FROM fct_pinjaman f
    JOIN dim_sektor s USING (id_sektor)
    JOIN dim_wilayah w USING (id_wilayah)
    WHERE f.tahun_fiskal BETWEEN 2001 AND 2009
    ORDER BY f.id_pinjaman
""")
latih = data["tahun_fiskal"].isin(TAHUN_LATIH)

# 1. kelompokkan nilai angka. Batasnya dicari hanya dari data latih.
kelompok = pd.DataFrame(index=data.index)
for fitur in FITUR_ANGKA:
    nilai = data[[fitur]].fillna(data.loc[latih, fitur].median())
    pohon = DecisionTreeClassifier(max_leaf_nodes=6, min_samples_leaf=0.05, random_state=0)
    pohon.fit(nilai[latih], data.loc[latih, "macet_36_bulan"])
    batas = sorted(pohon.tree_.threshold[pohon.tree_.feature == 0])
    kelompok[fitur] = pd.cut(nilai[fitur], [-np.inf] + batas + [np.inf]).astype(str)
    urutan = pd.cut(nilai[fitur], [-np.inf] + batas + [np.inf], labels=False)
    for nomor in range(len(batas) + 1):
        bawah = "" if nomor == 0 else f"{batas[nomor - 1]:,.2f}" if fitur == "porsi_jaminan" else f"{batas[nomor - 1]:,.0f}"
        atas = "" if nomor == len(batas) else f"{batas[nomor]:,.2f}" if fitur == "porsi_jaminan" else f"{batas[nomor]:,.0f}"
        if nomor == 0:
            label = f"sampai {atas}"
        elif nomor == len(batas):
            label = f"di atas {bawah}"
        else:
            label = f"{bawah} sampai {atas}"
        kelompok.loc[urutan == nomor, fitur] = label
for fitur in FITUR_KATEGORI:
    kelompok[fitur] = data[fitur]
# sektor dengan pinjaman terlalu sedikit digabung supaya poinnya tidak asal
jumlah_per_sektor = data.loc[latih, "sektor"].value_counts()
sektor_kecil = jumlah_per_sektor[jumlah_per_sektor < 1000].index
kelompok.loc[data["sektor"].isin(sektor_kecil), "sektor"] = "Sektor kecil lainnya"

# 2. hitung WoE (seberapa aman tiap kelompok) dan IV (seberapa berguna fiturnya)
#    "Tidak tercatat" sengaja tidak diberi poin. Porsi macetnya melompat-lompat antar tahun
#    (misalnya lokasi: 16% di 2003, lalu 1% di 2005), jadi itu soal pencatatan, bukan risiko.
tabel_woe = []
for fitur in FITUR_ANGKA + FITUR_KATEGORI:
    tercatat = latih & (kelompok[fitur] != "Tidak tercatat")
    hitung = data[tercatat].groupby(kelompok.loc[tercatat, fitur])["macet_36_bulan"].agg(["count", "sum"])
    macet = hitung["sum"] + 0.5
    lancar = hitung["count"] - hitung["sum"] + 0.5
    porsi_macet = macet / macet.sum()
    porsi_lancar = lancar / lancar.sum()
    woe = np.log(porsi_lancar / porsi_macet)
    iv = ((porsi_lancar - porsi_macet) * woe).sum()
    for nama_kelompok in hitung.index:
        tabel_woe.append({"fitur": fitur, "kelompok": nama_kelompok, "jumlah": hitung.loc[nama_kelompok, "count"],
                          "porsi_macet": hitung.loc[nama_kelompok, "sum"] / hitung.loc[nama_kelompok, "count"],
                          "woe": woe[nama_kelompok], "iv_fitur": iv})
tabel_woe = pd.DataFrame(tabel_woe)
daftar_iv = tabel_woe.groupby("fitur")["iv_fitur"].first().sort_values(ascending=False)
print(daftar_iv.round(3).to_string())
fitur_terpilih = list(daftar_iv[daftar_iv >= IV_MINIMAL].index)

# 3. regresi logistik di atas nilai WoE
nilai_woe = pd.DataFrame(index=data.index)
for fitur in fitur_terpilih:
    kamus = tabel_woe[tabel_woe["fitur"] == fitur].set_index("kelompok")["woe"]
    nilai_woe[fitur] = kelompok[fitur].map(kamus).fillna(0)
while True:
    model = LogisticRegression(C=1000, max_iter=1000).fit(nilai_woe[fitur_terpilih][latih], data.loc[latih, "macet_36_bulan"])
    koefisien = pd.Series(model.coef_[0], index=fitur_terpilih)
    if (koefisien < 0).all():
        break
    # arah terbalik berarti isinya sudah terwakili fitur lain, jadi dikeluarkan
    print("Dikeluarkan karena arahnya terbalik:", koefisien.idxmax())
    fitur_terpilih.remove(koefisien.idxmax())
print("Fitur yang dipakai:", fitur_terpilih)

# 4. ubah jadi poin
faktor = POIN_GANDA / np.log(2)
geser = SKOR_DASAR - faktor * np.log(PERBANDINGAN_DASAR)
poin_awal = geser - faktor * model.intercept_[0]
kartu = tabel_woe[tabel_woe["fitur"].isin(fitur_terpilih)].copy()
kartu["poin"] = (-kartu["fitur"].map(koefisien) * kartu["woe"] * faktor).round().astype(int)
data["skor"] = round(poin_awal)
for fitur in fitur_terpilih:
    kamus = kartu[kartu["fitur"] == fitur].set_index("kelompok")["poin"]
    data["skor"] += kelompok[fitur].map(kamus).fillna(0)
print("Poin awal:", round(poin_awal))
print(kartu[["fitur", "kelompok", "jumlah", "porsi_macet", "poin"]].round(3).to_string(index=False))

# 5. pembanding: model yang lebih rumit dengan fitur yang sama
kode = pd.DataFrame({fitur: data[fitur].astype("category").cat.codes if fitur in FITUR_KATEGORI else data[fitur] for fitur in fitur_terpilih})
pembanding = HistGradientBoostingClassifier(max_iter=150, learning_rate=0.05, max_leaf_nodes=12, min_samples_leaf=200, random_state=0)
pembanding.fit(kode[latih], data.loc[latih, "macet_36_bulan"])
peluang_pembanding = pembanding.predict_proba(kode)[:, 1]
data["peluang_macet"] = 1 / (1 + np.exp((data["skor"] - geser) / faktor))


# 6. nilai model per tahun
def hitung_psi(skor_awal, skor_baru):
    """Seberapa jauh pemohon sekarang berbeda dari data latih. Di atas 0,25 = berubah besar."""
    batas = np.unique(np.quantile(skor_awal, np.arange(0.1, 1, 0.1)))
    awal = np.bincount(np.digitize(skor_awal, batas), minlength=len(batas) + 1) / len(skor_awal)
    baru = np.bincount(np.digitize(skor_baru, batas), minlength=len(batas) + 1) / len(skor_baru)
    awal, baru = awal.clip(0.0001), baru.clip(0.0001)
    return ((baru - awal) * np.log(baru / awal)).sum()


baris_nilai = []
for nama, pilih in [("2001-2003 (latih)", latih)] + [(str(t), data["tahun_fiskal"] == t) for t in TAHUN_UJI]:
    macet = data.loc[pilih, "macet_36_bulan"]
    salah, benar, _ = roc_curve(macet, -data.loc[pilih, "skor"])
    auc = roc_auc_score(macet, -data.loc[pilih, "skor"])
    baris_nilai.append({
        "periode": nama, "jumlah_pinjaman": int(pilih.sum()), "auc": auc, "gini": 2 * auc - 1, "ks": (benar - salah).max(),
        "auc_pembanding": roc_auc_score(macet, peluang_pembanding[pilih]),
        "psi": hitung_psi(data.loc[latih, "skor"].values, data.loc[pilih, "skor"].values),
        "perkiraan_macet": data.loc[pilih, "peluang_macet"].mean(), "macet_sebenarnya": macet.mean(),
    })
nilai_model = pd.DataFrame(baris_nilai)
print(nilai_model.round(3).to_string(index=False))

# 7. kelas risiko A (paling aman) sampai E, masing-masing 20% dari data latih
batas_kelas = np.quantile(data.loc[latih, "skor"], [0.2, 0.4, 0.6, 0.8])
data["kelas_risiko"] = np.array(["E", "D", "C", "B", "A"])[np.digitize(data["skor"], batas_kelas)]
per_kelas = data[~latih & data["tahun_fiskal"].isin(TAHUN_UJI)].groupby(["tahun_fiskal", "kelas_risiko"]).agg(
    jumlah_pinjaman=("macet", "count"), macet_36_bulan=("macet_36_bulan", "mean"), macet_akhir=("macet", "mean")).reset_index()
print(per_kelas.round(3).to_string(index=False))

# bentuk memanjang supaya mudah dibuat grafik di Tableau
bagian_grafik = []
for nama_kolom, nama_jenis in [("perkiraan_macet", "Perkiraan model"), ("macet_sebenarnya", "Sebenarnya")]:
    bagian = nilai_model[["periode"]].copy()
    bagian["jenis"] = nama_jenis
    bagian["porsi_macet"] = nilai_model[nama_kolom]
    bagian_grafik.append(bagian)
simpan_csv(pd.concat(bagian_grafik), "perkiraan_dan_kenyataan.csv")
simpan_csv(kartu, "scorecard.csv")
simpan_csv(nilai_model, "nilai_model.csv")
simpan_csv(per_kelas, "kelas_risiko.csv")
data[["id_pinjaman", "tahun_fiskal", "skor", "kelas_risiko", "peluang_macet", "sektor", "wilayah", "jenis_kredit",
      "plafon", "porsi_jaminan", "pokok_macet", "macet", "macet_36_bulan", "bulan_sampai_macet"]].to_parquet(
    FOLDER_UTAMA / "data" / "skor.parquet")

gambar, (kiri, kanan) = plt.subplots(1, 2, figsize=(11, 4.2))
tabel = per_kelas.pivot(index="kelas_risiko", columns="tahun_fiskal", values="macet_akhir") * 100
for tahun, warna in zip(TAHUN_UJI, [ABU, BIRU, ORANYE]):
    kiri.plot(tabel.index, tabel[tahun], "o-", color=warna, lw=2, label=str(tahun))
kiri.set_ylim(0)
kiri.set_ylabel("Akhirnya macet (%)")
kiri.set_xlabel("Kelas risiko saat pengajuan")
kiri.set_title("Scorecard tetap mengurutkan risiko")
kiri.legend(frameon=False)
posisi = np.arange(len(nilai_model))
kanan.bar(posisi - 0.2, nilai_model["perkiraan_macet"] * 100, 0.38, color=ABU, label="Perkiraan model")
kanan.bar(posisi + 0.2, nilai_model["macet_sebenarnya"] * 100, 0.38, color=ORANYE, label="Sebenarnya")
kanan.set_xticks(posisi, ["Latih"] + [str(t) for t in TAHUN_UJI])
kanan.set_ylabel("Macet dalam 36 bulan (%)")
kanan.set_title("Tetapi besarnya jauh meleset saat krisis")
kanan.legend(frameon=False)
simpan_gambar(gambar, "scorecard.png")
