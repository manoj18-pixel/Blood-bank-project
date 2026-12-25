"""Administrator console."""

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user
from sqlalchemy import or_

from app.constants import REQUEST_STATUSES
from app.extensions import db
from app.forms import AdminMessageForm
from app.models import (
    AdminMessage,
    AuditLog,
    BloodRequest,
    Donation,
    DonorResponse,
    EmergencyAlert,
    User,
)
from app.services.alerts import resolve_alert, send_admin_message
from app.services.audit import log_action
from app.services.messaging import CHANNELS, broadcast_reminder, is_configured
from app.services.notifications import notify
from app.utils.decorators import admin_required
from app.utils.time import utcnow

bp = Blueprint("admin", __name__)


@bp.get("/")
@admin_required
def index():
    stats = {
        "users": User.query.count(),
        "donors": User.query.filter(User.is_donor.is_(True)).count(),
        "open_requests": BloodRequest.query.filter_by(status="open").count(),
        "matched_requests": BloodRequest.query.filter_by(status="matched").count(),
        "fulfilled": BloodRequest.query.filter_by(status="fulfilled").count(),
        "donations": Donation.query.count(),
    }
    stats["fulfilment_rate"] = (
        round(stats["fulfilled"] * 100 / stats["donations"], 1)
        if stats["donations"]
        else 0
    )
    recent_users = User.query.order_by(User.created_at.desc()).limit(5).all()
    recent_requests = (
        BloodRequest.query.order_by(BloodRequest.created_at.desc()).limit(5).all()
    )
    recent_audit = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(8).all()
    return render_template(
        "admin/index.html",
        stats=stats,
        recent_users=recent_users,
        recent_requests=recent_requests,
        recent_audit=recent_audit,
    )


@bp.get("/users")
@admin_required
def users():
    search = (request.args.get("q") or "").strip()
    page = request.args.get("page", 1, type=int)
    query = User.query
    if search:
        like = f"%{search.lower()}%"
        query = query.filter(
            or_(
                User.full_name.ilike(like),
                User.email.ilike(like),
                User.city.ilike(like),
            )
        )
    pagination = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=current_app.config["PER_PAGE"], error_out=False
    )
    return render_template(
        "admin/users.html", pagination=pagination, search=search
    )


@bp.post("/users/<int:user_id>/suspend")
@admin_required
def suspend_user(user_id):
    user = db.get_or_404(User, user_id)
    if user.id == current_user.id:
        flash("You cannot suspend your own account.", "danger")
        return redirect(url_for("admin.users"))

    if user.status == "suspended":
        user.status = "active"
        action = "reactivate_user"
        flash(f"{user.full_name} has been reactivated.", "success")
    else:
        user.status = "suspended"
        action = "suspend_user"
        # A suspended donor can no longer fulfil their outstanding offers, so
        # withdraw them and let the affected requesters know.
        open_offers = DonorResponse.query.filter_by(
            donor_id=user.id, status="offered"
        ).all()
        for offer in open_offers:
            offer.status = "withdrawn"
            notify(
                offer.request.requester_id,
                "offer_withdrawn",
                "Donor offer withdrawn",
                f"{user.full_name} is no longer available to help with the "
                f"request for {offer.request.patient_name}.",
                link=f"/requests/{offer.request_id}",
                commit=False,
            )
        flash(f"{user.full_name} has been suspended.", "info")

    db.session.flush()
    log_action(current_user.id, action, f"user:{user.id}", user.email)
    notify(
        user.id,
        "account_status",
        "Account status updated",
        "Your account status was updated by an administrator. "
        "Please contact support if you have questions.",
        link=None,
        commit=True,
    )
    return redirect(url_for("admin.users"))


@bp.post("/users/<int:user_id>/verify")
@admin_required
def verify_user(user_id):
    user = db.get_or_404(User, user_id)
    user.email_verified = True
    db.session.flush()
    log_action(current_user.id, "verify_user", f"user:{user.id}", user.email)
    flash(f"{user.full_name}'s email has been marked verified.", "success")
    return redirect(url_for("admin.users"))


@bp.get("/requests")
@admin_required
def requests():
    status = (request.args.get("status") or "").strip()
    page = request.args.get("page", 1, type=int)
    query = BloodRequest.query
    if status in REQUEST_STATUSES:
        query = query.filter(BloodRequest.status == status)
    pagination = query.order_by(BloodRequest.created_at.desc()).paginate(
        page=page, per_page=current_app.config["PER_PAGE"], error_out=False
    )
    return render_template(
        "admin/requests.html",
        pagination=pagination,
        status=status,
    )


@bp.get("/reminders")
@admin_required
def reminders():
    active = (
        BloodRequest.query.filter(BloodRequest.status.in_(["open", "matched"]))
        .order_by(BloodRequest.needed_by.asc())
        .all()
    )
    return render_template(
        "admin/reminders.html",
        requests=active,
        messaging_configured=is_configured(),
        channels=CHANNELS,
    )


