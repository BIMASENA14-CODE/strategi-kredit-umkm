# Strategi Kredit untuk Usaha Kecil

Pinjaman mana yang sebaiknya disetujui, kapan aturannya perlu diperketat, dan bagaimana dampaknya ke laba lima tahun ke depan? Project ini memakai data 899.164 pinjaman usaha kecil di Amerika Serikat, termasuk yang cair menjelang krisis 2008.

**Dashboard Tableau:** buka `dashboard/dashboard_kredit.twbx` dengan Tableau Public. Link online: menyusul  
**Model keuangan:** [hasil/model_keuangan_kredit.xlsx](hasil/model_keuangan_kredit.xlsx)

![Macet per angkatan](gambar/macet_per_angkatan.png)

## Hasil singkat

1. **Ada kolom yang membocorkan jawaban.** Memakai kolom tenor, AUC model mencapai 0,96. Ternyata tenor berubah setelah pinjaman macet, jadi tidak boleh dipakai. Nilai jujurnya sekitar 0,6.
2. **Scorecard tetap berguna walau tidak sempurna.** Menolak 40% pemohon dengan skor terendah menaikkan perkiraan laba pinjaman 2006-2008 dari $11 juta menjadi $178 juta. Plafon yang hilang hanya 9%. Menolak pinjaman terkecil dengan jumlah yang sama hanya menghasilkan $92 juta.
3. **Laba awal bisa menipu.** Di skenario krisis, lima tahun pertama terlihat untung $210 juta, tetapi akhirnya rugi $66 juta karena banyak pinjaman macet baru muncul setelah tahun kelima.
4. **Ada harga sosialnya.** Aturan itu menolak 75% pemohon pinjaman di bawah $25 ribu.

Semua angka laba memakai asumsi bunga dan biaya, karena datanya tidak memuat keduanya. Rekomendasinya ada di [memo untuk direksi](dokumen/memo_direksi.md).

## Alur

```mermaid
flowchart LR
    A["899 ribu pinjaman"] --> B["Gudang data dbt dan uji kualitas"]
    B --> C["Cek kebocoran data"]
    C --> D["Scorecard"]
    B --> E["Alarm macet dini"]
    D --> F["Strategi persetujuan"]
    E --> F
    F --> G["Model keuangan Excel"]
    F --> H["Dashboard Tableau"]
```

## 1. Gudang data

Data mentah dibersihkan dengan dbt dan DuckDB menjadi satu tabel fakta (`fct_pinjaman`) dan dua tabel dimensi (`dim_sektor`, `dim_wilayah`). Setiap kali dibangun, 15 uji kualitas ikut dijalankan. Satu uji sengaja dibiarkan memberi peringatan: 3 pinjaman punya tanggal macet sebelum tanggal cair di data aslinya.

Yang dikeluarkan dari analisis:
- pinjaman di luar tahun 1995-2010 atau yang statusnya kosong
- pinjaman dengan jaminan 100%, karena tidak satu pun tercatat macet di 2002-2008 dan isinya program yang berbeda
- 1.687 pinjaman tanpa tanggal cair dan 23 pinjaman macet tanpa tanggal macet

Sisanya 688.362 pinjaman.

## 2. Cek kebocoran

![Kebocoran data](gambar/kebocoran_data.png)

Pinjaman biasanya bertenor 12, 24, 36 bulan, dan seterusnya. Di data ini, pinjaman yang tenornya tidak bulat macetnya 71%, sedangkan yang bulat hanya 4%. Artinya tenor yang tercatat bukan tenor saat pengajuan, melainkan sudah disesuaikan setelah macet.

## 3. Scorecard

Modelnya regresi logistik dengan WoE, lalu diubah menjadi poin. Yang ditebak adalah macet dalam 36 bulan. Data latihnya pinjaman 2001-2003, karena hasil 36 bulannya sudah diketahui pada Oktober 2006.

![Scorecard](gambar/scorecard.png)

| Periode | AUC | KS | PSI | Perkiraan macet | Sebenarnya |
|---|---|---|---|---|---|
| 2001-2003 (latih) | 0,71 | 0,32 | - | 2,7% | 2,6% |
| 2006 | 0,62 | 0,18 | 0,38 | 4,0% | 11,4% |
| 2007 | 0,59 | 0,15 | 0,47 | 4,0% | 20,1% |
| 2008 | 0,62 | 0,20 | 0,30 | 3,7% | 23,9% |

Urutan risikonya masih benar, tetapi besarnya jauh meleset. PSI di atas 0,25 berarti pemohonnya sudah banyak berubah dibanding data latih. Model yang lebih rumit (gradient boosting) hanya sedikit lebih baik, jadi scorecard dipilih karena lebih mudah dijelaskan.

## 4. Strategi

![Strategi](gambar/strategi.png)

Saya juga menguji alarm: aturan diperketat kalau pinjaman macet di 18 bulan pertama mencapai 1,5 kali dari biasanya. Alarm ini menyala di 2006, 2007, dan 2008, tetapi juga keliru di 2002 dan 2003. Kalau dihitung dari 2002 sampai 2009, mengikuti alarm menambah $68 juta, sedangkan selalu ketat menambah $91 juta. Jadi alarm cocok sebagai tanda untuk memeriksa, bukan untuk mengubah aturan secara otomatis.

## Isi folder

```
src/             kode Python, dijalankan berurutan dari 01 sampai 06
gudang_data/     project dbt: model, uji kualitas, dan daftar kode sektor
hasil/           model Excel dan file CSV untuk Tableau
dashboard/       dashboard Tableau
gambar/          grafik untuk README
dokumen/         memo direksi
```

## Menjalankan

```bash
pip install -r requirements.txt
python src/jalankan_semua.py
```

Data mentah sekitar 210 MB diunduh otomatis saat pertama kali dijalankan.

## Keterbatasan

- Datanya hanya berisi pinjaman yang sudah disetujui dan sudah selesai. Pemohon yang ditolak dan pinjaman yang masih berjalan tidak ada, jadi porsi macetnya bisa lebih tinggi dari kenyataan.
- Bunga, biaya dana, dan biaya operasional adalah asumsi. Kalau bunga bersihnya 4%, semua aturan rugi di 2006-2008, tetapi aturan ketat tetap paling kecil ruginya.
- Kolom jarak bank memakai nama bank saat data diambil, yang bisa berbeda dari bank saat pengajuan.
- Kondisi Amerika 1995-2010 berbeda dengan Indonesia. Yang bisa dipakai adalah caranya, bukan angkanya.

## Sumber data

Li, M., Mickel, A., dan Taylor, S. (2018). *"Should This Loan be Approved or Denied?": A Large Dataset with Class Assignment Guidelines*. Journal of Statistics Education, 26(1). [doi.org/10.1080/10691898.2018.1434342](https://doi.org/10.1080/10691898.2018.1434342). Salinan datanya diunduh dari [pengdsci/datasets](https://github.com/pengdsci/datasets).
