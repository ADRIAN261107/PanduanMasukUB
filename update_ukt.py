
import requests
import json
import re
import os
from bs4 import BeautifulSoup
from urllib.parse import urljoin

BASE_URL = "https://selma.ub.ac.id/ukt/"
OUTPUT_FILE = "ukt-data.js"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; PanduanMasukUB/1.0)"
}

def get_soup(url):
    response = requests.get(
        url, headers=HEADERS, timeout=30
    )
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def money_value(value):
    digits = re.sub(r"[^0-9]", "", value)
    return int(digits) if digits else None


def get_program_links():
    soup = get_soup(BASE_URL)
    links = {}

    for a in soup.find_all("a", href=True):
        href = urljoin(BASE_URL, a["href"])
        name = a.get_text(" ", strip=True)

        if "uang-kuliah-tunggal-ukt" not in href:
            continue

        if not name:
            continue

        links[href] = name

    return links


def get_faculty(title):
    match = re.search(
        r"Fakultas\s+(.+)$", title, re.IGNORECASE
    )

    return match.group(1).strip() if match else "Tidak tercantum"


def scrape_program(url, link_name):
    soup = get_soup(url)

    heading = soup.find("h1")
    title = heading.get_text(" ", strip=True) if heading else link_name

    # Cari tabel yang mempunyai delapan kelompok UKT
    for table in soup.find_all("table"):
        rows = table.find_all("tr")

        if not rows:
            continue

        header_text = " ".join(
            cell.get_text(" ", strip=True).upper()
            for cell in rows[0].find_all(["th", "td"])
        )

        if "KELOMPOK" not in header_text:
            continue

        for row in rows[1:]:
            cells = [
                cell.get_text(" ", strip=True)
                for cell in row.find_all(["td", "th"])
            ]

            if len(cells) < 9:
                continue

            # Kolom: nomor, prodi, kelompok I sampai VIII
            values = [money_value(x) for x in cells[2:10]]

            if len(values) != 8 or any(v is None for v in values):
                continue

            return {
                "prodi": cells[1],
                "fakultas": get_faculty(title),
                "jenjang": (
                    "D3" if "D III" in title.upper()
                    else "D4" if "D IV" in title.upper()
                    else "S1"
                ),
                "tahun": "2026",
                "sumber": url,
                "kelompok": [
                    {
                        "nama": f"Kelompok {i + 1}",
                        "nominal": values[i]
                    }
                    for i in range(8)
                ]
            }

    raise ValueError("Tabel kelompok UKT I-VIII tidak ditemukan")


def main():
    links = get_program_links()

    print(f"Jumlah tautan UKT ditemukan: {len(links)}")

    hasil = []
    gagal = []

    for url, name in links.items():
        try:
            item = scrape_program(url, name)
            hasil.append(item)
            print("BERHASIL:", item["prodi"])

        except Exception as error:
            gagal.append({
                "nama": name,
                "url": url,
                "error": str(error)
            })
            print("GAGAL:", name, error)

    print("\nRingkasan:")
    print("Tautan ditemukan:", len(links))
    print("Berhasil:", len(hasil))
    print("Gagal:", len(gagal))

    # Jangan mengganti dataset lama dengan hasil parsial
    # jika banyak halaman gagal dibaca.
    minimum = max(1, int(len(links) * 0.8))

    if len(hasil) < minimum:
        raise RuntimeError(
            "Data yang berhasil diambil terlalu sedikit. "
            "Dataset lama tidak akan ditimpa."
        )

    hasil.sort(key=lambda x: x["prodi"].lower())

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        file.write(
            "// Dataset UKT dari SELMA UB\n"
            "// Tahun tarif: 2026\n"
            "// Dibuat melalui update_ukt.py\n\n"
        )
        file.write("const tahunUKT = '2026';\n")
        file.write(
            "const uktData = "
            + json.dumps(hasil, ensure_ascii=False, indent=2)
            + ";\n"
        )

    with open("ukt-update-log.json", "w", encoding="utf-8") as file:
        json.dump(
            {
                "total_links": len(links),
                "berhasil": len(hasil),
                "gagal": gagal
            },
            file,
            ensure_ascii=False,
            indent=2
        )

    print("\nDataset UKT berhasil diperbarui.")


if __name__ == "__main__":
    main()
