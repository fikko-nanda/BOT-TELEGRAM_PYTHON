"""Google Sheets integration for order data."""

from __future__ import annotations

import gspread
from google.oauth2.service_account import Credentials
from telegram.helpers import escape_markdown

from src.parser import Order

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

HEADER_ORDER = ["No", "Tanggal", "Customer", "Produk", "Qty"]
HEADER_REKAP = ["No", "Produk", "Total Qty"]


class SheetsClient:
    """Manages Google Sheets operations for order tracking."""

    def __init__(self, credentials_file: str, spreadsheet_name: str) -> None:
        creds = Credentials.from_service_account_file(credentials_file, scopes=SCOPES)
        self.gc = gspread.authorize(creds)
        self.spreadsheet_name = spreadsheet_name
        self._spreadsheet: gspread.Spreadsheet | None = None

    @property
    def spreadsheet(self) -> gspread.Spreadsheet:
        if self._spreadsheet is None:
            try:
                self._spreadsheet = self.gc.open(self.spreadsheet_name)
            except gspread.SpreadsheetNotFound:
                self._spreadsheet = self.gc.create(self.spreadsheet_name)
                self._setup_sheets()
        return self._spreadsheet

    def _setup_sheets(self) -> None:
        """Set up the initial sheet structure."""
        sp = self.spreadsheet

        try:
            order_sheet = sp.sheet1
            order_sheet.update_title("Data Order")
        except Exception:
            order_sheet = sp.add_worksheet(title="Data Order", rows=1000, cols=10)

        order_sheet.update("A1:E1", [HEADER_ORDER])
        order_sheet.format("A1:E1", {
            "backgroundColor": {"red": 0.2, "green": 0.5, "blue": 0.8},
            "textFormat": {"bold": True, "foregroundColor": {"red": 1, "green": 1, "blue": 1}},
            "horizontalAlignment": "CENTER",
        })

        try:
            rekap_sheet = sp.worksheet("Rekap Produk")
        except gspread.WorksheetNotFound:
            rekap_sheet = sp.add_worksheet(title="Rekap Produk", rows=100, cols=5)

        rekap_sheet.update("A1:C1", [HEADER_REKAP])
        rekap_sheet.format("A1:C1", {
            "backgroundColor": {"red": 0.2, "green": 0.7, "blue": 0.3},
            "textFormat": {"bold": True, "foregroundColor": {"red": 1, "green": 1, "blue": 1}},
            "horizontalAlignment": "CENTER",
        })

        rekap_sheet.update("A2", "1")
        rekap_sheet.update("B2", '=IFERROR(INDEX(\'Data Order\'!D:D,MATCH(0,COUNTIF(B$1:B1,\'Data Order\'!D$2:D$1000),0)+1),"")')
        rekap_sheet.update("C2", '=IF(B2="","",SUMIF(\'Data Order\'!D:D,B2,\'Data Order\'!E:E))')

        try:
            grafik_sheet = sp.worksheet("Grafik Penjualan")
        except gspread.WorksheetNotFound:
            grafik_sheet = sp.add_worksheet(title="Grafik Penjualan", rows=100, cols=5)

        grafik_sheet.update("A1:B1", [["Produk", "Total Qty"]])
        grafik_sheet.format("A1:B1", {
            "backgroundColor": {"red": 0.8, "green": 0.3, "blue": 0.2},
            "textFormat": {"bold": True, "foregroundColor": {"red": 1, "green": 1, "blue": 1}},
            "horizontalAlignment": "CENTER",
        })

        grafik_sheet.update("A2", '=SORT(\'Rekap Produk\'!B2:C100,2,FALSE)')

    def _get_order_sheet(self) -> gspread.Worksheet:
        try:
            return self.spreadsheet.worksheet("Data Order")
        except gspread.WorksheetNotFound:
            self._setup_sheets()
            return self.spreadsheet.worksheet("Data Order")

    def _get_rekap_sheet(self) -> gspread.Worksheet:
        try:
            return self.spreadsheet.worksheet("Rekap Produk")
        except gspread.WorksheetNotFound:
            self._setup_sheets()
            return self.spreadsheet.worksheet("Rekap Produk")

    def append_order(self, order: Order) -> int:
        """Append order data to the Data Order sheet.

        Returns the number of rows added.
        """
        sheet = self._get_order_sheet()
        existing = sheet.get_all_values()
        next_no = len(existing)

        rows = []
        for item in order.items:
            rows.append([
                next_no,
                order.tanggal.strftime("%Y-%m-%d"),
                order.customer,
                item.produk,
                item.qty,
            ])
            next_no += 1

        if rows:
            sheet.append_rows(rows, value_input_option="USER_ENTERED")

        self._update_rekap()

        return len(rows)

    def _update_rekap(self) -> None:
        """Update the rekap sheet with aggregated product data."""
        order_sheet = self._get_order_sheet()
        all_data = order_sheet.get_all_values()

        if len(all_data) <= 1:
            return

        product_qty: dict[str, int] = {}
        for row in all_data[1:]:
            if len(row) >= 5:
                produk = row[3].strip()
                try:
                    qty = int(row[4])
                except (ValueError, IndexError):
                    qty = 0
                if produk:
                    product_qty[produk] = product_qty.get(produk, 0) + qty

        sorted_products = sorted(product_qty.items(), key=lambda x: x[1], reverse=True)

        rekap_sheet = self._get_rekap_sheet()
        rekap_sheet.clear()
        rekap_sheet.update("A1:C1", [HEADER_REKAP])
        rekap_sheet.format("A1:C1", {
            "backgroundColor": {"red": 0.2, "green": 0.7, "blue": 0.3},
            "textFormat": {"bold": True, "foregroundColor": {"red": 1, "green": 1, "blue": 1}},
            "horizontalAlignment": "CENTER",
        })

        rows = []
        for i, (produk, qty) in enumerate(sorted_products, 1):
            rows.append([i, produk, qty])

        if rows:
            rekap_sheet.update(f"A2:C{len(rows) + 1}", rows, value_input_option="USER_ENTERED")

        try:
            grafik_sheet = self.spreadsheet.worksheet("Grafik Penjualan")
        except gspread.WorksheetNotFound:
            grafik_sheet = self.spreadsheet.add_worksheet(title="Grafik Penjualan", rows=100, cols=5)

        grafik_sheet.clear()
        grafik_sheet.update("A1:B1", [["Produk", "Total Qty"]])
        grafik_sheet.format("A1:B1", {
            "backgroundColor": {"red": 0.8, "green": 0.3, "blue": 0.2},
            "textFormat": {"bold": True, "foregroundColor": {"red": 1, "green": 1, "blue": 1}},
            "horizontalAlignment": "CENTER",
        })

        grafik_rows = [[produk, qty] for produk, qty in sorted_products]
        if grafik_rows:
            grafik_sheet.update(
                f"A2:B{len(grafik_rows) + 1}",
                grafik_rows,
                value_input_option="USER_ENTERED",
            )

    def get_rekap_summary(self) -> str:
        """Get a formatted summary of the rekap data."""
        rekap_sheet = self._get_rekap_sheet()
        data = rekap_sheet.get_all_values()

        if len(data) <= 1:
            return "Belum ada data rekap."

        def esc(s: str) -> str:
            return escape_markdown(str(s), version=1)

        lines = ["📊 *Rekap Produk Keluar:*\n"]
        for row in data[1:]:
            if len(row) >= 3 and row[1]:
                lines.append(f"  {row[0]}. {esc(row[1])} — *{row[2]}* pcs")

        return "\n".join(lines)
