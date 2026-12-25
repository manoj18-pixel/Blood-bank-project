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
    )
