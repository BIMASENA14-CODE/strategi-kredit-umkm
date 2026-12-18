"""Jalankan semua langkah berurutan."""
import subprocess
import sys
from pathlib import Path

for langkah in sorted(Path(__file__).parent.glob("0*.py")):
    print("\n===", langkah.name, flush=True)
    subprocess.run([sys.executable, str(langkah)], check=True, cwd=langkah.parent)
print("\nSelesai. Lihat folder hasil/")
