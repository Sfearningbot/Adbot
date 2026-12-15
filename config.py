# ==========================================
#              AD SYSTEM CONFIG
# ==========================================

# Ad Bot Token
BOT_TOKEN = "YOUR_AD_BOT_TOKEN"

# Main Admin IDs
# Main Admin ko complete control milega.
MAIN_ADMIN_IDS = [
    123456789,
]

# Sub Admin IDs
SUB_ADMIN_IDS = [
    987654321,
]

# Existing Store Bot
STORE_BOT_USERNAME = "YourStoreBot"

# Telegram Mini App
MINI_APP_URL = "https://your-mini-app-url.com"

# Database
DATABASE_FILE = "data/ad_system.db"

# Timezone
TIMEZONE = "Asia/Kolkata"

# ==========================================
#             ADMIN PERMISSIONS
# ==========================================

# Main Admin permissions
MAIN_ADMIN_PERMISSIONS = [
    "generate_link",
    "statistics",
    "generated_links",
    "delete_link",
    "manage_admins",
    "broadcast",
    "ad_settings",
    "performance",
]

# Sub Admin permissions
SUB_ADMIN_PERMISSIONS = [
    "generate_link",
    "statistics",
    "generated_links",
    "delete_link",
]

# ==========================================
#             AD CONFIGURATION
# ==========================================

AD_NETWORK = "MONETAG"

AD_VERIFICATION_REQUIRED = True

# User must complete approved rewarded ad
REQUIRE_AD_COMPLETION = True

# ==========================================
#             LINK CONFIGURATION
# ==========================================

LINK_PREFIX = "watch"

LINK_EXPIRY_DAYS = 30

# ==========================================
#             SECURITY
# ==========================================

ENABLE_USER_VERIFICATION = True

PREVENT_DUPLICATE_REWARDS = True
