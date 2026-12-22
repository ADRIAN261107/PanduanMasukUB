
import requests
import json
import re
import math
from datetime import date
from bs4 import BeautifulSoup
from urllib.parse import urljoin

BASE_URL = "https://selma.ub.ac.id/ukt/"
OUTPUT_FILE = "ukt-data.js"
LOG_FILE = "ukt-update-log.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; PanduanMasukUB/2.0)"
}

ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII"]


def get_soup(url):
    response = requests.get(
        url,
        headers=HEADERS,
        timeout=40
    )
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def clean_text(text):
    return re.sub(r"\s+", " ", text).strip()


def normalize(text):
    return re.sub(
        r"[^a-z0-9]",
        "",
        clean_text(text).lower()
    )


def money_value(text):
    text = clean_text(text)

    # Nominal harus mengandung angka.
    if not re.search(r"\d", text):
        return None

    digits = re.sub(r"[^0-9]", "", text)

    return int(digits) if digits else None


def detect_degree(text):
    text = text.upper()

    if re.search(r"\bD\s*III\b|\bD3\b", text):
        return "D3"

    if re.search(r"\bD\s*IV\b|\bD4\b", text):
        return "D4"

    if re.search(r"\bS1\b", text):
        return "S1"

    return None


def get_program_links():
    soup = get_soup(BASE_URL)
    links = {}

    for anchor in soup.find_all("a", href=True):

        url = urljoin(BASE_URL, anchor["href"])

        if "uang-kuliah-tunggal-ukt" not in url:
            continue

        name = clean_text(anchor.get_text(" ", strip=True))

        if not name:
            continue

        # Ambil informasi jenjang dari baris daftar prodi.
        parent_row = anchor.find_parent("tr")

        row_text = (
            clean_text(parent_row.get_text(" ", strip=True))
            if parent_row
            else name
        )

        degree = detect_degree(row_text)

        # Hanya D3, D4, dan S1 yang diproses.
        if degree is None:
            degree = "S1"

        links[url] = {
            "name": name,
            "jenjang": degree
        }

    return links


def get_faculty(title):
    match = re.search(
        r"(Fakultas\s+.+)$",
        title,
        re.IGNORECASE
    )

    if match:
        return clean_text(match.group(1))

    return "Tidak tercantum"


def extract_program_rows(soup, link_info, url):
    heading = soup.find("h1")

    title = (
        clean_text(heading.get_text(" ", strip=True))
        if heading
        else link_info["name"]
    )

    faculty = get_faculty(title)
    degree = link_info["jenjang"]

    results = []

    for table in soup.find_all("table"):

        table_rows = table.find_all("tr")

        if not table_rows:
            continue

        # Cari baris header kelompok UKT.
        header_index = None

        for index, row in enumerate(table_rows):
            header = clean_text(
                row.get_text(" ", strip=True)
            ).upper()

            if "KELOMPOK" in header:
                header_index = index
                break

        if header_index is None:
            continue

        # Baca seluruh baris setelah header.
        for row in table_rows[header_index + 1:]:

            cells = [
                clean_text(cell.get_text(" ", strip=True))
                for cell in row.find_all(["td", "th"])
            ]

            if len(cells) < 8:
                continue

            # Temukan seluruh sel yang berisi nominal.
            numeric_cells = []

            for index, cell in enumerate(cells):
                amount = money_value(cell)

                if amount is not None:
                    numeric_cells.append((index, amount))

            # Ambil delapan nominal UKT terakhir.
            if len(numeric_cells) < 8:
                continue

            last_eight = numeric_cells[-8:]

            amounts = [
                amount for index, amount in last_eight
            ]

            first_amount_index = last_eight[0][0]

            # Nama prodi berada sebelum kolom nominal.
            name_candidates = [
                cell for cell in cells[:first_amount_index]
                if cell and not money_value(cell)
            ]

            prodi = (
                name_candidates[-1]
                if name_candidates
                else link_info["name"]
            )

            if len(amounts) != 8:
                continue

            results.append({
                "prodi": prodi,
                "fakultas": faculty,
                "jenjang": degree,
                "kelompok": amounts,
                "sumber": url
            })

    return results


