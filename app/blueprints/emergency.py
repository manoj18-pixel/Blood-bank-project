"""Public emergency alert form."""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_limiter.util import get_remote_address

from app.extensions import db, limiter
from app.forms import EmergencyForm
from app.models import AdminMessage, EmergencyAlert
from app.services.alerts import create_emergency_alert

bp = Blueprint("emergency", __name__, url_prefix="/emergency")


@bp.get("/")
def index():
    return render_template("emergency/index.html", form=EmergencyForm())


@bp.post("/")
@limiter.limit("5 per 10 minutes", key_func=get_remote_address)
def submit():
    form = EmergencyForm()
    on_page = request.form.get("source") == "page"
    target = url_for("emergency.index") if on_page else url_for("main.index") + "#emergency"

    if not form.validate_on_submit():
        flash("Please enter a valid phone number, your name, and the hospital name.", "danger")
        return redirect(target)

    alert, info = create_emergency_alert(
        form.full_name.data,
        form.phone.data,
        form.hospital_name.data,
        form.message.data or "",
    )
    return render_template(
        "emergency/submitted.html",
        alert=alert,
        message=info.get("message", ""),
        admins=info["admins"],
        preview=info["preview"],
        replies=[],
    )


@bp.route("/status", methods=["GET", "POST"])
@limiter.limit("10 per minute", key_func=get_remote_address)
def status():
    """Let an emergency submitter check admin replies using alert ID + phone."""
    alert = None
    replies = []
    alert_id = (request.values.get("alert_id") or "").strip()
    phone = (request.values.get("phone") or "").strip()
    if request.method == "POST" or (alert_id and phone):
        if not alert_id.isdigit() or not phone:
            flash("Enter your alert ID and the same phone number you submitted.", "warning")
        else:
            alert = db.session.get(EmergencyAlert, int(alert_id))
            if not alert or alert.phone.strip() != phone.strip():
                alert = None
                flash("No emergency alert found for that ID and phone number.", "danger")
            else:
                replies = (
                    AdminMessage.query.filter(
                        AdminMessage.audience == "emergency",
                        AdminMessage.target_phone == alert.phone,
                        AdminMessage.created_at >= alert.created_at,
                    )
                    .order_by(AdminMessage.created_at.desc())
                    .all()
                )
    return render_template(
        "emergency/status.html",
        alert=alert,
        replies=replies,
        alert_id=alert_id,
        phone=phone,
    )
