"""Langkah 6: model keuangan di Excel untuk tim perencanaan.

Semua hitungan ditulis sebagai rumus Excel, jadi asumsinya bisa diganti langsung di file.
"""
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.series import SeriesLabel
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

from alat import FOLDER_UTAMA

kelas = pd.read_csv(FOLDER_UTAMA / "hasil" / "masukan_excel_kelas.csv")
waktu = pd.read_csv(FOLDER_UTAMA / "hasil" / "masukan_excel_waktu.csv")
SKENARIO = ["Normal", "Memburuk", "Krisis"]
KOLOM_TAHUN = ["B", "C", "D", "E", "F"]

BIASA = Font(name="Arial", size=10)
TEBAL = Font(name="Arial", size=10, bold=True)
JUDUL = Font(name="Arial", size=15, bold=True, color="1B3A4B")
CATATAN = Font(name="Arial", size=9, italic=True, color="5C6B75")
MASUKAN = Font(name="Arial", size=10, color="0000FF")
DARI_SHEET_LAIN = Font(name="Arial", size=10, color="008000")
KEPALA = Font(name="Arial", size=10, bold=True, color="FFFFFF")
LATAR_KEPALA = PatternFill("solid", fgColor="2F6690")
LATAR_KUNING = PatternFill("solid", fgColor="FFFF00")
GARIS_ATAS = Border(top=Side(style="thin", color="1B3A4B"))
UANG = '#,##0.0;(#,##0.0);"-"'
PERSEN = '0.0%;(0.0%);"-"'


def tulis(sheet, alamat, isi, huruf=BIASA, format_angka=None, latar=None):
    sel = sheet[alamat]
    sel.value = isi
    sel.font = huruf
    if format_angka:
        sel.number_format = format_angka
    if latar:
        sel.fill = latar
    return sel


def baris_kepala(sheet, nomor_baris, daftar_judul):
    for nomor, judul in enumerate(daftar_judul):
        sel = sheet.cell(nomor_baris, nomor + 1, judul)
        sel.font = KEPALA
        sel.fill = LATAR_KEPALA
        sel.alignment = Alignment(horizontal="left" if nomor == 0 else "center", vertical="center", wrap_text=True)


buku = Workbook()
ringkasan = buku.active
ringkasan.title = "Ringkasan"
asumsi = buku.create_sheet("Asumsi")
proyeksi = buku.create_sheet("Proyeksi")

# ---------------------------------------------------------------- Asumsi
tulis(asumsi, "A1", "Asumsi", JUDUL)
tulis(asumsi, "A2", "Tulisan biru boleh diganti. Sel kuning paling berpengaruh. Angka lain akan menghitung ulang sendiri.", CATATAN)
baris_kepala(asumsi, 4, ["Asumsi umum", "Nilai", "Keterangan"])
umum = [
    ("Pengajuan tahun pertama (juta dolar)", 1000, UANG, "Contoh. Ganti dengan target perusahaan", False),
    ("Pertumbuhan pengajuan per tahun", 0.05, PERSEN, "Contoh. Ganti dengan rencana perusahaan", False),
    ("Bunga bersih per tahun", 0.05, PERSEN, "Setelah biaya dana. Asumsi, tidak ada di data", True),
    ("Biaya awal (bagian dari plafon)", 0.015, PERSEN, "Asumsi, tidak ada di data", False),
    ("Bunga yang hilang dari pinjaman macet", 0.375, PERSEN, "Pinjaman macet membayar 2,5 tahun, yang lancar 4 tahun", False),
]
for nomor, (nama, nilai, bentuk, keterangan, penting) in enumerate(umum):
    baris = 5 + nomor
    tulis(asumsi, f"A{baris}", nama)
    tulis(asumsi, f"B{baris}", nilai, MASUKAN, bentuk, LATAR_KUNING if penting else None)
    tulis(asumsi, f"C{baris}", keterangan, CATATAN)

baris_kepala(asumsi, 11, ["Kelas risiko", "Porsi pengajuan", "Disetujui? (1 = ya, 0 = tidak)",
                          "Pokok hilang: Normal", "Pokok hilang: Memburuk", "Pokok hilang: Krisis",
                          "Ditanggung bank: Normal", "Ditanggung bank: Memburuk", "Ditanggung bank: Krisis",
                          "Plafon macet: Normal", "Plafon macet: Memburuk", "Plafon macet: Krisis"])
asumsi.row_dimensions[11].height = 44
KOLOM_DATA = ["hilang_normal", "hilang_memburuk", "hilang_krisis", "bank_normal", "bank_memburuk", "bank_krisis",
              "macet_normal", "macet_memburuk", "macet_krisis"]
