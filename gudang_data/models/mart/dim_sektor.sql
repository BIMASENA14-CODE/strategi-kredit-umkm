select distinct sektor, md5(sektor) as id_sektor from {{ ref('nama_sektor') }}
union all
select 'Tidak tercatat', md5('Tidak tercatat')