@bp.post("/reminders/<int:request_id>/send")
@admin_required
def send_reminder(request_id):
    blood_request = db.get_or_404(BloodRequest, request_id)
    channel = (request.form.get("channel") or "sms").strip().lower()
    if channel not in CHANNELS:
        flash("Choose SMS or WhatsApp.", "warning")
        return redirect(url_for("admin.reminders"))
    if not blood_request.is_active_request:
        flash("Only active requests can be reminded.", "warning")
        return redirect(url_for("admin.reminders"))

    result = broadcast_reminder(blood_request, channel)
    log_action(
        current_user.id,
        "send_ai_reminder",
        f"request:{request_id}",
        f"{channel}:{result['delivered']}/{result['attempted']}",
    )
    if result["preview"]:
        flash(
            f"Preview mode: {result['delivered']} {channel.upper()} reminders "
            "ready (add Twilio credentials to deliver them).",
            "info",
        )
    else:
        flash(
            f"Sent {result['delivered']} of {result['attempted']} {channel.upper()} reminders.",
            "success",
        )
    return redirect(url_for("admin.reminders"))


@bp.post("/requests/<int:request_id>/remove")
@admin_required
def remove_request(request_id):
    blood_request = db.get_or_404(BloodRequest, request_id)
    if blood_request.status not in {"open", "matched"}:
        flash("Only open or matched requests can be removed.", "warning")
        return redirect(url_for("admin.requests"))

    blood_request.status = "cancelled"
    db.session.flush()
    log_action(
        current_user.id,
        "remove_request",
        f"request:{blood_request.id}",
        f"{blood_request.blood_group} {blood_request.city}",
    )
    notify(
        blood_request.requester_id,
        "request_removed",
        "Request removed",
        f"Your request for {blood_request.patient_name} was removed by an administrator.",
        link=f"/requests/{blood_request.id}",
        commit=True,
    )
    flash("Request removed.", "success")
    return redirect(url_for("admin.requests"))


@bp.get("/emergency")
@admin_required
def emergency():
    status = (request.args.get("status") or "").strip()
    query = EmergencyAlert.query
    if status in {"new", "contacted", "resolved"}:
        query = query.filter(EmergencyAlert.status == status)
    alerts = query.order_by(EmergencyAlert.created_at.desc()).limit(100).all()
    counts = {
        s: EmergencyAlert.query.filter_by(status=s).count()
        for s in ("new", "contacted", "resolved")
    }
    return render_template(
        "admin/emergency.html",
        alerts=alerts,
        status=status,
        counts=counts,
    )


@bp.post("/emergency/<int:alert_id>/resolve")
@admin_required
def resolve_emergency(alert_id):
    alert = db.get_or_404(EmergencyAlert, alert_id)
    if alert.status == "resolved":
        flash("This emergency alert is already resolved.", "info")
    else:
        resolve_alert(alert, current_user)
        flash(f"Emergency alert #{alert.id} marked as resolved.", "success")
    return redirect(url_for("admin.emergency"))


@bp.route("/emergency/<int:alert_id>/reply", methods=["GET", "POST"])
@admin_required
def reply_emergency(alert_id):
    alert = db.get_or_404(EmergencyAlert, alert_id)
    form = AdminMessageForm()
    form.recipient_id.choices = [(0, "All active users")]
    form.recipient_id.data = 0
    if form.validate_on_submit():
        result = send_admin_message(
            current_user,
            form.title.data,
            form.body.data,
            form.channel.data,
            alert=alert,
        )
        if result["preview"]:
            flash(
                "Reply saved. SMS/WhatsApp is in preview mode (Twilio not configured); "
                f"{result['delivered']} message queued in preview.",
                "info",
            )
        else:
            flash(f"Reply sent to {alert.phone}.", "success")
        return redirect(url_for("admin.emergency"))
    return render_template("admin/emergency_reply.html", alert=alert, form=form)


@bp.route("/messages", methods=["GET", "POST"])
@admin_required
def messages():
    form = AdminMessageForm()
    users = User.query.filter(User.status == "active").order_by(User.full_name.asc()).all()
    form.recipient_id.choices = [(0, "All active users")] + [
        (u.id, f"{u.full_name} ({u.blood_group}, {u.city})") for u in users
    ]
    if form.validate_on_submit():
        result = send_admin_message(
            current_user,
            form.title.data,
            form.body.data,
            form.channel.data,
            recipient_id=form.recipient_id.data or None,
        )
        if result["preview"]:
            flash(
                f"Message saved and delivered in-app to {result['recipients']} user(s). "
                "SMS/WhatsApp is in preview mode (Twilio not configured).",
                "info",
            )
        else:
            flash(
                f"Message delivered to {result['recipients']} user(s).",
                "success",
            )
        return redirect(url_for("admin.messages"))

    history = AdminMessage.query.order_by(AdminMessage.created_at.desc()).limit(30).all()
    recent_alerts = EmergencyAlert.query.order_by(
        EmergencyAlert.created_at.desc()
    ).limit(5).all()
    return render_template(
        "admin/messages.html",
        form=form,
        history=history,
        recent_alerts=recent_alerts,
        messaging_configured=is_configured(),
    )
