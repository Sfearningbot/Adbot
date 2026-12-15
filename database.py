import os
import sqlite3
import secrets

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from config import DATABASE_FILE, TIMEZONE, LINK_EXPIRY_DAYS


# ==========================================
#              DATABASE CONNECTION
# ==========================================

def get_connection():
    directory = os.path.dirname(DATABASE_FILE)

    if directory:
        os.makedirs(directory, exist_ok=True)

    conn = sqlite3.connect(DATABASE_FILE)
    conn.row_factory = sqlite3.Row

    return conn


def current_time():
    return datetime.now(
        ZoneInfo(TIMEZONE)
    ).isoformat(timespec="seconds")


def init_database():
    conn = get_connection()
    cursor = conn.cursor()

    # USERS
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            joined_at TEXT
        )
    """)

    # ADMINS
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            user_id INTEGER PRIMARY KEY,
            role TEXT NOT NULL,
            added_by INTEGER,
            added_at TEXT
        )
    """)

    # GENERATED LINKS
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS generated_links (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            token TEXT UNIQUE NOT NULL,
            original_video_link TEXT NOT NULL,
            created_by INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            is_active INTEGER DEFAULT 1
        )
    """)

    # LINK CLICKS
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS link_clicks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            token TEXT NOT NULL,
            user_id INTEGER NOT NULL,
            clicked_at TEXT NOT NULL,

            UNIQUE(token, user_id)
        )
    """)

    # VERIFIED AD COMPLETIONS
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ad_completions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            token TEXT NOT NULL,
            user_id INTEGER NOT NULL,
            verification_id TEXT UNIQUE NOT NULL,
            network_event_id TEXT,
            status TEXT DEFAULT 'verified',
            completed_at TEXT NOT NULL
        )
    """)

    # EARNINGS
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS earnings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            token TEXT NOT NULL,
            user_id INTEGER NOT NULL,
            amount REAL DEFAULT 0,
            currency TEXT DEFAULT 'USD',
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


# ==========================================
#                  USERS
# ==========================================

def add_user(user_id, username=None, first_name=None):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO users (
            user_id,
            username,
            first_name,
            joined_at
        )
        VALUES (?, ?, ?, ?)

        ON CONFLICT(user_id) DO UPDATE SET
            username = excluded.username,
            first_name = excluded.first_name
    """, (
        user_id,
        username,
        first_name,
        current_time()
    ))

    conn.commit()
    conn.close()


def get_user(user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM users WHERE user_id = ?",
        (user_id,)
    )

    result = cursor.fetchone()
    conn.close()

    return dict(result) if result else None


# ==========================================
#                  ADMINS
# ==========================================

def upsert_admin(user_id, role, added_by=None):
    if role not in ("super_admin", "sub_admin"):
        return False

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO admins (
            user_id,
            role,
            added_by,
            added_at
        )
        VALUES (?, ?, ?, ?)

        ON CONFLICT(user_id) DO UPDATE SET
            role = excluded.role,
            added_by = excluded.added_by
    """, (
        user_id,
        role,
        added_by,
        current_time()
    ))

    conn.commit()
    conn.close()

    return True


def add_admin(user_id, role="sub_admin", added_by=None):
    return upsert_admin(user_id, role, added_by)


def remove_admin(user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM admins WHERE user_id = ?",
        (user_id,)
    )

    deleted = cursor.rowcount > 0

    conn.commit()
    conn.close()

    return deleted


def get_admin(user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM admins WHERE user_id = ?",
        (user_id,)
    )

    result = cursor.fetchone()
    conn.close()

    return dict(result) if result else None


def get_admins():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM admins
        ORDER BY added_at DESC
    """)

    results = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return results


# ==========================================
#             GENERATED LINKS
# ==========================================

def create_ad_link(original_video_link, created_by):
    token = secrets.token_urlsafe(16)

    created = datetime.now(ZoneInfo(TIMEZONE))
    expires = created + timedelta(days=LINK_EXPIRY_DAYS)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO generated_links (
            token,
            original_video_link,
            created_by,
            created_at,
            expires_at,
            is_active
        )
        VALUES (?, ?, ?, ?, ?, 1)
    """, (
        token,
        original_video_link,
        created.isoformat(timespec="seconds"),
        created.isoformat(timespec="seconds"),
        expires.isoformat(timespec="seconds")
    ))

    conn.commit()
    conn.close()

    return token


def get_ad_link(token):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM generated_links
        WHERE token = ?
    """, (token,))

    result = cursor.fetchone()
    conn.close()

    if not result:
        return None

    data = dict(result)

    if not data["is_active"]:
        return None

    expiry = datetime.fromisoformat(data["expires_at"])

    if datetime.now(ZoneInfo(TIMEZONE)) > expiry:
        return None

    return data


def delete_ad_link(token):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE generated_links
        SET is_active = 0
        WHERE token = ?
    """, (token,))

    deleted = cursor.rowcount > 0

    conn.commit()
    conn.close()

    return deleted


def get_generated_links(limit=50, offset=0):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM generated_links
        ORDER BY id DESC
        LIMIT ? OFFSET ?
    """, (limit, offset))

    results = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return results


# ==========================================
#                  LINK CLICKS
# ==========================================

def record_click(token, user_id):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO link_clicks (
                token,
                user_id,
                clicked_at
            )
            VALUES (?, ?, ?)
        """, (
            token,
            user_id,
            current_time()
        ))

        conn.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        conn.close()


def get_link_clicks(token):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM link_clicks
        WHERE token = ?
    """, (token,))

    result = cursor.fetchone()
    conn.close()

    return result["total"]


# ==========================================
#           VERIFIED AD COMPLETIONS
# ==========================================

def record_verified_completion(
    token,
    user_id,
    verification_id,
    network_event_id=None
):
    """
    Call this function ONLY after the backend
    has verified a genuine ad-network event.

    Never call it using a frontend-only signal.
    """

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO ad_completions (
                token,
                user_id,
                verification_id,
                network_event_id,
                status,
                completed_at
            )
            VALUES (?, ?, ?, ?, 'verified', ?)
        """, (
            token,
            user_id,
            verification_id,
            network_event_id,
            current_time()
        ))

        conn.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        conn.close()


def has_verified_completion(token, user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id FROM ad_completions
        WHERE token = ?
        AND user_id = ?
        AND status = 'verified'
        LIMIT 1
    """, (
        token,
        user_id
    ))

    result = cursor.fetchone()
    conn.close()

    return result is not None


# ==========================================
#                  STATISTICS
# ==========================================

def get_statistics():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*) FROM generated_links
        WHERE is_active = 1
    """)
    active_links = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM generated_links")
    total_links = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM link_clicks")
    total_clicks = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*) FROM ad_completions
        WHERE status = 'verified'
    """)
    verified_ads = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM admins")
    total_admins = cursor.fetchone()[0]

    conn.close()

    return {
        "total_users": total_users,
        "active_links": active_links,
        "total_links": total_links,
        "total_clicks": total_clicks,
        "verified_ads": verified_ads,
        "total_admins": total_admins
    }


# ==========================================
#              DATABASE STARTUP
# ==========================================

if __name__ == "__main__":
    init_database()
    print("Database initialized successfully!")
