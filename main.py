
import asyncio
import logging
import os
import threading

# FIX: pyrogram's sync wrapper captures the event loop at import time.
# Create & set our own loop BEFORE importing pyrogram/pyromod and run main()
# on that SAME loop (asyncio.run() made a new loop -> "A coroutine object is required").
MAIN_LOOP = asyncio.new_event_loop()
asyncio.set_event_loop(MAIN_LOOP)

from pyrogram import Client, filters, idle
from pyromod import listen
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message
from pyromod import listen

from config import api_id, api_hash, bot_token
from one import register_pwwp_handlers
from two import register_cpwp_handlers
from three import register_appxwp_handlers


# FIX: pyrogram's sync.py wraps pyromod's patched methods with async_to_sync,
# which breaks them (handler runs in executor thread -> "A coroutine object is required").
# We run fully async, so restore the original (unwrapped) functions.
def _unwrap_pyrogram_sync():
    import inspect
    import pyrogram.handlers as _h

    targets = [Client]
    for _n in dir(_h):
        _c = getattr(_h, _n)
        if inspect.isclass(_c):
            targets.append(_c)

    for cls in targets:
        for name, val in list(vars(cls).items()):
            if getattr(val, "__name__", "") != "async_to_sync_wrap":
                continue
            for cell in (val.__closure__ or ()):
                try:
                    orig = cell.cell_contents
                except ValueError:
                    continue
                if callable(orig) and getattr(orig, "__name__", None) == name:
                    setattr(cls, name, orig)
                    break


_unwrap_pyrogram_sync()


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


# --- WEB HEALTH CHECK SERVER ---

def run_web():
    port = int(os.environ.get("PORT", 8080))

    from flask import Flask

    app = Flask(__name__)

    @app.route("/")
    def health():
        return "Bot running", 200

    app.run(
        host="0.0.0.0",
        port=port,
        debug=False,
        use_reloader=False
    )


# Start Flask in background
threading.Thread(
    target=run_web,
    daemon=True
).start()


# --- CORE COMMAND HANDLERS ---

def register_core_handlers(bot):

    @bot.on_message(filters.command(["start"]))
    async def start(client: Client, message: Message):
        await message.reply_text(
            "**🎉 Bot Is Running... 🚀**\n\n"
            "**🧑‍💻 Use /help to see available extractors & instructions.**"
        )

    @bot.on_message(filters.command(["help"]))
    async def help_command(client: Client, message: Message):

        help_text = (
            "**📖 HOW THIS BOT WORKS & WHAT IT EXTRACTS 📖**\n\n"

            "<blockquote>This bot extracts course content "
            "(videos, PDFs, images, and notes) from supported "
            "education platforms and generates structured `.txt` "
            "files containing video streaming links and material URLs.</blockquote>\n\n"

            "--------------------------------------------------\n"

            "**🚀 1. Physics Wallah**\n"
            "<blockquote>• **Extracts:** Free preview batches & purchased batch content.</blockquote>\n"
            "<blockquote>• **How it works:** Requires your PW Auth Token or credentials to access content you are authorized to use.</blockquote>\n\n"

            "**📘 2. Classplus**\n"
            "<blockquote>• **Extracts:** Authorized course previews and purchased courses.</blockquote>\n"
            "<blockquote>• **How it works:** Enter the app ORG Code + Phone Number/OTP or Access Token.</blockquote>\n\n"

            "**📒 3. Appx**\n"
            "<blockquote>• **Extracts:** Free demo lectures, free course previews, & purchased user batches.</blockquote>\n"
            "<blockquote>• **How it works:** Works via Appx API using authorized credentials.</blockquote>\n"

            "--------------------------------------------------\n\n"

            "**👇 Choose your platform below to start:**"
        )

        keyboard = [
            [
                InlineKeyboardButton(
                    "🚀 Physics Wallah 🚀",
                    callback_data="pwwp"
                )
            ],
            [
                InlineKeyboardButton(
                    "📘 Classplus 📘",
                    callback_data="cpwp"
                )
            ],
            [
                InlineKeyboardButton(
                    "📒 Appx 📒",
                    callback_data="appxwp"
                )
            ]
        ]

        await message.reply_text(
            help_text,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )


# --- ASYNC BOT STARTUP ---

async def main():

    bot = None

    try:
        # IMPORTANT: Create Client inside the running event loop
        bot = Client(
            "techvjbot",
            api_id=api_id,
            api_hash=api_hash,
            bot_token=bot_token
        )

        # Register core commands
        register_core_handlers(bot)

        # Register engine handlers
        register_pwwp_handlers(bot)
        register_cpwp_handlers(bot)
        register_appxwp_handlers(bot)

        # Start bot
        await bot.start()

        logging.info("Bot started successfully!")

        # Keep bot running
        await idle()

    except Exception:
        logging.exception("Bot runtime error")

    finally:
        if bot is not None and bot.is_connected:
            await bot.stop()

        logging.info("Bot stopped.")


# --- ENTRY POINT ---

if __name__ == "__main__":
    try:
        MAIN_LOOP.run_until_complete(main())
    finally:
        MAIN_LOOP.close()
