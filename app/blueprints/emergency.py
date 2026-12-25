"""Public emergency alert form."""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_limiter.util import get_remote_address

from app.extensions import limiter
from app.forms import EmergencyForm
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
        form.full_name.data, form.phone.data, form.hospital_name.data
    )
    if info["preview"]:
        flash(
            f"Emergency alert #{alert.id} sent to {info['admins']} admin(s). "
            "SMS is in preview mode (Twilio not configured). "
            "If this is life-threatening, call an ambulance immediately.",
            "info",
        )
    else:
        flash(
            f"Emergency alert #{alert.id} sent to {info['admins']} admin(s). "
            "If this is life-threatening, call an ambulance immediately.",
            "success",
        )
    return redirect(target)
