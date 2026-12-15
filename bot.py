import logging
from urllib.parse import urlencode

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    WebAppInfo,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from config import (
    BOT_TOKEN,
    MAIN_ADMIN_IDS,
    SUB_ADMIN_IDS,
    MINI_APP_URL,
)

from database import (
    init_database,
    add_user,
    add_admin,
    remove_admin,
    get_admin,
    get_admins,
    create_ad_link,
    get_generated_links,
    get_ad_link,
    delete_ad_link,
    get_statistics,
)


# ==========================================
#                  LOGGING
# ==========================================

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)


# ==========================================
#              ADMIN PERMISSIONS
# ==========================================

def get_admin_role(user_id):
    if user_id in MAIN_ADMIN_IDS:
        return "super_admin"

    if user_id in SUB_ADMIN_IDS:
        return "sub_admin"

    admin = get_admin(user_id)

    if admin:
        return admin["role"]

    return None


def is_admin(user_id):
    return get_admin_role(user_id) is not None


def is_super_admin(user_id):
    return get_admin_role(user_id) == "super_admin"


# ==========================================
#                  KEYBOARDS
# ==========================================

def main_menu_keyboard(user_id):
    role = get_admin_role(user_id)

    buttons = [
        [
            InlineKeyboardButton(
                "🔗 Generate Link",
                callback_data="generate"
            ),
            InlineKeyboardButton(
                "📊 Statistics",
                callback_data="statistics"
            ),
        ],
        [
            InlineKeyboardButton(
                "📁 Generated Links",
                callback_data="links"
            ),
            InlineKeyboardButton(
                "🗑 Delete Link",
                callback_data="delete"
            ),
        ],
    ]

    if role == "super_admin":
        buttons.extend([
            [
                InlineKeyboardButton(
                    "👥 Manage Admins",
                    callback_data="manage_admins"
                ),
                InlineKeyboardButton(
                    "📢 Broadcast",
                    callback_data="broadcast"
                ),
            ],
            [
                InlineKeyboardButton(
                    "⚙️ Ad Settings",
                    callback_data="ad_settings"
                ),
                InlineKeyboardButton(
                    "📈 Performance",
                    callback_data="performance"
                ),
            ],
        ])

    return InlineKeyboardMarkup(buttons)


def back_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "⬅️ Back to Menu",
                callback_data="home"
            )
        ]
    ])


# ==========================================
#                  START
# ==========================================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user = update.effective_user

    if update.effective_chat.type != "private":
        return

    add_user(
        user.id,
        user.username,
        user.first_name
    )

    if not is_admin(user.id):
        await update.message.reply_text(
            "👋 Welcome!\n\n"
            "This bot provides access to protected video links."
        )
        return

    role = get_admin_role(user.id)

    await update.message.reply_text(
        f"⚡ <b>AD SYSTEM PANEL</b>\n\n"
        f"Welcome, {user.first_name}!\n"
        f"👤 Role: <b>{role.replace('_', ' ').title()}</b>\n\n"
        f"Select an option below:",
        reply_markup=main_menu_keyboard(user.id),
        parse_mode="HTML",
    )


# ==========================================
#               HOME MENU
# ==========================================

async def show_home(
    query,
    user_id
):
    await query.edit_message_text(
        "⚡ <b>AD SYSTEM PANEL</b>\n\n"
        "Select an option below:",
        reply_markup=main_menu_keyboard(user_id),
        parse_mode="HTML",
    )


# ==========================================
#              CALLBACK HANDLER
# ==========================================