for nomor, data in kelas.iterrows():
    baris = 12 + nomor
    tulis(asumsi, f"A{baris}", data["kelas_risiko"], TEBAL)
    tulis(asumsi, f"B{baris}", round(data["porsi_plafon"], 4), MASUKAN, PERSEN)
    tulis(asumsi, f"C{baris}", 1, MASUKAN, "0", LATAR_KUNING).alignment = Alignment(horizontal="center")
    for huruf_kolom, nama_kolom in zip("DEFGHIJKL", KOLOM_DATA):
        tulis(asumsi, f"{huruf_kolom}{baris}", round(data[nama_kolom], 4), MASUKAN, PERSEN)
tulis(asumsi, "A17", "Jumlah", TEBAL)
tulis(asumsi, "B17", "=SUM(B12:B16)", TEBAL, PERSEN)
tulis(asumsi, "C17", '=IF(ABS(B17-1)<0.001,"Porsi pas 100%","Porsi belum 100%, periksa lagi")', CATATAN)
tulis(asumsi, "A18", "Sumber: pinjaman SBA. Porsi pengajuan dari 2006. Normal = pinjaman 2004, Memburuk = 2006, Krisis = 2007. Semua persentase dihitung dari plafon.", CATATAN)
pilihan = DataValidation(type="list", formula1='"1,0"', allow_blank=False)
asumsi.add_data_validation(pilihan)
pilihan.add("C12:C16")

baris_kepala(asumsi, 21, ["Umur pinjaman", "Sisa pokok rata-rata", "Porsi pokok hilang yang muncul"])
asumsi.row_dimensions[21].height = 30
sisa_pokok = [0.85, 0.62, 0.42, 0.27, 0.15, 0.07, 0.02]
for nomor in range(7):
    baris = 22 + nomor
    tulis(asumsi, f"A{baris}", f"Tahun ke-{nomor + 1}" + (" dan sesudahnya" if nomor == 6 else ""))
    tulis(asumsi, f"B{baris}", sisa_pokok[nomor], MASUKAN, PERSEN)
    tulis(asumsi, f"C{baris}", round(waktu.loc[nomor, "porsi_rugi"], 4), MASUKAN, PERSEN)
tulis(asumsi, "A29", "Jumlah", TEBAL)
tulis(asumsi, "B29", "=SUM(B22:B28)", TEBAL, "0.00")
tulis(asumsi, "C29", "=SUM(C22:C28)", TEBAL, PERSEN)
tulis(asumsi, "A30", "Sisa pokok adalah asumsi, jumlahnya 2,4 tahun seperti di langkah 5. Waktu munculnya pokok hilang dari pinjaman SBA tahun 2004.", CATATAN)

