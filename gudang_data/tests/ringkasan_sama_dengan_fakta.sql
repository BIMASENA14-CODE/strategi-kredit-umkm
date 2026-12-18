-- Jumlah baris di ringkasan harus sama dengan tabel fakta.
select 1 where (select sum(jumlah_pinjaman) from {{ ref('mart_portofolio') }}) <> (select count(*) from {{ ref('fct_pinjaman') }})
