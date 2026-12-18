"""Langkah 1: unduh data mentah (sekitar 210 MB) lalu masukkan apa adanya ke database."""
import urllib.request

import duckdb

from alat import FILE_DATABASE, FOLDER_UTAMA

ALAMAT = "https://raw.githubusercontent.com/pengdsci/datasets/main/SBAloan/w06-SBAnational0{}.csv"
JUMLAH_BARIS_SEHARUSNYA = 899164          # sesuai artikel Li, Mickel, dan Taylor (2018)

folder_mentah = FOLDER_UTAMA / "data" / "mentah"
folder_mentah.mkdir(parents=True, exist_ok=True)
for nomor in range(1, 10):
    tujuan = folder_mentah / f"sba_{nomor}.csv"
    if tujuan.exists():
        continue
    print("  mengunduh bagian", nomor, "dari 9")
    sementara = tujuan.with_suffix(".sementara")
    urllib.request.urlretrieve(ALAMAT.format(nomor), sementara)
    sementara.rename(tujuan)               # nama akhir dipakai hanya kalau unduhan selesai

database = duckdb.connect(str(FILE_DATABASE))
database.execute("CREATE SCHEMA IF NOT EXISTS mentah")
database.execute(f"""
    CREATE OR REPLACE TABLE mentah.pinjaman AS
    SELECT * FROM read_csv('{folder_mentah.as_posix()}/sba_*.csv', all_varchar = true, header = true, union_by_name = true)
""")
jumlah_baris = database.sql("SELECT COUNT(*) FROM mentah.pinjaman").fetchall()[0][0]
database.close()
print(f"  {jumlah_baris:,} baris masuk ke database")
assert jumlah_baris == JUMLAH_BARIS_SEHARUSNYA, "Jumlah baris tidak sesuai, coba hapus folder data/mentah lalu ulangi"
