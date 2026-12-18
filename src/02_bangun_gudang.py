"""Langkah 2: bangun gudang data dengan dbt, sekaligus jalankan semua uji kualitas."""
import shutil
import subprocess
import sys
from pathlib import Path

from alat import FOLDER_UTAMA

folder_dbt = FOLDER_UTAMA / "gudang_data"
# cari perintah dbt di folder yang sama dengan python, kalau tidak ada pakai yang di PATH
perintah_dbt = shutil.which("dbt", path=str(Path(sys.executable).parent)) or shutil.which("dbt")
assert perintah_dbt, "dbt belum terpasang. Jalankan: pip install -r requirements.txt"
subprocess.run([perintah_dbt, "build", "--profiles-dir", "."], cwd=folder_dbt, check=True)
