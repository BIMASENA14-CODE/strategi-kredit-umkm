"""Langkah 5: pinjaman mana yang disetujui, dan kapan aturannya harus diperketat?

Empat aturan dibandingkan pada pinjaman tahun 2006, 2007, dan 2008:
  1. Tanpa skor      : semua disetujui (kondisi yang sebenarnya terjadi)
  2. Tolak 20%       : 20% skor terendah selalu ditolak
  3. Tolak 40%       : 40% skor terendah selalu ditolak
  4. Pakai alarm     : tolak 10% saat normal, 40% saat alarm menyala

Alarm dihitung dari pinjaman yang macet dalam 18 bulan pertama. Pada awal tiap tahun,
yang dipakai hanya angka yang memang sudah bisa dilihat saat itu.

Data ini tidak memuat bunga dan biaya, jadi angka di bawah adalah ASUMSI.
"""
import numpy as np
import pandas as pd

from alat import ABU, BIRU, FOLDER_UTAMA, ORANYE, TUA, ambil, plt, simpan_csv, simpan_gambar

MARGIN_BUNGA = 0.05             # bunga bersih per tahun setelah biaya dana
SALDO_RATA_RATA = 0.60          # rata-rata sisa pokok dibanding plafon
LAMA_LANCAR = 4.0               # rata-rata umur pinjaman lancar (tahun)
LAMA_MACET = 2.5                # lama pinjaman macet sempat membayar bunga (tahun)
BIAYA_AWAL = 0.015              # biaya proses, bagian dari plafon
BATAS_ALARM = 1.5               # alarm menyala kalau macet dini 1,5 kali dari biasanya
TOLAK_NORMAL, TOLAK_ALARM = 0.10, 0.40
TAHUN_UJI = [2006, 2007, 2008]

pinjaman = pd.read_parquet(FOLDER_UTAMA / "data" / "skor.parquet")


def hitung_laba(data, margin_bunga=MARGIN_BUNGA, pakai_jaminan=True):
    """Laba bersih tiap pinjaman selama umurnya."""
    lama = np.where(data["macet"] == 1, LAMA_MACET, LAMA_LANCAR)
    pendapatan = data["plafon"] * margin_bunga * SALDO_RATA_RATA * lama
    ditanggung_bank = 1 - data["porsi_jaminan"] if pakai_jaminan else 1
    return pendapatan - data["plafon"] * BIAYA_AWAL - data["pokok_macet"] * ditanggung_bank


# 1. alarm macet dini
vintage = ambil("SELECT * FROM mart_vintage ORDER BY tahun_fiskal, umur_bulan")
macet_18 = vintage[vintage["umur_bulan"] == 18].set_index("tahun_fiskal")["porsi_macet"]
baris_alarm = []
for tahun in range(2001, 2010):
    # tahun fiskal mulai 1 Oktober tahun sebelumnya, jadi pinjaman terbaru yang
    # sudah lengkap 18 bulan adalah pinjaman dari tiga tahun fiskal sebelumnya
    terbaru = tahun - 3
    biasanya = macet_18.loc[terbaru - 3:terbaru - 1].mean()
    rasio = macet_18.loc[terbaru] / biasanya
    baris_alarm.append({"tahun_keputusan": tahun, "pinjaman_yang_dilihat": terbaru, "macet_18_bulan": macet_18.loc[terbaru],
                        "biasanya": biasanya, "rasio": rasio, "alarm": int(rasio >= BATAS_ALARM)})
alarm = pd.DataFrame(baris_alarm)
print(alarm.round(4).to_string(index=False))
rasio_alarm = alarm.set_index("tahun_keputusan")["rasio"]



def terapkan_aturan(tahun, porsi_tolak, kolom="skor"):
    """Pinjaman yang lolos. Batasnya ditentukan dari pemohon tahun sebelumnya."""
    tahun_ini = pinjaman[pinjaman["tahun_fiskal"] == tahun]
    if porsi_tolak == 0:
        return tahun_ini
    tahun_lalu = pinjaman[pinjaman["tahun_fiskal"] == tahun - 1]
    return tahun_ini[tahun_ini[kolom] >= tahun_lalu[kolom].quantile(porsi_tolak)]


