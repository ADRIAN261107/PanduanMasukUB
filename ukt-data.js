/* Dataset lokal UKT dari SELMA UB.
 * Data seed Kedokteran telah diverifikasi pada halaman detail SELMA.
 * Jalankan python update_ukt.py untuk mengambil/memperbarui semua prodi.
 */
const uktMetaData = {
  source: "https://selma.ub.ac.id/ukt/",
  year: "Mahasiswa baru 2026",
  regulation: "Peraturan Rektor UB Nomor 118 Tahun 2025",
  updatedAt: "2026-12-22",
  method: "seed-terverifikasi; jalankan update_ukt.py untuk sinkronisasi semua program studi"
};
const uktData = [
  {
    prodi: "Kedokteran",
    fakultas: "Fakultas Kedokteran",
    jenjang: "S1",
    kelompok: [500000,1000000,8870000,19160000,20305000,23450000,23800000,24000000],
    sumber: "https://selma.ub.ac.id/uang-kuliah-tunggal-ukt-prodi-kedokteran-fakultas-kedokteran/"
  }
];
