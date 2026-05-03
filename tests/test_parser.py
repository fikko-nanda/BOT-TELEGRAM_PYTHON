"""Tests for the order message parser."""

from datetime import date
from unittest.mock import patch

from src.parser import OrderItem, parse_order_message


class TestParseOrderMessage:
    """Test parsing various order message formats."""

    def test_standard_format(self) -> None:
        msg = (
            "selamat pagi, 28 seturan order\n"
            "* sabun cuci piring 4\n"
            "* pembersih lantai 4\n"
            "* detergen cair 2"
        )
        with patch("src.parser.date") as mock_date:
            mock_date.today.return_value = date(2025, 1, 15)
            mock_date.side_effect = lambda *args, **kw: date(*args, **kw)
            order = parse_order_message(msg)

        assert order is not None
        assert order.customer == "seturan"
        assert order.tanggal.day == 28
        assert len(order.items) == 3
        assert order.items[0] == OrderItem(produk="sabun cuci piring", qty=4)
        assert order.items[1] == OrderItem(produk="pembersih lantai", qty=4)
        assert order.items[2] == OrderItem(produk="detergen cair", qty=2)

    def test_dash_format(self) -> None:
        msg = (
            "halo, toko maju order\n"
            "- rinso 10\n"
            "- sunlight 5\n"
            "- molto 3"
        )
        order = parse_order_message(msg)
        assert order is not None
        assert order.customer == "toko maju"
        assert len(order.items) == 3
        assert order.items[0] == OrderItem(produk="rinso", qty=10)

    def test_no_greeting(self) -> None:
        msg = (
            "* sabun 2\n"
            "* detergen 3"
        )
        order = parse_order_message(msg)
        assert order is not None
        assert order.customer == "Unknown"
        assert len(order.items) == 2

    def test_with_date_and_month(self) -> None:
        msg = (
            "selamat siang, 15 januari toko abc pesan\n"
            "* sabun 5"
        )
        order = parse_order_message(msg)
        assert order is not None
        assert order.tanggal.day == 15
        assert order.tanggal.month == 1
        assert "toko abc" in order.customer.lower()

    def test_empty_message(self) -> None:
        assert parse_order_message("") is None
        assert parse_order_message("   ") is None

    def test_no_items(self) -> None:
        assert parse_order_message("selamat pagi, order") is None

    def test_unicode_bullet(self) -> None:
        msg = (
            "selamat pagi, toko jaya order\n"
            "• sabun 2\n"
            "• detergen 3"
        )
        order = parse_order_message(msg)
        assert order is not None
        assert len(order.items) == 2

    def test_invisible_characters(self) -> None:
        msg = (
            "selamat pagi, toko order\n"
            "* \u2060sabun cuci 4\n"
            "* \u200bdetergen 2"
        )
        order = parse_order_message(msg)
        assert order is not None
        assert len(order.items) == 2

    def test_multiple_word_product(self) -> None:
        msg = (
            "selamat siang, toko order\n"
            "* sabun cuci piring sunlight 4\n"
            "* pembersih lantai super pell 2"
        )
        order = parse_order_message(msg)
        assert order is not None
        assert order.items[0].produk == "sabun cuci piring sunlight"
        assert order.items[0].qty == 4

    def test_today_date_when_no_date(self) -> None:
        msg = (
            "selamat pagi, toko pesan\n"
            "* sabun 1"
        )
        order = parse_order_message(msg)
        assert order is not None
        assert order.tanggal == date.today()
