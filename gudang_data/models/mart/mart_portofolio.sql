-- Ringkasan untuk dashboard.
select
    f.tahun_fiskal, s.sektor, w.wilayah, f.jenis_kredit, f.status_usaha,
    count(*)              as jumlah_pinjaman,
    sum(f.plafon)         as plafon,
    sum(f.macet)          as jumlah_macet,
    sum(f.pokok_macet)    as pokok_macet,
    sum(f.pokok_macet * (1 - f.porsi_jaminan)) as rugi_ditanggung_bank
from {{ ref('fct_pinjaman') }} f
join {{ ref('dim_sektor') }} s using (id_sektor)
join {{ ref('dim_wilayah') }} w using (id_wilayah)
group by all