# ---------------------------------------------------------------- Proyeksi
tulis(proyeksi, "A1", "Proyeksi 5 tahun (juta dolar)", JUDUL)
tulis(proyeksi, "A2", "Semua angka di sini rumus. Ubah isinya lewat sheet Asumsi.", CATATAN)
posisi = {}
for urutan, skenario in enumerate(SKENARIO):
    awal = 4 + urutan * 17
    kolom_hilang, kolom_bank, kolom_macet = [("D", "G", "J"), ("E", "H", "K"), ("F", "I", "L")][urutan]
    posisi[skenario] = awal
    baris_kepala(proyeksi, awal, [f"Skenario {skenario}", "Tahun 1", "Tahun 2", "Tahun 3", "Tahun 4", "Tahun 5", "Jumlah 5 tahun"])
    nama_baris = ["Plafon disalurkan", "Pendapatan bunga", "Biaya awal", "Pokok macet", "Diganti penjamin", "Laba", "Laba kumulatif"]
    for nomor, nama in enumerate(nama_baris):
        tulis(proyeksi, f"A{awal + 1 + nomor}", nama, TEBAL if nama.startswith("Laba") else BIASA)
    disetujui = "SUMPRODUCT(Asumsi!$B$12:$B$16,Asumsi!$C$12:$C$16)"
    for tambahan, nama, kolom_sumber in [(9, "Pokok hilang per plafon", kolom_hilang), (10, "Pokok hilang yang ditanggung bank", kolom_bank)]:
        tulis(proyeksi, f"A{awal + tambahan}", nama)
        tulis(proyeksi, f"B{awal + tambahan}", f"=IF({disetujui}=0,0,SUMPRODUCT(Asumsi!$B$12:$B$16,Asumsi!$C$12:$C$16,Asumsi!${kolom_sumber}$12:${kolom_sumber}$16)/{disetujui})", DARI_SHEET_LAIN, PERSEN)
    tulis(proyeksi, f"A{awal + 11}", "Bagian bunga yang benar-benar diterima")
    tulis(proyeksi, f"B{awal + 11}", f"=IF({disetujui}=0,0,1-Asumsi!$B$9*SUMPRODUCT(Asumsi!$B$12:$B$16,Asumsi!$C$12:$C$16,Asumsi!${kolom_macet}$12:${kolom_macet}$16)/{disetujui})", DARI_SHEET_LAIN, PERSEN)
    tulis(proyeksi, f"A{awal + 12}", "Setelah tahun 5: bunga yang masih akan masuk")
    tulis(proyeksi, f"A{awal + 13}", "Setelah tahun 5: pokok hilang yang masih akan muncul")
    tulis(proyeksi, f"A{awal + 14}", "Laba sampai semua pinjaman selesai", TEBAL)

    for nomor_tahun, kolom in enumerate(KOLOM_TAHUN):
        tulis(proyeksi, f"{kolom}{awal + 1}", f"=Asumsi!$B$5*(1+Asumsi!$B$6)^{nomor_tahun}*SUMPRODUCT(Asumsi!$B$12:$B$16,Asumsi!$C$12:$C$16)", DARI_SHEET_LAIN, UANG)
        # pinjaman tahun ini dan tahun-tahun sebelumnya sama-sama menghasilkan bunga dan macet
        bagian_bunga = []
        bagian_macet = []
        for nomor_asal in range(nomor_tahun + 1):
            kolom_asal = KOLOM_TAHUN[nomor_asal]
            baris_umur = 22 + nomor_tahun - nomor_asal
            bagian_bunga.append(f"{kolom_asal}{awal + 1}*Asumsi!$B${baris_umur}")
            bagian_macet.append(f"{kolom_asal}{awal + 1}*Asumsi!$C${baris_umur}")
        tulis(proyeksi, f"{kolom}{awal + 2}", f"=Asumsi!$B$7*$B${awal + 11}*({'+'.join(bagian_bunga)})", DARI_SHEET_LAIN, UANG)
        tulis(proyeksi, f"{kolom}{awal + 3}", f"=-{kolom}{awal + 1}*Asumsi!$B$8", DARI_SHEET_LAIN, UANG)
        tulis(proyeksi, f"{kolom}{awal + 4}", f"=-$B${awal + 9}*({'+'.join(bagian_macet)})", DARI_SHEET_LAIN, UANG)
        tulis(proyeksi, f"{kolom}{awal + 5}", f"=($B${awal + 9}-$B${awal + 10})*({'+'.join(bagian_macet)})", DARI_SHEET_LAIN, UANG)
        tulis(proyeksi, f"{kolom}{awal + 6}", f"=SUM({kolom}{awal + 2}:{kolom}{awal + 5})", TEBAL, UANG).border = GARIS_ATAS
        tulis(proyeksi, f"{kolom}{awal + 7}", f"=SUM($B{awal + 6}:{kolom}{awal + 6})", BIASA, UANG)
    for tambahan in range(1, 7):
        tulis(proyeksi, f"G{awal + tambahan}", f"=SUM(B{awal + tambahan}:F{awal + tambahan})", TEBAL, UANG)
    tulis(proyeksi, f"B{awal + 12}", f"=Asumsi!$B$7*$B${awal + 11}*Asumsi!$B$29*G{awal + 1}-G{awal + 2}", DARI_SHEET_LAIN, UANG)
    tulis(proyeksi, f"B{awal + 13}", f"=-($B${awal + 10}*Asumsi!$C$29*G{awal + 1}+G{awal + 4}+G{awal + 5})", DARI_SHEET_LAIN, UANG)
    tulis(proyeksi, f"B{awal + 14}", f"=G{awal + 6}+B{awal + 12}+B{awal + 13}", TEBAL, UANG).border = GARIS_ATAS

# ---------------------------------------------------------------- Ringkasan
tulis(ringkasan, "A1", "Rencana Penyaluran Kredit Usaha Kecil", JUDUL)
tulis(ringkasan, "A2", "Nilai dalam juta dolar. Laba memakai asumsi bunga dan biaya di sheet Asumsi.", CATATAN)
baris_kepala(ringkasan, 4, ["Skenario", "Laba 5 tahun pertama", "Laba sampai semua pinjaman selesai", "Pokok hilang ditanggung bank", "Bunga bersih minimal supaya impas"])
ringkasan.row_dimensions[4].height = 44
for nomor, skenario in enumerate(SKENARIO):
    baris = 5 + nomor
    awal = posisi[skenario]
    tulis(ringkasan, f"A{baris}", skenario, TEBAL)
    tulis(ringkasan, f"B{baris}", f"=Proyeksi!G{awal + 6}", DARI_SHEET_LAIN, UANG)
    tulis(ringkasan, f"C{baris}", f"=Proyeksi!B{awal + 14}", DARI_SHEET_LAIN, UANG)
    tulis(ringkasan, f"D{baris}", f"=Proyeksi!B{awal + 10}", DARI_SHEET_LAIN, PERSEN)
    tulis(ringkasan, f"E{baris}", f"=IF(Proyeksi!B{awal + 11}=0,0,(Proyeksi!B{awal + 10}+Asumsi!$B$8)/(Asumsi!$B$29*Proyeksi!B{awal + 11}))", DARI_SHEET_LAIN, PERSEN)
