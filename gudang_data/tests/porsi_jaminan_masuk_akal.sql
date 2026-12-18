-- Jaminan tidak boleh lebih besar dari plafon.
select * from {{ ref('fct_pinjaman') }} where porsi_jaminan < 0 or porsi_jaminan > 1
