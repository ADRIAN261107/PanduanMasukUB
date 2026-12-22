const q = document.getElementById('q');
const path = document.getElementById('path');
const rows = document.getElementById('rows');
const count = document.getElementById('count');

function render() {
  const term = q.value.trim().toLocaleLowerCase('id');
  const data = quotaData.filter((item) =>
    item[0].toLocaleLowerCase('id').includes(term) ||
    item[1].toLocaleLowerCase('id').includes(term)
  );

  rows.innerHTML = data.map((item) => `
    <tr>
      <td>${item[0]}</td>
      <td>${item[1]}</td>
      <td>${item[3] ?? '—'}</td>
      <td>${item[4] ?? '—'}</td>
      <td>${item[5] ?? '—'}</td>
    </tr>
  `).join('');

  count.textContent = `Menampilkan ${data.length} dari ${quotaData.length} program studi.` +
    (path.value === 'all'
      ? ' Pilih kolom sesuai jalur yang ingin dibandingkan.'
      : ` Fokus: ${path.options[path.selectedIndex].text}.`);
}

q.addEventListener('input', render);
path.addEventListener('change', () => {
  document.querySelectorAll('thead th').forEach((th, index) => {
    const visible = path.value === 'all' || index < 2 ||
      (path.value === 'snbp' && index === 2) ||
      (path.value === 'snbt' && index === 3) ||
      (path.value === 'smub' && index === 4);
    th.style.opacity = visible ? '1' : '.35';
  });
  render();
});

render();
