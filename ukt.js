(() => {
  "use strict";

  const byId = (id) => document.getElementById(id);
  const searchInput = byId("searchUKT");
  const facultySelect = byId("filterFakultas");
  const degreeSelect = byId("filterJenjang");
  const groupSelect = byId("filterKelompok");
  const rowsContainer = byId("uktRows");
  const metaElement = byId("uktMeta");
  const sourceDateElement = byId("uktSourceDate");

  if (!Array.isArray(window.uktData) || !rowsContainer) {
    console.error("Data UKT tidak ditemukan. Pastikan ukt-data.js dimuat sebelum ukt.js dan elemen #uktRows tersedia.");
    if (metaElement) metaElement.textContent = "Data UKT belum dapat dimuat.";
    return;
  }

  const data = window.uktData;
  const formatRupiah = (value) => {
    if (value === null || value === undefined || value === "") return "Belum tersedia";
    return new Intl.NumberFormat("id-ID", {
      style: "currency", currency: "IDR", maximumFractionDigits: 0
    }).format(value);
  };

  const normalize = (value) => String(value ?? "").toLocaleLowerCase("id-ID").trim();

  function addOptions(select, values, firstLabel) {
    if (!select) return;
    const current = select.value;
    select.replaceChildren();
    const first = document.createElement("option");
    first.value = "";
    first.textContent = firstLabel;
    select.appendChild(first);

    [...new Set(values)].sort((a, b) => a.localeCompare(b, "id")).forEach((value) => {
      const option = document.createElement("option");
      option.value = value;
      option.textContent = value;
      select.appendChild(option);
    });
    if ([...select.options].some((option) => option.value === current)) select.value = current;
  }

  addOptions(facultySelect, data.map(item => item.fakultas), "Semua Fakultas");
  addOptions(degreeSelect, data.map(item => item.jenjang), "Semua Jenjang");

  if (groupSelect) {
    const selected = groupSelect.value;
    groupSelect.replaceChildren();
    const all = document.createElement("option");
    all.value = "";
    all.textContent = "Pilih Kelompok UKT";
    groupSelect.appendChild(all);
    for (let i = 1; i <= 8; i++) {
      const option = document.createElement("option");
      option.value = String(i - 1);
      option.textContent = `Kelompok ${i}`;
      groupSelect.appendChild(option);
    }
    groupSelect.value = selected || "0";
  }

  function createCell(text) {
    const cell = document.createElement("td");
    cell.textContent = text;
    return cell;
  }

  function render() {
    const query = normalize(searchInput?.value);
    const faculty = facultySelect?.value || "";
    const degree = degreeSelect?.value || "";
    const groupIndex = groupSelect ? Number(groupSelect.value || 0) : 0;

    const filtered = data.filter(item => {
      const searchable = normalize(`${item.prodi} ${item.fakultas} ${item.jenjang}`);
      return (!query || searchable.includes(query))
        && (!faculty || item.fakultas === faculty)
        && (!degree || item.jenjang === degree);
    }).sort((a, b) => a.prodi.localeCompare(b.prodi, "id"));

    rowsContainer.replaceChildren();

    if (!filtered.length) {
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 5;
      td.textContent = "Program studi tidak ditemukan.";
      td.className = "ukt-empty";
      tr.appendChild(td);
      rowsContainer.appendChild(tr);
    } else {
      filtered.forEach(item => {
        const tr = document.createElement("tr");

        const prodiCell = document.createElement("td");
        const link = document.createElement("a");
        link.href = item.sumber;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = item.prodi;
        link.className = "ukt-prodi-link";
        prodiCell.appendChild(link);
        tr.appendChild(prodiCell);

        tr.appendChild(createCell(item.fakultas));
        tr.appendChild(createCell(item.jenjang));

        const groupCell = createCell(`Kelompok ${groupIndex + 1}`);
        tr.appendChild(groupCell);

        const amount = Array.isArray(item.kelompok) ? item.kelompok[groupIndex] : null;
        const amountCell = createCell(formatRupiah(amount));
        amountCell.className = amount == null ? "ukt-unavailable" : "ukt-amount";
        tr.appendChild(amountCell);

        rowsContainer.appendChild(tr);
      });
    }

    if (metaElement) {
      metaElement.textContent = `${filtered.length} dari ${data.length} program studi ditampilkan`;
    }
  }

  [searchInput, facultySelect, degreeSelect, groupSelect].forEach(element => {
    if (element) element.addEventListener("input", render);
    if (element && element.tagName === "SELECT") element.addEventListener("change", render);
  });

  if (sourceDateElement && window.uktMetaData) {
    sourceDateElement.textContent =
      `Data ${window.uktMetaData.year || ""} · Diperbarui ${window.uktMetaData.updatedAt || "-"}`;
  }

  render();
})();