# 2. bandingkan aturan pada tahun uji
acak = np.random.default_rng(2017)
baris_strategi = []
for tahun in TAHUN_UJI:
    tahun_ini = pinjaman[pinjaman["tahun_fiskal"] == tahun]
    tolak_alarm = TOLAK_ALARM if rasio_alarm[tahun] >= BATAS_ALARM else TOLAK_NORMAL
    for nama, porsi_tolak in [("1. Tanpa skor", 0.0), ("2. Tolak 20%", 0.20), ("3. Tolak 40%", 0.40), ("4. Pakai alarm", tolak_alarm)]:
        disetujui = terapkan_aturan(tahun, porsi_tolak)
        # pembanding: jumlah yang ditolak sama, tetapi dipilih acak
        laba_acak = []
        for _ in range(50 if porsi_tolak > 0 else 1):
            pilih = acak.permutation(len(tahun_ini))[:len(disetujui)]
            laba_acak.append(hitung_laba(tahun_ini.iloc[pilih]).sum())
        baris_strategi.append({
            "tahun_fiskal": tahun, "aturan": nama,
            "pinjaman_diajukan": len(tahun_ini), "pinjaman_disetujui": len(disetujui),
            "plafon_diajukan": tahun_ini["plafon"].sum(), "plafon_disetujui": disetujui["plafon"].sum(),
            "jumlah_macet": int(disetujui["macet"].sum()),
            "rugi_bank": (disetujui["pokok_macet"] * (1 - disetujui["porsi_jaminan"])).sum(),
            "laba": hitung_laba(disetujui).sum(), "laba_kalau_tolak_acak": np.mean(laba_acak),
        })
strategi = pd.DataFrame(baris_strategi)
gabungan = strategi.drop(columns="tahun_fiskal").groupby("aturan").sum().reset_index()
gabungan["porsi_ditolak"] = 1 - gabungan["pinjaman_disetujui"] / gabungan["pinjaman_diajukan"]
gabungan["porsi_plafon_ditolak"] = 1 - gabungan["plafon_disetujui"] / gabungan["plafon_diajukan"]
gabungan["porsi_macet"] = gabungan["jumlah_macet"] / gabungan["pinjaman_disetujui"]
print(gabungan.assign(laba=gabungan["laba"] / 1e6, acak=gabungan["laba_kalau_tolak_acak"] / 1e6, rugi=gabungan["rugi_bank"] / 1e6)[
    ["aturan", "porsi_ditolak", "porsi_plafon_ditolak", "porsi_macet", "rugi", "laba", "acak"]].round(3).to_string(index=False))

# apakah scorecard lebih baik daripada cara sederhana, yaitu menolak pinjaman paling kecil?
laba_skor = 0
laba_ukuran = 0
for tahun in TAHUN_UJI:
    lolos_skor = terapkan_aturan(tahun, 0.40)
    # ambil pinjaman terbesar sebanyak yang lolos skor, supaya jumlahnya sama persis
    lolos_ukuran = pinjaman[pinjaman["tahun_fiskal"] == tahun].nlargest(len(lolos_skor), "plafon")
    laba_skor += hitung_laba(lolos_skor).sum()
    laba_ukuran += hitung_laba(lolos_ukuran).sum()
pembanding = pd.DataFrame({"cara": ["Skor", "Tolak pinjaman terkecil"], "laba": [laba_skor, laba_ukuran]})
print(pembanding.assign(laba=pembanding["laba"] / 1e6).round(1).to_string(index=False))
simpan_csv(pembanding, "pembanding_sederhana.csv")

# 3. apa akibatnya kalau alarm keliru? Bandingkan tolak 40% dengan tolak 10% di semua tahun
baris_alarm_palsu = []
for tahun in range(2002, 2010):
    laba_ketat = hitung_laba(terapkan_aturan(tahun, TOLAK_ALARM)).sum()
    laba_longgar = hitung_laba(terapkan_aturan(tahun, TOLAK_NORMAL)).sum()
    baris_alarm_palsu.append({"tahun_fiskal": tahun, "alarm": "Menyala" if rasio_alarm[tahun] >= BATAS_ALARM else "Mati",
                              "rasio": rasio_alarm[tahun], "untung_kalau_diperketat": laba_ketat - laba_longgar})
