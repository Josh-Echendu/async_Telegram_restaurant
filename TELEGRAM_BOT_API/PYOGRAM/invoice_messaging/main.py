from ..config_file import *
from pyrogram.enums import ParseMode
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

async def setup_invoice_reminders(
    restaurant_name, 
    owner_telegram_id, # 👈 Changed from username
    message_type, 
    month, 
    amount_due, 
    due_date, 
    days_remaining, 
    invoice_id, 
    restaurant_id,
    business_type # 👈 Added
):
    # Determine the correct label based on business type
    invoice_label = "Subscription Invoice" if business_type == "vendor" else "Audit Invoice"

    if message_type == "FRIENDLY_NOTICE":
        text = (
            f"🧾 **New {invoice_label} Ready** 🧾\n\n"
            f"Hello **{restaurant_name}**,\n\n"
            f"Your {invoice_label.lower()} for **{month}** has been generated. "
            f"You have **{days_remaining} days** to settle this balance.\n\n"
            f"💳 **Amount Due:** ₦{amount_due}\n"
            f"📅 **Due Date:** {due_date}\n\n"
            f"Thank you for keeping your orders running smoothly with us!"
        )
    elif message_type == "REMINDER":
        text = (
            f"👋 **Hi {restaurant_name}**,\n\n"
            f"Just a quick reminder that your {invoice_label.lower()} is due in **{days_remaining} days**.\n\n"
            f"💳 **Amount Due:** ₦{amount_due}\n"
            f"📅 **Due Date:** {due_date}\n\n"
            f"Please settle to avoid service interruption."
        )
    elif message_type == "URGENT":
        text = (
            f"⚠️ **FINAL NOTICE** ⚠️\n\n"
            f"Hello **{restaurant_name}**,\n"
            f"Your {invoice_label.lower()} is due in **{days_remaining} days**. "
            f"If unpaid by midnight on {due_date}, your WhatsApp/Telegram bot will be temporarily disabled.\n\n"
            f"💳 **Amount Due:** ₦{amount_due}\n\n"
            f"Pay now to keep receiving orders."
        )
    elif message_type == "FINAL_WARNING":
        text = (
            f"🚨 **LAST CHANCE** 🚨\n\n"
            f"**{restaurant_name}**, your bot will be **LOCKED AT 8 AM TOMORROW** "
            f"unless your outstanding balance is cleared.\n\n"
            f"💳 **Amount Due:** ₦{amount_due}\n"
            f"📅 **Due Date:** {due_date}\n\n"
            f"Do not lose your orders. Settle immediately."
        )

    # Note: Ensure your NGROK_DJANGO URL matches your Django URL pattern exactly
    WEB_APP_URL = f"{NGROK_DJANGO}/payments/pay-invoice/{restaurant_id}/{invoice_id}"

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                text="💳 Pay Now",
                web_app=WebAppInfo(url=WEB_APP_URL) 
            )
        ]
    ])

    # Send via Pyrogram using the Telegram ID
    await app.send_message(
        chat_id=owner_telegram_id, # 👈 FIX 2: Use ID directly, Pyrogram accepts integers
        text=text,
        reply_markup=keyboard,
        parse_mode=ParseMode.MARKDOWN
    )
    return True