def main():

    print("Mengakses halaman utama SELMA UB...")

    links = get_program_links()

    print("Jumlah halaman detail ditemukan:", len(links))

    if not links:
        raise RuntimeError(
            "Tidak ada tautan detail UKT ditemukan."
        )

    hasil = []
    gagal = []

    # Kunjungi setiap halaman detail.
    for number, (url, info) in enumerate(links.items(), start=1):

        try:
            print(
                f"[{number}/{len(links)}] Membaca: {info['name']}"
            )

            soup = get_soup(url)

            programs = extract_program_rows(
                soup,
                info,
                url
            )

            if not programs:
                raise ValueError(
                    "Tabel UKT delapan kelompok tidak ditemukan."
                )

            hasil.extend(programs)

            print(
                "  BERHASIL:",
                len(programs),
                "program studi"
            )

        except Exception as error:

            gagal.append({
                "nama": info["name"],
                "jenjang": info["jenjang"],
                "url": url,
                "error": str(error)
            })

            print("  GAGAL:", error)

    # Hilangkan data duplikat.
    unique = {}

    for item in hasil:

        key = (
            normalize(item["prodi"]),
            normalize(item["fakultas"]),
            item["jenjang"]
        )

        unique[key] = item

    hasil = list(unique.values())

    hasil.sort(
        key=lambda item: (
            item["fakultas"].lower(),
            item["prodi"].lower()
        )
    )

    # Hitung hasil berdasarkan jenjang.
    jumlah_jenjang = {
        "D3": sum(1 for x in hasil if x["jenjang"] == "D3"),
        "D4": sum(1 for x in hasil if x["jenjang"] == "D4"),
        "S1": sum(1 for x in hasil if x["jenjang"] == "S1")
    }

    print("\n========== RINGKASAN ==========")
    print("Halaman ditemukan:", len(links))
    print("Prodi berhasil:", len(hasil))
    print("Prodi D3:", jumlah_jenjang["D3"])
    print("Prodi D4:", jumlah_jenjang["D4"])
    print("Prodi S1:", jumlah_jenjang["S1"])
    print("Halaman gagal:", len(gagal))

    # Validasi sebelum dataset lama ditimpa.
    minimum = max(1, math.ceil(len(links) * 0.8))

    log = {
        "tanggal": date.today().isoformat(),
        "jumlah_halaman": len(links),
        "jumlah_prodi": len(hasil),
        "jumlah_jenjang": jumlah_jenjang,
        "halaman_gagal": gagal,
        "status": "BERHASIL"
    }

    if len(hasil) < minimum:

        log["status"] = "GAGAL_VALIDASI"

        with open(LOG_FILE, "w", encoding="utf-8") as file:
            json.dump(
                log,
                file,
                ensure_ascii=False,
                indent=2
            )

        raise RuntimeError(
            f"Hanya {len(hasil)} prodi berhasil dibaca. "
            f"Minimal yang diharapkan {minimum}. "
            "Dataset lama tidak ditimpa."
        )

    metadata = {
        "source": BASE_URL,
        "year": "Mahasiswa baru 2026",
        "regulation": "Peraturan Rektor UB Nomor 118 Tahun 2025",
        "updatedAt": date.today().isoformat(),
        "method": "Pengambilan otomatis halaman detail SELMA UB"
    }

    # Buat dataset JavaScript.
    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:

        file.write("// Dataset UKT SELMA UB\n\n")

        file.write(
            "const uktMetaData = "
            + json.dumps(metadata, ensure_ascii=False, indent=2)
            + ";\n\n"
        )

        file.write(
            "const uktData = "
            + json.dumps(hasil, ensure_ascii=False, indent=2)
            + ";\n"
        )

    with open(LOG_FILE, "w", encoding="utf-8") as file:
        json.dump(
            log,
            file,
            ensure_ascii=False,
            indent=2
        )

    print("\nDataset UKT berhasil diperbarui.")


if __name__ == "__main__":
    main()