alarm_palsu = pd.DataFrame(baris_alarm_palsu)
print(alarm_palsu.round(2).to_string(index=False))
print("Total 2002-2009, selalu tolak 40%:", round(alarm_palsu["untung_kalau_diperketat"].sum() / 1e6, 1), "juta")
print("Total 2002-2009, ikut alarm      :", round(alarm_palsu.loc[alarm_palsu["alarm"] == "Menyala", "untung_kalau_diperketat"].sum() / 1e6, 1), "juta")

# 4. apakah kesimpulannya tetap kalau asumsi bunganya lain?
baris_uji = []
for margin in [0.03, 0.04, 0.05, 0.06, 0.07]:
    for nama, porsi_tolak in [("1. Tanpa skor", 0.0), ("2. Tolak 20%", 0.20), ("3. Tolak 40%", 0.40)]:
        laba = 0
        for tahun in TAHUN_UJI:
            laba += hitung_laba(terapkan_aturan(tahun, porsi_tolak), margin_bunga=margin).sum()
        baris_uji.append({"margin_bunga": margin, "aturan": nama, "laba": laba})
uji_asumsi = pd.DataFrame(baris_uji)
print((uji_asumsi.pivot(index="margin_bunga", columns="aturan", values="laba") / 1e6).round(1).to_string())

# 5. siapa yang paling banyak ditolak? Penting kalau tujuannya membantu usaha kecil
ukuran = pd.cut(pinjaman["plafon"], [0, 25000, 50000, 150000, np.inf], labels=["sampai $25 ribu", "$25-50 ribu", "$50-150 ribu", "di atas $150 ribu"])
baris_dampak = []
for nama_ukuran in ukuran.cat.categories:
    diajukan = pinjaman[(ukuran == nama_ukuran) & pinjaman["tahun_fiskal"].isin(TAHUN_UJI)]
    lolos = 0
    for tahun in TAHUN_UJI:
        lolos += terapkan_aturan(tahun, 0.40).index.isin(diajukan.index).sum()
    laba = hitung_laba(diajukan)
    baris_dampak.append({"ukuran_pinjaman": nama_ukuran, "jumlah_diajukan": len(diajukan), "porsi_ditolak": 1 - lolos / len(diajukan),
                         "porsi_macet": diajukan["macet"].mean(), "laba_per_100_dolar": laba.sum() / diajukan["plafon"].sum() * 100})
dampak = pd.DataFrame(baris_dampak)
print(dampak.round(3).to_string(index=False))

# 6. ringkasan untuk model keuangan di Excel
plafon_2006 = pinjaman[pinjaman["tahun_fiskal"] == 2006].groupby("kelas_risiko")["plafon"].sum()
per_kelas = pd.DataFrame({"porsi_plafon": plafon_2006 / plafon_2006.sum()})
for nama, tahun in [("normal", 2004), ("memburuk", 2006), ("krisis", 2007)]:
    bagian = pinjaman[pinjaman["tahun_fiskal"] == tahun].copy()
    bagian["rugi_bank"] = bagian["pokok_macet"] * (1 - bagian["porsi_jaminan"])
    bagian["plafon_macet"] = bagian["plafon"] * bagian["macet"]
    jumlah = bagian.groupby("kelas_risiko")[["pokok_macet", "rugi_bank", "plafon_macet", "plafon"]].sum()
    per_kelas["hilang_" + nama] = jumlah["pokok_macet"] / jumlah["plafon"]
    per_kelas["bank_" + nama] = jumlah["rugi_bank"] / jumlah["plafon"]
    per_kelas["macet_" + nama] = jumlah["plafon_macet"] / jumlah["plafon"]
