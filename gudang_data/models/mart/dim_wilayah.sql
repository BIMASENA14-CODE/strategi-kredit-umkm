select negara_bagian, wilayah, md5(negara_bagian) as id_wilayah from {{ ref('wilayah') }}
union all
select 'Lainnya', 'Lainnya', md5('Lainnya')
