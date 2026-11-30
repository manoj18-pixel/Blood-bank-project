"""JSON endpoint for the in-app AI assistant widget."""

from flask import Blueprint, jsonify, request
from flask_limiter.util import get_remote_address

from app.extensions import limiter
from app.services.ai import MAX_MESSAGE_LENGTH, ask

bp = Blueprint("ai", __name__)


@bp.post("/ai/chat")
@limiter.limit("20 per minute", key_func=get_remote_address)
def chat():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message") or "").strip()

    if not message:
        return jsonify({"error": "Please type a message."}), 400
    if len(message) > MAX_MESSAGE_LENGTH:
        return jsonify({"error": f"Messages must be under {MAX_MESSAGE_LENGTH} characters."}), 400

    return jsonify(ask(message))
