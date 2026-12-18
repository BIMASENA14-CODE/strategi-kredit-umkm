"""Fungsi kecil yang dipakai di semua langkah."""
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

FOLDER_UTAMA = Path(__file__).resolve().parent.parent
FILE_DATABASE = FOLDER_UTAMA / "data" / "kredit.duckdb"
FOLDER_TABLEAU = FOLDER_UTAMA / "hasil" / "tableau"
FOLDER_GAMBAR = FOLDER_UTAMA / "gambar"

BIRU = "#2f6690"
ORANYE = "#d97b29"
ABU = "#9aa5ad"
TUA = "#1b3a4b"

plt.rcParams.update({
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titlelocation": "left",
})


def ambil(perintah_sql):
    """Jalankan query dan kembalikan hasilnya sebagai tabel pandas."""
    database = duckdb.connect(str(FILE_DATABASE), read_only=True)
    hasil = database.sql(perintah_sql).df()
    database.close()
    return hasil


def simpan_csv(tabel, nama_file):
    FOLDER_TABLEAU.mkdir(parents=True, exist_ok=True)
    tabel.to_csv(FOLDER_TABLEAU / nama_file, index=False, float_format="%.6g")
    print("  tersimpan:", nama_file, "-", len(tabel), "baris")


def simpan_gambar(gambar, nama_file):
    FOLDER_GAMBAR.mkdir(parents=True, exist_ok=True)
    gambar.tight_layout()
    gambar.savefig(FOLDER_GAMBAR / nama_file, dpi=130)
    plt.close(gambar)
