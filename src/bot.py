"""Telegram bot handler for order processing."""

from __future__ import annotations

import logging

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)
from telegram.helpers import escape_markdown

from src.config import GOOGLE_SHEETS_CREDENTIALS_FILE, GOOGLE_SPREADSHEET_NAME, TELEGRAM_BOT_TOKEN
from src.parser import parse_order_message
from src.sheets import SheetsClient

logger = logging.getLogger(__name__)

sheets_client: SheetsClient | None = None


def get_sheets_client() -> SheetsClient:
    global sheets_client
    if sheets_client is None:
        sheets_client = SheetsClient(
            credentials_file=GOOGLE_SHEETS_CREDENTIALS_FILE,
            spreadsheet_name=GOOGLE_SPREADSHEET_NAME,
        )
    return sheets_client


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start command."""
    if not update.message:
        return
    await update.message.reply_text(
        "🤖 *Halo! Saya bot order.*\n\n"
        "Kirim pesan order dengan format:\n\n"
        "```\n"
        "selamat pagi, 28 seturan order\n"
        "* sabun cuci piring 4\n"
        "* pembersih lantai 4\n"
        "* detergen cair 2\n"
        "```\n\n"
        "📋 *Perintah:*\n"
        "/start — Tampilkan bantuan\n"
        "/rekap — Lihat rekap produk\n"
        "/help — Bantuan format pesan",
        parse_mode="Markdown",
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /help command."""
    if not update.message:
        return
    await update.message.reply_text(
        "📝 *Format Pesan Order:*\n\n"
        "Baris pertama: salam, tanggal (opsional), nama customer\n"
        "Baris berikutnya: produk dan jumlah\n\n"
        "*Contoh:*\n"
        "```\n"
        "selamat siang, seturan pesan\n"
        "* sabun cuci piring 4\n"
        "* pembersih lantai 4\n"
        "* detergen cair 2\n"
        "```\n\n"
        "Atau:\n"
        "```\n"
        "halo, 15 toko maju order\n"
        "- rinso 10\n"
        "- sunlight 5\n"
        "- molto 3\n"
        "```\n\n"
        "Tanggal otomatis hari ini jika tidak ditulis.",
        parse_mode="Markdown",
    )


async def rekap_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /rekap command — show product summary."""
    if not update.message:
        return
    try:
        client = get_sheets_client()
        summary = client.get_rekap_summary()
        await update.message.reply_text(summary, parse_mode="Markdown")
    except Exception as e:
        logger.exception("Error fetching rekap")
        await update.message.reply_text(f"❌ Gagal mengambil rekap: {e}")


async def handle_order_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle incoming text messages — try to parse as order."""
    if not update.message or not update.message.text:
        return

    text = update.message.text.strip()
    order = parse_order_message(text)

    if order is None:
        await update.message.reply_text(
            "🤔 Maaf, saya tidak bisa membaca pesan ini sebagai order.\n\n"
            "Ketik /help untuk melihat format yang benar.",
        )
        return

    try:
        client = get_sheets_client()
        rows_added = client.append_order(order)
    except Exception as e:
        logger.exception("Error saving order to sheets")
        await update.message.reply_text(f"❌ Gagal menyimpan order: {e}")
        return

    def esc(s: str) -> str:
        return escape_markdown(s, version=1)

    items_text = "\n".join(
        f"  • {esc(item.produk)} — {item.qty} pcs" for item in order.items
    )
    total_qty = sum(item.qty for item in order.items)
    customer_escaped = esc(order.customer)

    await update.message.reply_text(
        f"✅ *Order berhasil disimpan!*\n\n"
        f"📅 Tanggal: {order.tanggal.strftime('%d-%m-%Y')}\n"
        f"👤 Customer: {customer_escaped}\n"
        f"📦 Produk:\n{items_text}\n\n"
        f"📊 Total item: {total_qty} pcs ({rows_added} baris ditambahkan)\n\n"
        f"Ketik /rekap untuk melihat rekap produk.",
        parse_mode="Markdown",
    )


def create_app() -> Application:
    """Create and configure the Telegram bot application."""
    if not TELEGRAM_BOT_TOKEN:
        raise ValueError(
            "TELEGRAM_BOT_TOKEN belum diset. "
            "Buat file .env dan isi TELEGRAM_BOT_TOKEN dari @BotFather."
        )

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("rekap", rekap_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_order_message))

    return app
