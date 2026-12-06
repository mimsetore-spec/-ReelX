# -*- coding: utf-8 -*-
"""
ReelX Downloader - تک‌فایلی
ربات تلگرام دانلود رسانه از لینک‌های عمومی اینستاگرام
اجرا روی Render: python ReelX_Render.py
"""

import os
import logging
import asyncio
import tempfile
import time
import re
from pathlib import Path
from urllib.parse import urlparse

from telegram import Update, InputMediaPhoto, InputMediaVideo, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ChatAction
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
import yt_dlp

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger("ReelX")

URL_PATTERN = re.compile(r"https?://[^\s<>]+", re.I)
ALLOWED_HOSTS = {"instagram.com", "www.instagram.com", "instagr.am", "www.instagr.am"}
USER_COOLDOWN = 8
MAX_UPLOAD_MB = 49
MAX_CONCURRENT = 2

semaphore = asyncio.Semaphore(MAX_CONCURRENT)
busy_users = set()
last_request = {}


def extract_instagram_url(text):
    match = URL_PATTERN.search(text or "")
    if not match:
        return None
    url = match.group(0).rstrip(".,!?،؛)]}")
    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        if parsed.scheme not in ("http", "https") or host not in ALLOWED_HOSTS:
            return None
        if not any(x in parsed.path.lower() for x in ("/reel/", "/reels/", "/p/", "/tv/")):
            return None
        return url
    except Exception:
        return None


def download_instagram(url, destination, quality="best"):
    destination = Path(destination)
    quality_caps = {
        "144": 144,
        "360": 360,
        "480": 480,
        "720": 720,
        "1080": 1080,
    }
    if quality == "best":
        format_selector = "bestvideo+bestaudio/best"
    else:
        cap = quality_caps.get(str(quality), 1080)
        format_selector = (
            f"bestvideo[height<={cap}]+bestaudio/"
            f"best[height<={cap}]/best"
        )

    options = {
        "outtmpl": str(destination / "%(autonumber)03d_%(id)s.%(ext)s"),
        "format": format_selector,
        "merge_output_format": "mp4",
        "noplaylist": False,
        "quiet": True,
        "no_warnings": True,
        "ignoreerrors": True,
        "retries": 2,
        "fragment_retries": 2,
        "socket_timeout": 30,
        "restrictfilenames": True,
    }

    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(url, download=True)

    if not info:
        raise RuntimeError("اطلاعات رسانه دریافت نشد.")

    media_files = [
        p for p in destination.iterdir()
        if p.is_file() and p.suffix.lower() in {
            ".mp4", ".mkv", ".webm", ".mov", ".jpg", ".jpeg", ".png", ".webp"
        }
    ]
    media_files.sort(key=lambda p: p.name.lower())
    if not media_files:
        raise RuntimeError("فایل دانلودشده پیدا نشد.")

    if isinstance(info, dict) and info.get("entries"):
        entries = [e for e in info["entries"] if e]
        uploader = info.get("uploader") or info.get("channel") or ""
        description = info.get("description") or ""
    else:
        entries = [info]
        uploader = info.get("uploader") or info.get("channel") or ""
        description = info.get("description") or ""

    # بعضی extractors یک فایل یا چند فایل برمی‌گردانند؛ در صورت عدم تطابق،
    # همه فایل‌های پیدا شده را با اطلاعات کلی پست ارسال می‌کنیم.
    return media_files[:10], uploader, description


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "سلام! به ReelX خوش آمدی.\n\n"
        "لینک عمومی ریلز یا پست اینستاگرام را بفرست.\n"
        "/help راهنما\n/about درباره ربات\n/cancel لغو درخواست"
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "فقط لینک پست یا ریلز عمومی اینستاگرام را ارسال کن.\n"
        "پست خصوصی، حذف‌شده یا محدودشده ممکن است قابل دانلود نباشد."
    )


async def about(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "ReelX Downloader\nربات دریافت رسانه از لینک‌های عمومی اینستاگرام."
    )


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["cancel_requested"] = True
    await update.effective_message.reply_text(
        "درخواست لغو ثبت شد؛ توقف فوری دانلود در حال اجرا تضمین‌شده نیست."
    )


async def send_files(message, files, uploader, description):
    caption = (description or "").strip()
    if len(caption) > 650:
        caption = caption[:650] + "…"
    if uploader:
        caption += ("\n" if caption else "") + f"منبع: @{uploader.lstrip('@')}"
    if not caption:
        caption = "دانلود با ReelX"

    limit = MAX_UPLOAD_MB * 1024 * 1024
    files = [p for p in files if p.exists() and p.stat().st_size <= limit]
    if not files:
        await message.reply_text(
            f"فایل قابل ارسال پیدا نشد یا حجم آن بیشتر از {MAX_UPLOAD_MB} مگابایت است."
        )
        return

    if len(files) > 1:
        media, opened = [], []
        try:
            for i, p in enumerate(files[:10]):
                f = p.open("rb")
                opened.append(f)
                if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                    media.append(InputMediaPhoto(f, caption=caption[:1024] if i == 0 else None))
                else:
                    media.append(InputMediaVideo(
                        f, caption=caption[:1024] if i == 0 else None,
                        supports_streaming=True
                    ))
            await message.reply_media_group(media=media)
        finally:
            for f in opened:
                f.close()
        return

    p = files[0]
    with p.open("rb") as f:
        if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
            await message.reply_photo(photo=f, caption=caption[:1024])
        else:
            await message.reply_video(
                video=f, caption=caption[:1024], supports_streaming=True,
                read_timeout=120, write_timeout=120, connect_timeout=30
            )


