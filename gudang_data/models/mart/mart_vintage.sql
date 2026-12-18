-- Berapa persen pinjaman tiap tahun yang sudah macet pada bulan ke-6, 12, 18, dan seterusnya.
with bulan as (
    select unnest(generate_series(6, 72, 6)) as umur_bulan
)
select
    f.tahun_fiskal,
    b.umur_bulan,
    count(*)                                                                       as jumlah_pinjaman,
    avg(case when f.bulan_sampai_macet <= b.umur_bulan then 1.0 else 0.0 end)      as porsi_macet
from {{ ref('fct_pinjaman') }} f
cross join bulan b
-- hanya umur yang sudah terlewati semua pinjaman di tahun itu (data berakhir pertengahan 2014)
where make_date(f.tahun_fiskal, 9, 30) + to_months(b.umur_bulan::integer) <= date '2014-06-30'
group by all