tulis(ringkasan, "A8", "Kalau kolom B lebih besar dari kolom C, laba di awal terlihat bagus karena sebagian pinjaman macet baru muncul setelah tahun ke-5.", CATATAN)

baris_kepala(ringkasan, 11, ["Laba per 100 dolar plafon, menurut kelas yang disetujui", "Normal", "Memburuk", "Krisis", "Porsi pengajuan yang disetujui"])
ringkasan.row_dimensions[11].height = 44
for nomor, (nama, baris_akhir) in enumerate([("Semua kelas (A sampai E)", 16), ("Tanpa E", 15), ("Tanpa D dan E", 14), ("Hanya A dan B", 13), ("Hanya A", 12)]):
    baris = 12 + nomor
    tulis(ringkasan, f"A{baris}", nama, TEBAL)
    porsi = f"Asumsi!$B$12:$B${baris_akhir}"
    for kolom, kolom_bank, kolom_macet in [("B", "G", "J"), ("C", "H", "K"), ("D", "I", "L")]:
        rugi = f"SUMPRODUCT({porsi},Asumsi!{kolom_bank}$12:{kolom_bank}${baris_akhir})/SUM({porsi})"
        macet = f"SUMPRODUCT({porsi},Asumsi!{kolom_macet}$12:{kolom_macet}${baris_akhir})/SUM({porsi})"
        tulis(ringkasan, f"{kolom}{baris}", f"=100*(Asumsi!$B$7*Asumsi!$B$29*(1-Asumsi!$B$9*{macet})-Asumsi!$B$8-{rugi})", DARI_SHEET_LAIN, UANG)
    tulis(ringkasan, f"E{baris}", f"=SUM(Asumsi!$B$12:$B${baris_akhir})", DARI_SHEET_LAIN, PERSEN)
tulis(ringkasan, "A17", "Tabel ini tidak terpengaruh pilihan 1/0 di sheet Asumsi. Porsi dihitung dari nilai plafon, bukan jumlah peminjam.", CATATAN)
merah = CellIsRule(operator="lessThan", formula=["0"], font=Font(color="C00000"))
ringkasan.conditional_formatting.add("B5:C7", merah)
ringkasan.conditional_formatting.add("B12:D16", merah)

grafik_batang = BarChart()
grafik_batang.title = "Laba per 100 dolar plafon"
grafik_batang.add_data(Reference(ringkasan, min_col=2, max_col=4, min_row=11, max_row=16), titles_from_data=True)
grafik_batang.set_categories(Reference(ringkasan, min_col=1, min_row=12, max_row=16))
grafik_garis = LineChart()
grafik_garis.title = "Laba kumulatif 5 tahun (juta dolar)"
for skenario in SKENARIO:
    grafik_garis.add_data(Reference(proyeksi, min_col=1, max_col=6, min_row=posisi[skenario] + 7), from_rows=True, titles_from_data=True)
grafik_garis.set_categories(Reference(proyeksi, min_col=2, max_col=6, min_row=4))
for seri, skenario, warna in zip(grafik_garis.series, SKENARIO, ["2F6690", "D97B29", "9E2A2B"]):
    seri.tx = SeriesLabel(v=skenario)
    seri.graphicalProperties.line.solidFill = warna
    seri.smooth = False
for seri, warna in zip(grafik_batang.series, ["2F6690", "D97B29", "9E2A2B"]):
    seri.graphicalProperties.solidFill = warna
    seri.invertIfNegative = False
for grafik, alamat in [(grafik_batang, "A20"), (grafik_garis, "C20")]:
    grafik.height, grafik.width = 8.5, 13
    grafik.roundedCorners = False
    grafik.legend.position = "b"
    grafik.legend.overlay = False
    grafik.title.overlay = False
    grafik.x_axis.delete = False
    grafik.y_axis.delete = False
    grafik.x_axis.tickLblPos = "low"
    grafik.y_axis.number_format = "#,##0"
    ringkasan.add_chart(grafik, alamat)

for sheet, lebar in [(ringkasan, [50, 21, 24, 22, 24]), (asumsi, [38, 18, 26] + [16] * 9), (proyeksi, [50, 13, 13, 13, 13, 13, 16])]:
    for nomor, nilai in enumerate(lebar):
        sheet.column_dimensions["ABCDEFGHIJKL"[nomor]].width = nilai
    sheet.sheet_view.showGridLines = False
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToHeight = 1
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
proyeksi.freeze_panes = "B4"
tujuan = FOLDER_UTAMA / "hasil" / "model_keuangan_kredit.xlsx"
buku.save(tujuan)
print("  tersimpan:", tujuan.name)