async def button_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query
    user_id = query.from_user.id
    data = query.data

    await query.answer()

    if not is_admin(user_id):
        await query.edit_message_text(
            "❌ You are not authorized to use this panel."
        )
        return

    role = get_admin_role(user_id)

    # HOME
    if data == "home":
        context.user_data.clear()
        await show_home(query, user_id)
        return

    # GENERATE LINK
    if data == "generate":
        context.user_data["action"] = "generate"

        await query.edit_message_text(
            "🔗 <b>GENERATE MONETIZED LINK</b>\n\n"
            "Send your original Store Bot video link.\n\n"
            "Example:\n"
            "<code>https://t.me/YourStoreBot?start=example</code>",
            reply_markup=back_keyboard(),
            parse_mode="HTML",
        )
        return

    # STATISTICS
    if data == "statistics":
        stats = get_statistics()

        text = (
            "📊 <b>AD SYSTEM STATISTICS</b>\n\n"
            f"👥 Total Users: <b>{stats['total_users']}</b>\n"
            f"🔗 Total Links: <b>{stats['total_links']}</b>\n"
            f"🟢 Active Links: <b>{stats['active_links']}</b>\n"
            f"👆 Total Clicks: <b>{stats['total_clicks']}</b>\n"
            f"✅ Verified Ads: <b>{stats['verified_ads']}</b>\n"
            f"🛡 Total Admins: <b>{stats['total_admins']}</b>"
        )

        await query.edit_message_text(
            text,
            reply_markup=back_keyboard(),
            parse_mode="HTML",
        )
        return

    # GENERATED LINKS
    if data == "links":
        links = get_generated_links(limit=15)

        if not links:
            await query.edit_message_text(
                "📁 No generated links found.",
                reply_markup=back_keyboard(),
            )
            return

        text = "📁 <b>RECENT GENERATED LINKS</b>\n\n"

        for item in links:
            status = (
                "🟢 Active"
                if item["is_active"]
                else "🔴 Deleted"
            )

            text += (
                f"ID: <code>{item['id']}</code>\n"
                f"Token: <code>{item['token']}</code>\n"
                f"Status: {status}\n"
                f"Created: {item['created_at']}\n"
                "──────────────\n"
            )

        await query.edit_message_text(
            text,
            reply_markup=back_keyboard(),
            parse_mode="HTML",
        )
        return

    # DELETE LINK
    if data == "delete":
        context.user_data["action"] = "delete"

        await query.edit_message_text(
            "🗑 <b>DELETE GENERATED LINK</b>\n\n"
            "Send the link token you want to delete.",
            reply_markup=back_keyboard(),
            parse_mode="HTML",
        )
        return

    # MANAGE ADMINS
    if data == "manage_admins":
        if role != "super_admin":
            await query.answer(
                "❌ Super Admin access required.",
                show_alert=True,
            )
            return

        buttons = [
            [
                InlineKeyboardButton(
                    "➕ Add Sub Admin",
                    callback_data="add_admin"
                )
            ],
            [
                InlineKeyboardButton(
                    "➖ Remove Admin",
                    callback_data="remove_admin"
                )
            ],
            [
                InlineKeyboardButton(
                    "📋 Admin List",
                    callback_data="admin_list"
                )
            ],
            [
                InlineKeyboardButton(
                    "⬅️ Back",
                    callback_data="home"
                )
            ],
        ]

        await query.edit_message_text(
            "👥 <b>ADMIN MANAGEMENT</b>\n\n"
            "Manage your Sub Admins here.",
            reply_markup=InlineKeyboardMarkup(buttons),
            parse_mode="HTML",
        )
        return

    # ADD ADMIN
    if data == "add_admin":
        if role != "super_admin":
            return

        context.user_data["action"] = "add_admin"

        await query.edit_message_text(
            "➕ Send the Telegram User ID of the new Sub Admin.",
            reply_markup=back_keyboard(),
        )
        return

    # REMOVE ADMIN
    if data == "remove_admin":
        if role != "super_admin":
            return

        context.user_data["action"] = "remove_admin"

        await query.edit_message_text(
            "➖ Send the Telegram User ID of the admin to remove.",
            reply_markup=back_keyboard(),
        )
        return

    # ADMIN LIST
    if data == "admin_list":
        if role != "super_admin":
            return

        admins = get_admins()

        text = "📋 <b>ADMIN LIST</b>\n\n"

        if not admins:
            text += "No additional admins found."
        else:
            for admin in admins:
                text += (
                    f"👤 ID: <code>{admin['user_id']}</code>\n"
                    f"Role: {admin['role']}\n\n"
                )

        await query.edit_message_text(
            text,
            reply_markup=back_keyboard(),
            parse_mode="HTML",
        )
        return

    # BROADCAST
    if data == "broadcast":
        if role != "super_admin":
            await query.answer(
                "❌ Super Admin access required.",
                show_alert=True,
            )
            return

        context.user_data["action"] = "broadcast"

        await query.edit_message_text(
            "📢 <b>BROADCAST</b>\n\n"
            "Send the message you want to broadcast to users.",
            reply_markup=back_keyboard(),
            parse_mode="HTML",
        )
        return

    # AD SETTINGS
    if data == "ad_settings":
        if role != "super_admin":
            return

        await query.edit_message_text(
            "⚙️ <b>AD SETTINGS</b>\n\n"
            "Ad network integration will be configured "
            "after the backend verification setup.",
            reply_markup=back_keyboard(),
            parse_mode="HTML",
        )
        return

    # PERFORMANCE
    if data == "performance":
        if role != "super_admin":
            await query.answer(
                "❌ Super Admin access required.",
                show_alert=True,
            )
            return

        stats = get_statistics()

        await query.edit_message_text(
            "📈 <b>PERFORMANCE</b>\n\n"
            f"Total Clicks: {stats['total_clicks']}\n"
            f"Verified Ads: {stats['verified_ads']}\n"
            f"Generated Links: {stats['total_links']}",
            reply_markup=back_keyboard(),
            parse_mode="HTML",
        )
        return


# ==========================================
#              MESSAGE HANDLER
# ==========================================