async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.effective_message
    if not message or not message.text:
        return

    url = extract_instagram_url(message.text)
    if not url:
        await message.reply_text("لطفاً یک لینک معتبر پست یا ریلز اینستاگرام بفرست.")
        return

    # Keep the URL per user until they choose a quality.
    context.user_data["pending_url"] = url
    keyboard = [
        [
            InlineKeyboardButton("144p", callback_data="quality:144"),
            InlineKeyboardButton("360p", callback_data="quality:360"),
        ],
        [
            InlineKeyboardButton("480p", callback_data="quality:480"),
            InlineKeyboardButton("720p HD", callback_data="quality:720"),
        ],
        [
            InlineKeyboardButton("1080p Full HD", callback_data="quality:1080"),
            InlineKeyboardButton("بهترین کیفیت", callback_data="quality:best"),
        ],
    ]
    await message.reply_text(
        "🎬 کیفیت موردنظر برای دانلود را انتخاب کن:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def download_selected_quality(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query
    if not query:
        return

    await query.answer()
    url = context.user_data.get("pending_url")
    if not url:
        await query.edit_message_text(
            "این درخواست منقضی شده است. لطفاً لینک اینستاگرام را دوباره بفرست."
        )
        return

    user = query.from_user
    if not user:
        return

    now = time.monotonic()
    elapsed = now - last_request.get(user.id, 0)
    if elapsed < USER_COOLDOWN:
        await query.edit_message_text(
            f"لطفاً {max(1, int(USER_COOLDOWN - elapsed))} ثانیه صبر کن و دوباره لینک را بفرست."
        )
        return

    if user.id in busy_users:
        await query.edit_message_text("درخواست قبلی هنوز در حال پردازش است.")
        return

    quality = query.data.split(":", 1)[1]
    quality_names = {
        "144": "144p",
        "360": "360p",
        "480": "480p",
        "720": "720p",
        "1080": "1080p",
        "best": "بهترین کیفیت موجود",
    }
    quality_label = quality_names.get(quality, "بهترین کیفیت موجود")

    last_request[user.id] = now
    busy_users.add(user.id)
    context.user_data["cancel_requested"] = False
    context.user_data.pop("pending_url", None)

    status = query.message
    try:
        await status.edit_text(
            f"⏳ در حال دانلود با کیفیت {quality_label}…"
        )
        async with semaphore:
            await context.bot.send_chat_action(status.chat_id, ChatAction.TYPING)
            with tempfile.TemporaryDirectory(prefix="reelx_") as temp:
                files, uploader, description = await asyncio.to_thread(
                    download_instagram, url, temp, quality
                )
                if context.user_data.get("cancel_requested"):
                    await status.edit_text("درخواست لغو شد.")
                    return

                await status.edit_text(
                    f"✅ دانلود انجام شد؛ در حال ارسال فایل با کیفیت انتخابی {quality_label}…"
                )
                await send_files(status, files, uploader, description)
                try:
                    await status.delete()
                except Exception:
                    pass
    except yt_dlp.utils.DownloadError:
        await status.edit_text(
            "دانلود ناموفق بود. لینک ممکن است خصوصی، حذف‌شده یا موقتاً محدود شده باشد."
        )
    except Exception as exc:
        logger.exception("Download/send failed: %s", exc)
        await status.edit_text(
            "هنگام دانلود یا ارسال خطایی رخ داد. ممکن است کیفیت انتخابی موجود نباشد یا حجم فایل بیش از حد مجاز باشد."
        )
    finally:
        busy_users.discard(user.id)


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.exception("خطای تلگرام: %s", context.error)


def main():
    token = os.environ.get("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("متغیر محرمانه BOT_TOKEN در تنظیمات هاست وارد نشده است.")

    # Render supplies these environment variables for each web service.
    port = int(os.environ.get("PORT", "10000"))
    base_url = os.environ.get("RENDER_EXTERNAL_URL", "").rstrip("/")
    webhook_path = os.environ.get("WEBHOOK_PATH", "reelx-webhook").strip("/")
    webhook_secret = os.environ.get("WEBHOOK_SECRET", "").strip() or None

    if not base_url:
        raise RuntimeError("متغیر RENDER_EXTERNAL_URL پیدا نشد؛ برنامه باید روی Render Web Service اجرا شود.")

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("about", about))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CallbackQueryHandler(download_selected_quality, pattern=r"^quality:(144|360|480|720|1080|best)$"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_link))
    app.add_error_handler(error_handler)

    logger.info("Starting ReelX webhook on port %s", port)
    app.run_webhook(
        listen="0.0.0.0",
        port=port,
        url_path=webhook_path,
        webhook_url=f"{base_url}/{webhook_path}",
        secret_token=webhook_secret,
        drop_pending_updates=True,
        bootstrap_retries=-1,
    )


if __name__ == "__main__":
    main()
