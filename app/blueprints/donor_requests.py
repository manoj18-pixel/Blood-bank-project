"""Direct donor request pages and actions."""

from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.forms import DirectDonorRequestForm
from app.models import DonorRequest, User
from app.services import donor_requests as donor_request_service
from app.services.messaging import is_configured

bp = Blueprint("donor_requests", __name__)


@bp.get("/")
@login_required
def index():
    incoming = (
        DonorRequest.query.filter_by(donor_id=current_user.id)
        .order_by(DonorRequest.created_at.desc())
        .all()
    )
    outgoing = (
        DonorRequest.query.filter_by(requester_id=current_user.id)
        .order_by(DonorRequest.created_at.desc())
        .all()
    )
    return render_template(
        "donor_requests/index.html",
        incoming=incoming,
        outgoing=outgoing,
        form=DirectDonorRequestForm(),
    )


@bp.post("/to/<int:donor_id>")
@login_required
def send(donor_id):
    donor = db.get_or_404(User, donor_id)
    form = DirectDonorRequestForm()
    if not form.validate_on_submit():
        for errors in form.errors.values():
            for error in errors:
                flash(error, "danger")
        return redirect(url_for("donors.show", donor_id=donor_id))

    try:
        donor_request_service.send_direct_request(
            donor,
            current_user,
            form.blood_group.data,
            form.hospital_name.data,
            form.city.data,
            form.message.data,
        )
    except donor_request_service.WorkflowError as exc:
        flash(str(exc), "danger")
    else:
        sms_note = (
            "The donor has been notified by SMS."
            if is_configured()
            else "An SMS preview was recorded (add Twilio keys for real delivery)."
        )
        flash(
            f"Donation request sent. {sms_note} The donor will reply with "
            "'I Will Help' if they can.",
            "success",
        )
    return redirect(url_for("donor_requests.index"))


@bp.post("/<int:request_id>/accept")
@login_required
def accept(request_id):
    donor_request = db.get_or_404(DonorRequest, request_id)
    try:
        donor_request_service.respond(donor_request, current_user, True)
    except PermissionError:
        abort(403)
    except donor_request_service.WorkflowError as exc:
        flash(str(exc), "danger")
    else:
        sms_note = (
            "by in-app alert and SMS"
            if is_configured()
            else "by in-app alert (SMS preview recorded)"
        )
        flash(
            f"You replied 'I Will Help'. Your contact number has been shared {sms_note}.",
            "success",
        )
    return redirect(url_for("donor_requests.index"))


@bp.post("/<int:request_id>/decline")
@login_required
def decline(request_id):
    donor_request = db.get_or_404(DonorRequest, request_id)
    try:
        donor_request_service.respond(donor_request, current_user, False)
    except PermissionError:
        abort(403)
    except donor_request_service.WorkflowError as exc:
        flash(str(exc), "danger")
    else:
        flash("You declined this donation request.", "info")
    return redirect(url_for("donor_requests.index"))
