import os
import secrets
import logging

from flask import Flask, request, jsonify

from database import (
    init_database,
    get_ad_link,
    record_click,
    has_verified_completion,
)

app = Flask(__name__)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ==========================================
#                 HOME
# ==========================================

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "online",
        "service": "Telegram Ad System API"
    })


# ==========================================
#              LINK INFORMATION
# ==========================================

@app.route("/api/link/<token>", methods=["GET"])
def link_information(token):
    link = get_ad_link(token)

    if not link:
        return jsonify({
            "success": False,
            "message": "Link is invalid, expired or disabled."
        }), 404

    return jsonify({
        "success": True,
        "token": token,
        "ad_required": True
    })


# ==========================================
#                RECORD CLICK
# ==========================================

@app.route("/api/click", methods=["POST"])
def register_click():
    data = request.get_json(silent=True) or {}

    token = data.get("token")
    user_id = data.get("user_id")

    if not token or not user_id:
        return jsonify({
            "success": False,
            "message": "Token and Telegram user ID are required."
        }), 400

    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Invalid user ID."
        }), 400

    link = get_ad_link(token)

    if not link:
        return jsonify({
            "success": False,
            "message": "Invalid or expired link."
        }), 404

    record_click(token, user_id)

    return jsonify({
        "success": True,
        "message": "Click recorded."
    })


# ==========================================
#             CHECK UNLOCK STATUS
# ==========================================

@app.route("/api/unlock-status", methods=["POST"])
def unlock_status():
    data = request.get_json(silent=True) or {}

    token = data.get("token")
    user_id = data.get("user_id")

    if not token or not user_id:
        return jsonify({
            "success": False,
            "message": "Token and user ID are required."
        }), 400

    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Invalid user ID."
        }), 400

    link = get_ad_link(token)

    if not link:
        return jsonify({
            "success": False,
            "message": "Invalid or expired link."
        }), 404

    verified = has_verified_completion(token, user_id)

    if not verified:
        return jsonify({
            "success": True,
            "unlocked": False
        })

    return jsonify({
        "success": True,
        "unlocked": True,
        "video_available": True
    })


# ==========================================
#              GET VIDEO LINK
# ==========================================

@app.route("/api/video-link", methods=["POST"])
def get_video_link():
    data = request.get_json(silent=True) or {}

    token = data.get("token")
    user_id = data.get("user_id")

    if not token or not user_id:
        return jsonify({
            "success": False,
            "message": "Token and user ID are required."
        }), 400

    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Invalid user ID."
        }), 400

    link = get_ad_link(token)

    if not link:
        return jsonify({
            "success": False,
            "message": "Invalid or expired link."
        }), 404

    if not has_verified_completion(token, user_id):
        return jsonify({
            "success": False,
            "message": "Complete the required ad first."
        }), 403

    return jsonify({
        "success": True,
        "video_link": link["original_video_link"]
    })


# ==========================================
#          AD NETWORK WEBHOOK PLACEHOLDER
# ==========================================

@app.route("/api/ad-webhook", methods=["POST"])
def ad_webhook():
    """
    Ad network integration will be added here.

    Do not accept completion just because the browser
    sends an "ad completed" message.

    This endpoint must verify the ad network's genuine
    server-side callback/signature before unlocking videos.
    """

    return jsonify({
        "success": False,
        "message": "Ad network verification is not configured."
    }), 501


# ==========================================
#                START SERVER
# ==========================================

if __name__ == "__main__":
    init_database()

    port = int(os.environ.get("PORT", 5000))

    app.run(
        host="0.0.0.0",
        port=port,
        debug=False
    )