async def message_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user = update.effective_user
    user_id = user.id
    message = update.message

    if not message or not is_admin(user_id):
        return

    action = context.user_data.get("action")

    if not action:
        return

    text = message.text.strip()

    # GENERATE LINK
    if action == "generate":
        if not (
            text.startswith("https://t.me/")
            or text.startswith("http://t.me/")
        ):
            await message.reply_text(
                "❌ Please send a valid Telegram Store Bot link."
            )
            return

        token = create_ad_link(
            original_video_link=text,
            created_by=user_id,
        )

        generated_url = (
            f"{MINI_APP_URL.rstrip('/')}/?"
            f"{urlencode({'token': token})}"
        )

        context.user_data.clear()

        keyboard = InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "🌐 Open Monetized Link",
                    url=generated_url,
                )
            ],
            [
                InlineKeyboardButton(
                    "⬅️ Admin Panel",
                    callback_data="home",
                )
            ],
        ])

        await message.reply_text(
            "✅ <b>LINK GENERATED SUCCESSFULLY</b>\n\n"
            f"🔑 Token:\n<code>{token}</code>\n\n"
            f"🔗 Generated Link:\n<code>{generated_url}</code>",
            reply_markup=keyboard,
            parse_mode="HTML",
        )
        return

    # DELETE LINK
    if action == "delete":
        deleted = delete_ad_link(text)

        context.user_data.clear()

        if deleted:
            await message.reply_text(
                "✅ Link successfully deactivated."
            )
        else:
            await message.reply_text(
                "❌ Link not found or already deleted."
            )

        return

    # ADD SUB ADMIN
    if action == "add_admin":
        if not is_super_admin(user_id):
            context.user_data.clear()
            return

        try:
            target_id = int(text)
        except ValueError:
            await message.reply_text(
                "❌ Please send a valid numeric Telegram User ID."
            )
            return

        if target_id in MAIN_ADMIN_IDS:
            await message.reply_text(
                "❌ This user is already a Main Admin."
            )
            return

        add_admin(
            user_id=target_id,
            role="sub_admin",
            added_by=user_id,
        )

        context.user_data.clear()

        await message.reply_text(
            f"✅ Sub Admin added successfully.\n"
            f"User ID: {target_id}"
        )
        return

    # REMOVE ADMIN
    if action == "remove_admin":
        if not is_super_admin(user_id):
            context.user_data.clear()
            return

        try:
            target_id = int(text)
        except ValueError:
            await message.reply_text(
                "❌ Please send a valid numeric Telegram User ID."
            )
            return

        if target_id in MAIN_ADMIN_IDS:
            await message.reply_text(
                "❌ Main Admin cannot be removed from this panel."
            )
            return

        removed = remove_admin(target_id)

        context.user_data.clear()

        if removed:
            await message.reply_text(
                "✅ Admin removed successfully."
            )
        else:
            await message.reply_text(
                "❌ Admin not found."
            )

        return

    # BROADCAST
    if action == "broadcast":
        if not is_super_admin(user_id):
            context.user_data.clear()
            return

        from database import get_connection

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT user_id FROM users")
        users = cursor.fetchall()

        conn.close()

        context.user_data.clear()

        success = 0
        failed = 0

        status_message = await message.reply_text(
            "📢 Broadcast started..."
        )

        for row in users:
            target_id = row["user_id"]

            try:
                await context.bot.send_message(
                    chat_id=target_id,
                    text=text,
                )
                success += 1

            except Exception as error:
                logger.warning(
                    "Broadcast failed for %s: %s",
                    target_id,
                    error,
                )
                failed += 1

        await status_message.edit_text(
            "✅ <b>BROADCAST COMPLETED</b>\n\n"
            f"Successful: {success}\n"
            f"Failed: {failed}",
            parse_mode="HTML",
        )

        return


# ==========================================
#                BOT STARTUP
# ==========================================

def main():
    if not BOT_TOKEN or BOT_TOKEN == "YOUR_AD_BOT_TOKEN":
        raise ValueError(
            "Please add your Telegram Bot Token in config.py"
        )

    if not MINI_APP_URL.startswith("https://"):
        raise ValueError(
            "MINI_APP_URL must be a valid HTTPS URL."
        )

    init_database()

    # Sync configured admins into database
    for admin_id in MAIN_ADMIN_IDS:
        add_admin(
            admin_id,
            role="super_admin",
            added_by=admin_id,
        )

    for admin_id in SUB_ADMIN_IDS:
        if admin_id not in MAIN_ADMIN_IDS:
            add_admin(
                admin_id,
                role="sub_admin",
                added_by=None,
            )

    application = (
        Application.builder()
        .token(BOT_TOKEN)
        .build()
    )

    application.add_handler(
        CommandHandler("start", start)
    )

    application.add_handler(
        CallbackQueryHandler(button_handler)
    )

    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            message_handler,
        )
    )

    logger.info("Ad System Bot is starting...")

    application.run_polling(
        drop_pending_updates=True
    )


if __name__ == "__main__":
    main()
