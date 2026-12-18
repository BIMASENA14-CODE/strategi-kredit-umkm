-- Satu baris = satu pinjaman yang sudah selesai (lunas atau macet), tahun fiskal 1995-2010.
--
-- Pinjaman dengan jaminan 100% dibuang. Dari sekitar 22 ribu pinjaman seperti ini di 2002-2008,
-- tidak satu pun tercatat macet. Isinya pinjaman lewat CDC, program yang berbeda.
--
-- tenor_tercatat TIDAK dibawa ke sini karena nilainya berubah setelah pinjaman macet.
-- Buktinya ada di src/03_cek_kebocoran.py.
with pinjaman as (
    select * from {{ ref('stg_pinjaman') }}
    where macet is not null
      and tahun_fiskal between 1995 and 2010
      and plafon > 0
      and nilai_jaminan / plafon <= 0.99
      and tanggal_cair is not null                          -- 1.687 pinjaman tanpa tanggal cair
      and not (macet = 1 and tanggal_macet is null)         -- 23 pinjaman macet tanpa tanggal macet
)
select
    p.id_pinjaman,
    p.tahun_fiskal,
    p.tanggal_setuju,
    p.tanggal_cair,
    p.tanggal_macet,
    coalesce(s.id_sektor, md5('Tidak tercatat'))                  as id_sektor,
    coalesce(w.id_wilayah, md5('Lainnya'))                        as id_wilayah,
    p.plafon,
    p.nilai_jaminan / p.plafon                                    as porsi_jaminan,
    p.jumlah_karyawan,
    p.status_usaha,
    p.waralaba,
    p.lokasi,
    p.jenis_kredit,
    p.dokumen_ringkas,
    p.jarak_bank,
    p.macet,
    case when p.macet = 1 then date_diff('month', p.tanggal_cair, p.tanggal_macet) end as bulan_sampai_macet,
    case when p.macet = 1 and date_diff('month', p.tanggal_cair, p.tanggal_macet) <= 36 then 1 else 0 end as macet_36_bulan,
    case when p.macet = 1 then coalesce(p.pokok_macet, 0) else 0 end as pokok_macet
from pinjaman p
left join {{ ref('nama_sektor') }} n on n.kode_sektor = p.kode_sektor
left join {{ ref('dim_sektor') }} s on s.sektor = n.sektor
left join {{ ref('dim_wilayah') }} w on w.negara_bagian = p.negara_bagian
