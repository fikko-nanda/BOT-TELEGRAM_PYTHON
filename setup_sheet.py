"""Script untuk setup Google Spreadsheet awal.

Jalankan sekali setelah credentials.json sudah siap:
    python setup_sheet.py

Script ini akan:
1. Membuat spreadsheet baru (atau membuka yang sudah ada)
2. Membuat sheet: Data Order, Rekap Produk, Grafik Penjualan
3. Menambahkan header dan formatting
"""

import sys

from src.config import GOOGLE_SHEETS_CREDENTIALS_FILE, GOOGLE_SPREADSHEET_NAME
from src.sheets import SheetsClient


def main() -> None:
    print(f"Setting up spreadsheet: {GOOGLE_SPREADSHEET_NAME}")
    print(f"Using credentials: {GOOGLE_SHEETS_CREDENTIALS_FILE}")

    try:
        client = SheetsClient(
            credentials_file=GOOGLE_SHEETS_CREDENTIALS_FILE,
            spreadsheet_name=GOOGLE_SPREADSHEET_NAME,
        )
        sp = client.spreadsheet
        print(f"\nSpreadsheet berhasil dibuat/dibuka!")
        print(f"URL: {sp.url}")
        print(f"\nSheets:")
        for ws in sp.worksheets():
            print(f"  - {ws.title}")
        print(
            "\nJangan lupa share spreadsheet ke email Anda "
            "agar bisa diakses dari akun Google Anda."
        )
        print(
            "\nUntuk share otomatis, tambahkan email Anda di script "
            "atau share manual dari Google Sheets."
        )
    except FileNotFoundError:
        print(
            f"\nError: File '{GOOGLE_SHEETS_CREDENTIALS_FILE}' tidak ditemukan.\n"
            "Pastikan Anda sudah download credentials dari Google Cloud Console.\n"
            "Lihat README.md untuk panduan lengkap."
        )
        sys.exit(1)
    except Exception as e:
        print(f"\nError: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
