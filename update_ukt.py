
import requests
import json
import re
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
    response = requests.get(url, headers=HEADERS, timeout=40)
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def normalize(text):
    text = re.sub(r"^program studi\s+", "", text.strip(), flags=re.I)
    return re.sub(r"[^a-z0-9]", "", text.lower())


def degree_from_text(text):
    text = text.upper()

    if re.search(r"D\s*III|D3", text):
        return "D3"
    if re.search(r"D\s*IV|D4", text):
        return "D4"
    if re.search(r"\bS1\b", text):
        return "S1"

    return None


def money_value(value):
    digits = re.sub(r"[^0-9]", "", value)
    return int(digits) if digits else None


def get_program_links():
    soup = get_soup(BASE_URL)
    links = {}

    for anchor in soup.find_all("a", href=True):
        url = urljoin(BASE_URL, anchor["href"])
        name = anchor.get_text(" ", strip=True)

        if "uang-kuliah-tunggal-ukt" not in url:
            continue

        if not name:
            continue

        row = anchor.find_parent("tr")
        row_text = row.get_text(" ", strip=True) if row else name
        degree = degree_from_text(row_text)

        if url not in links:
            links[url] = []

        links[url].append({
            "name": name,
            "degree": degree
        })

    return links


def get_faculty(title):
    match = re.search(
        r"(Fakultas\s+.+)$",
        title,
        re.IGNORECASE
    )

    if match:
        return re.split(r"\s+[–—-]\s+", match.group(1))[0].strip()

    return "Tidak tercantum"


def get_degree(prodi, title, source_items):
    normalized_prodi = normalize(prodi)

    for item in source_items:
        normalized_name = normalize(item["name"])

        if (
            normalized_prodi == normalized_name
            or normalized_prodi in normalized_name
            or normalized_name in normalized_prodi
        ):
            if item["degree"]:
                return item["degree"]

    degree = degree_from_text(title)

    return degree or "S1"


def scrape_programs(url, source_items):
    soup = get_soup(url)

    heading = soup.find("h1")
    title = heading.get_text(" ", strip=True) if heading else ""

    faculty = get_faculty(title)
    results = []

    for table in soup.find_all("table"):
        rows = table.find_all("tr")

        if not rows:
            continue

        header_index = None

        for index, row in enumerate(rows):
            header = row.get_text(" ", strip=True).upper()

            if "KELOMPOK" in header:
                header_index = index
                break

        if header_index is None:
            continue

        for row in rows[header_index + 1:]:
            cells = [
                cell.get_text(" ", strip=True)
                for cell in row.find_all(["td", "th"])
            ]

            # Delapan kelompok UKT dan satu kolom program studi.
            if len(cells) < 9:
                continue

            prodi = cells[-9]
            amounts = [
                money_value(value)
                for value in cells[-8:]
            ]

            if not prodi or len(amounts) != 8:
                continue

            if any(value is None for value in amounts):
                continue

            results.append({
                "prodi": prodi,
                "fakultas": faculty,
                "jenjang": get_degree(prodi, title, source_items),
                "kelompok": amounts,
                "sumber": url
            })

    return results


def main():
    links = get_program_links()

    expected_count = sum(len(items) for items in links.values())

    print("Jumlah halaman detail:", len(links))
    print("Jumlah tautan program studi:", expected_count)

    hasil = []
    gagal = []

    for url, source_items in links.items():
        try:
            programs = scrape_programs(url, source_items)

            if not programs:
                raise ValueError("Tidak ada baris UKT yang berhasil dibaca")

            hasil.extend(programs)

            print(
                "BERHASIL:",
                len(programs),
                "program studi dari",
                url
            )

        except Exception as error:
            gagal.append({
                "url": url,
                "error": str(error)
            })

            print("GAGAL:", url, error)

    # Hilangkan data ganda.
    unique = {}

    for item in hasil:
        key = (
            normalize(item["prodi"]),
            normalize(item["fakultas"]),
            item["jenjang"]
        )
        unique[key] = item

    hasil = list(unique.values())
    hasil.sort(key=lambda x: (
        x["fakultas"].lower(),
        x["prodi"].lower()
    ))

    print("\nRINGKASAN")
    print("Tautan program studi:", expected_count)
    print("Program studi terbaca:", len(hasil))
    print("Halaman gagal:", len(gagal))

    # Jangan menimpa dataset lama jika hasil terlalu sedikit.
    minimum = max(1, int(expected_count * 0.8))

    if len(hasil) < minimum:
        with open(LOG_FILE, "w", encoding="utf-8") as file:
            json.dump({
                "jumlah_tautan": expected_count,
                "berhasil": len(hasil),
                "gagal": gagal,
                "status": "GAGAL_VALIDASI"
            }, file, ensure_ascii=False, indent=2)

        raise RuntimeError(
            f"Data hanya {len(hasil)} program studi. "
            f"Minimal yang diharapkan: {minimum}. "
            "Dataset lama tidak ditimpa."
        )

    metadata = {
        "source": BASE_URL,
        "year": "2026",
        "regulation": "Peraturan Rektor UB Nomor 118 Tahun 2025",
        "updatedAt": date.today().isoformat(),
        "method": "Otomatis dari halaman detail SELMA UB"
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        file.write("// Dataset UKT SELMA UB\n")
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
        json.dump({
            "jumlah_tautan": expected_count,
            "berhasil": len(hasil),
            "gagal": gagal,
            "status": "BERHASIL"
        }, file, ensure_ascii=False, indent=2)

    print("\nDataset UKT berhasil dibuat.")


if __name__ == "__main__":
    main()
