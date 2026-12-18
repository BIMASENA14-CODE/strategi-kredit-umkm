-- Pinjaman macet harus punya tanggal macet.
select * from {{ ref('fct_pinjaman') }} where macet = 1 and tanggal_macet is null
