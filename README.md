# 🎬 ReelX | Instagram Downloader Bot

<p align="center">
  <b>Download Instagram Reels, Videos and Posts Directly Through Telegram</b>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.x-blue?logo=python" alt="Python">
  <img src="https://img.shields.io/badge/Telegram-Bot-blue?logo=telegram" alt="Telegram">
  <img src="https://img.shields.io/badge/Hosting-Render-purple" alt="Render">
  <img src="https://img.shields.io/badge/Downloader-yt--dlp-green" alt="yt-dlp">
</p>

---

## 📖 About

**ReelX** is a Telegram bot that allows users to download publicly accessible Instagram content quickly and easily.

Simply send an Instagram link to the bot, choose your preferred download quality, and receive the media directly in Telegram.

## ✨ Features

- 📥 Instagram Reels Downloader
- 🎥 Instagram Video Downloader
- 🖼️ Instagram Posts Downloader
- 🎚️ Multiple Download Quality Options
- ⚡ Simple and Easy-to-Use Interface
- ☁️ Cloud Hosting with Render
- 🔐 Secure Environment Variable Configuration
- 🚀 Automatic Webhook Integration

## 🎚️ Download Quality

Choose your preferred quality:

| Quality | Description |
|---|---|
| 144p | Low |
| 360p | Standard |
| 480p | Medium |
| 720p | HD |
| 1080p | Full HD |
| Best | Best Available Quality |

*Actual quality depends on the source media and available formats.*

## 🛠️ Built With

- Python
- python-telegram-bot
- yt-dlp
- Render

## 🚀 Installation & Deployment

### 1. Clone the Repository

```bash
git clone YOUR_REPOSITORY_URL
cd ReelX
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Configure these variables in your hosting dashboard:

| Variable | Description |
|---|---|
| `BOT_TOKEN` | Telegram Bot API token |
| `RENDER_EXTERNAL_URL` | Render service URL |
| `WEBHOOK_SECRET` | Optional webhook security secret |

Never publish your Telegram bot token publicly.

### 4. Deploy on Render

1. Open [Render](https://render.com).
2. Create a new Web Service.
3. Connect your GitHub repository.
4. Configure the environment variables.
5. Deploy your application.

## 🤖 How to Use

1. Open ReelX on Telegram.
2. Send `/start`.
3. Send a public Instagram link.
4. Select your preferred quality.
5. Receive your downloaded media.

## 📋 Bot Commands

| Command | Description |
|---|---|
| `/start` | Start the bot |
| `/help` | Show help information |
| `/about` | About ReelX |
| `/cancel` | Cancel the current operation |

## ⚠️ Important Notes

- Only publicly accessible content is intended to be supported.
- Download availability depends on Instagram and the source media.
- Some formats may require additional processing tools.
- Please respect copyright laws and Instagram's terms of service.
- Do not use the bot to download or redistribute content without permission.

## 🔒 Security

- Keep your Telegram bot token private.
- Store secrets in environment variables.
- Never commit `.env` files or private credentials to GitHub.

## 📄 License

This project is provided for educational and personal use.

---

<p align="center">
  <b>Made with ❤️ for ReelX</b>
</p>
---

<p align="center">
  **ساخته شده توسط تیم فناوری نوین کامپیوتر**
</p>

<p align="center">
  © 2026 ReelX. All Rights Reserved.
</p>