macet_2004 = pinjaman[(pinjaman["tahun_fiskal"] == 2004) & (pinjaman["macet"] == 1)]
tahun_macet = np.ceil(macet_2004["bulan_sampai_macet"].clip(1, 84) / 12)
waktu_rugi = (macet_2004.groupby(tahun_macet)["pokok_macet"].sum() / macet_2004["pokok_macet"].sum()).reset_index()
waktu_rugi.columns = ["tahun_ke", "porsi_rugi"]
print(per_kelas.round(3).to_string())
print(waktu_rugi.round(3).to_string(index=False))
per_kelas.reset_index().to_csv(FOLDER_UTAMA / "hasil" / "masukan_excel_kelas.csv", index=False)
waktu_rugi.to_csv(FOLDER_UTAMA / "hasil" / "masukan_excel_waktu.csv", index=False)

simpan_csv(vintage, "vintage.csv")
simpan_csv(alarm, "alarm.csv")
simpan_csv(strategi, "strategi.csv")
simpan_csv(gabungan, "strategi_gabungan.csv")
simpan_csv(alarm_palsu, "alarm_palsu.csv")
simpan_csv(uji_asumsi, "uji_asumsi.csv")
simpan_csv(dampak, "dampak_ukuran.csv")
simpan_csv(ambil("SELECT * FROM mart_portofolio ORDER BY ALL"), "portofolio.csv")

gambar, sumbu = plt.subplots(figsize=(9, 4.6))
warna_tahun = {2002: ABU, 2003: ABU, 2004: ABU, 2005: "#7fb2d1", 2006: BIRU, 2007: ORANYE, 2008: TUA}
for tahun, warna in warna_tahun.items():
    garis = vintage[(vintage["tahun_fiskal"] == tahun) & (vintage["umur_bulan"] <= 60)]
    sumbu.plot(garis["umur_bulan"], garis["porsi_macet"] * 100, color=warna, lw=2)
    geser = {2007: 0.6, 2008: -0.9}.get(tahun, 0)        # dua garis ini berimpit di ujung
    sumbu.text(garis["umur_bulan"].iloc[-1] + 0.7, garis["porsi_macet"].iloc[-1] * 100 + geser, str(tahun), va="center", fontsize=9, color=warna)
sumbu.axvline(18, color="black", lw=0.8, ls="--")
sumbu.text(18.5, 34, "bulan ke-18: yang dipantau alarm", fontsize=9)
sumbu.set_xlabel("Bulan sejak pinjaman cair")
sumbu.set_ylabel("Sudah macet (%)")
sumbu.set_title("Pinjaman yang lebih baru macet lebih cepat")
simpan_gambar(gambar, "macet_per_angkatan.png")

gambar, sumbu = plt.subplots(figsize=(9, 3.8))
pilihan = gabungan[gabungan["aturan"] != "4. Pakai alarm"]
posisi = np.arange(len(pilihan))
sumbu.barh(posisi - 0.2, pilihan["laba"] / 1e6, 0.38, color=BIRU, label="Ditolak berdasarkan skor")
sumbu.barh(posisi + 0.2, pilihan["laba_kalau_tolak_acak"] / 1e6, 0.38, color=ABU, label="Ditolak acak, jumlah sama")
for nomor, (_, baris) in enumerate(pilihan.iterrows()):
    for geser, nilai in [(-0.2, baris["laba"]), (0.2, baris["laba_kalau_tolak_acak"])]:
        sumbu.text(max(nilai, 0) / 1e6 + 2, nomor + geser, f"${nilai / 1e6:,.0f} juta".replace("$-", "-$"), va="center", fontsize=9)
sumbu.set_yticks(posisi, pilihan["aturan"])
sumbu.invert_yaxis()
sumbu.set_xlim(right=pilihan["laba"].max() / 1e6 * 1.2)
sumbu.set_xlabel("Perkiraan laba pinjaman 2006-2008 (juta dolar)")
sumbu.set_title("Menolak berdasarkan skor menambah laba, menolak acak tidak")
sumbu.legend(frameon=False, loc="upper right")
simpan_gambar(gambar, "strategi.png")
