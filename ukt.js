
(() => {
  const search = document.getElementById('searchUKT');
  const faculty = document.getElementById('filterFakultas');
  const degree = document.getElementById('filterJenjang');
  const rows = document.getElementById('uktRows');
  const meta = document.getElementById('uktMeta');
  const date = document.getElementById('uktSourceDate');

  if (
    typeof uktData === 'undefined' ||
    !Array.isArray(uktData)
  ) {
    rows.innerHTML =
      '<tr><td colspan="5">Dataset UKT tidak berhasil dimuat. Periksa ukt-data.js.</td></tr>';

    meta.textContent = 'Dataset tidak tersedia.';
    return;
  }

  const metadata = typeof uktMetaData !== 'undefined'
    ? uktMetaData
    : {
        year: 'Tidak diketahui',
        updatedAt: 'Tidak diketahui',
        regulation: 'Periksa sumber resmi SELMA UB'
      };

  const money = amount =>
    new Intl.NumberFormat('id-ID', {
      style: 'currency',
      currency: 'IDR',
      maximumFractionDigits: 0
    }).format(amount);

  const roman = [
    'I', 'II', 'III', 'IV',
    'V', 'VI', 'VII', 'VIII'
  ];

  // Isi pilihan fakultas secara otomatis.
 const faculties = [
  ...new Set(
    uktData
      .map(item => item.fakultas)
      .filter(name => name && name !== 'Tidak tercantum')
  )
].sort((a, b) => a.localeCompare(b, 'id'));

faculty.replaceChildren(
  new Option('Semua Fakultas', '')
);

faculties.forEach(name => {
  faculty.add(new Option(name, name));
});

  // Isi pilihan jenjang secara otomatis.
  const degrees = [
    ...new Set(
      uktData
        .map(item => item.jenjang)
        .filter(Boolean)
    )
  ].sort();

  degree.replaceChildren(
    new Option('Semua Jenjang', '')
  );

  degrees.forEach(name => {
    degree.add(new Option(name, name));
  });

  function render() {
    const term = search.value
      .trim()
      .toLocaleLowerCase('id-ID');

    const selectedFaculty = faculty.value;
    const selectedDegree = degree.value;

    const filtered = uktData.filter(item => {
      const name = (item.prodi || '')
        .toLocaleLowerCase('id-ID');

      return (
        name.includes(term) &&
        (!selectedFaculty ||
          item.fakultas === selectedFaculty) &&
        (!selectedDegree ||
          item.jenjang === selectedDegree)
      );
    });

    rows.replaceChildren();

    let count = 0;

    filtered.forEach(item => {
      (item.kelompok || []).forEach((amount, index) => {
        if (
          amount === null ||
          amount === undefined ||
          !Number.isFinite(Number(amount))
        ) return;

        const tr = document.createElement('tr');

        const values = [
          item.prodi,
          item.fakultas || '—',
          item.jenjang || '—',
          `Kelompok ${roman[index] || index + 1}`,
          money(Number(amount))
        ];

        values.forEach(value => {
          const td = document.createElement('td');
          td.textContent = value;
          tr.appendChild(td);
        });

        rows.appendChild(tr);
        count++;
      });
    });

    if (count === 0) {
      const tr = document.createElement('tr');
      const td = document.createElement('td');

      td.colSpan = 5;
      td.textContent = uktData.length
        ? 'Program studi tidak ditemukan.'
        : 'Dataset UKT belum tersedia.';

      tr.appendChild(td);
      rows.appendChild(tr);
    }

    meta.textContent =
      `Menampilkan ${filtered.length} program studi ` +
      `(${count} kelompok UKT). Tahun sumber: ${metadata.year}.`;
  }

  search.addEventListener('input', render);
  faculty.addEventListener('change', render);
  degree.addEventListener('change', render);

  date.textContent =
    `Terakhir diperbarui: ${metadata.updatedAt}. ` +
    `Dasar tarif: ${metadata.regulation}.`;

  render();
})();
