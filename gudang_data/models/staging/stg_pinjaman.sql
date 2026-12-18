-- Membersihkan tipe data. Belum ada baris yang dibuang di sini.
with sumber as (
    select * from {{ source('mentah', 'pinjaman') }}
)
select
    LoanNr_ChkDgt                                                        as id_pinjaman,
    try_cast(left(ApprovalFY, 4) as integer)                             as tahun_fiskal,
    try_strptime(ApprovalDate, '%d-%b-%y')::date                         as tanggal_setuju,
    try_strptime(DisbursementDate, '%d-%b-%y')::date                     as tanggal_cair,
    try_strptime(ChgOffDate, '%d-%b-%y')::date                           as tanggal_macet,
    case MIS_Status when 'CHGOFF' then 1 when 'P I F' then 0 end         as macet,
    try_cast(regexp_replace(GrAppv, '[$, ]', '', 'g') as double)         as plafon,
    try_cast(regexp_replace(SBA_Appv, '[$, ]', '', 'g') as double)       as nilai_jaminan,
    try_cast(regexp_replace(ChgOffPrinGr, '[$, ]', '', 'g') as double)   as pokok_macet,
    try_cast(Term as integer)                                            as tenor_tercatat,
    try_cast(NoEmp as integer)                                           as jumlah_karyawan,
    case NewExist when '1' then 'Usaha lama' when '2' then 'Usaha baru' else 'Tidak tercatat' end as status_usaha,
    case when FranchiseCode in ('0', '1') then 'Bukan waralaba' else 'Waralaba' end as waralaba,
    case UrbanRural when '1' then 'Kota' when '2' then 'Desa' else 'Tidak tercatat' end as lokasi,
    case RevLineCr when 'Y' then 'Bergulir' when 'N' then 'Sekali cair' else 'Tidak tercatat' end as jenis_kredit,
    case when LowDoc = 'Y' then 'Ya' else 'Tidak' end                    as dokumen_ringkas,
    case when State = BankState then 'Satu wilayah' else 'Luar wilayah' end as jarak_bank,
    try_cast(left(NAICS, 2) as integer)                                  as kode_sektor,
    State                                                                as negara_bagian
from sumber
