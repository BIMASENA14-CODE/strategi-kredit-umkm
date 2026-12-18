-- Tanggal macet tidak boleh sebelum tanggal cair. Sifatnya peringatan karena berasal dari data mentah.
{{ config(severity='warn') }}
select * from {{ ref('fct_pinjaman') }} where tanggal_macet < tanggal_cair
