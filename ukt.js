(() => {
  const search = document.getElementById('searchUKT');
  const faculty = document.getElementById('filterFakultas');
  const degree = document.getElementById('filterJenjang');
  const rows = document.getElementById('uktRows');
  const meta = document.getElementById('uktMeta');
  const date = document.getElementById('uktSourceDate');
  if (!Array.isArray(uktData)) {
    rows.innerHTML = '<tr><td colspan="5">Dataset UKT tidak berhasil dimuat. Periksa file ukt-data.js.</td></tr>';
    meta.textContent = 'Dataset tidak tersedia.';
    return;
  }
  const money = n => new Intl.NumberFormat('id-ID',{style:'currency',currency:'IDR',maximumFractionDigits:0}).format(n);
  [...new Set(uktData.map(x => x.fakultas).filter(Boolean))].sort().forEach(name => {
    const option = document.createElement('option'); option.value = name; option.textContent = name; faculty.appendChild(option);
  });
  function render() {
    const term = search.value.trim().toLocaleLowerCase('id-ID');
    const selectedFaculty = faculty.value;
    const selectedDegree = degree.value;
    const filtered = uktData.filter(item =>
      item.prodi.toLocaleLowerCase('id-ID').includes(term) &&
      (!selectedFaculty || item.fakultas === selectedFaculty) &&
      (!selectedDegree || item.jenjang === selectedDegree)
    );
    rows.replaceChildren();
    let count = 0;
    filtered.forEach(item => {
      (item.kelompok || []).forEach((amount, i) => {
        if (amount === null || amount === undefined) return;
        const tr = document.createElement('tr');
        const values = [item.prodi, item.fakultas, item.jenjang || '—', `Kelompok ${['I','II','III','IV','V','VI','VII','VIII'][i]}`, money(amount)];
        values.forEach(value => { const td = document.createElement('td'); td.textContent = value; tr.appendChild(td); });
        rows.appendChild(tr); count++;
      });
    });
    if (!count) {
      const tr = document.createElement('tr'); const td = document.createElement('td'); td.colSpan = 5;
      td.textContent = uktData.length ? 'Program studi tidak ditemukan.' : 'Dataset belum lengkap. Jalankan update_ukt.py untuk mengambil daftar UKT dari SELMA UB.';
      tr.appendChild(td); rows.appendChild(tr);
    }
    meta.textContent = `Menampilkan ${filtered.length} program studi (${count} kelompok UKT). Tahun sumber: ${uktMetaData.year}.`;
  }
  search.addEventListener('input', render); faculty.addEventListener('change', render); degree.addEventListener('change', render);
  date.textContent = `Terakhir diperbarui: ${uktMetaData.updatedAt}. Dasar tarif: ${uktMetaData.regulation}.`;
  render();
})();
