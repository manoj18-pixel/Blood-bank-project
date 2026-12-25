"""Emergency alerts and administrator-to-user messaging."""

from app.extensions import db
from app.models import AdminMessage, EmergencyAlert, User
from app.services.audit import log_action
from app.services.messaging import _clean_number, is_configured, send_text
from app.services.notifications import notify
from app.utils.time import utcnow


def emergency_text(alert: EmergencyAlert, message: str = "") -> str:
    """SMS body sent to admins when an emergency alert is submitted."""
    lines = [
        "BloodLink EMERGENCY ALERT",
        f"Name: {alert.full_name}",
        f"Phone: {alert.phone}",
        f"Hospital: {alert.hospital_name}",
    ]
    if message:
        lines.append(f"Message: {message[:200]}")
    lines.append("Review in Admin -> Emergency alerts.")
    return "\n".join(lines)


def create_emergency_alert(
    full_name: str, phone: str, hospital_name: str, message: str = ""
) -> tuple[EmergencyAlert, dict]:
    """Store a public emergency alert and notify all active admins."""
    message = (message or "").strip()
    alert = EmergencyAlert(
        full_name=full_name.strip(),
        phone=phone.strip(),
        hospital_name=hospital_name.strip(),
        status="new",
    )
    db.session.add(alert)
    db.session.flush()

    admins = User.query.filter(User.role == "admin", User.status == "active").all()
    text = (
        f"{alert.full_name} reported an emergency at {alert.hospital_name}. "
        f"Phone: {alert.phone}."
    )
    if message:
        text += f" Message: {message[:300]}"
    normalized = _clean_number(alert.phone)
    sms_body = emergency_text(alert, message)
    for admin in admins:
        notify(
            admin.id,
            "emergency_alert",
            "Emergency alert received",
            text,
            link="/admin/emergency",
            commit=False,
        )
        if normalized and admin.phone and admin.phone != "0000000000":
            send_text(admin.phone, sms_body, "sms")

    log_action(
        None,
        "emergency_alert",
        f"alert:{alert.id}",
        f"{alert.hospital_name}:{alert.full_name}" + (f":msg={message[:60]}" if message else ""),
    )
    return alert, {"admins": len(admins), "preview": not is_configured(), "message": message}


def send_admin_message(
    sender: User,
    title: str,
    body: str,
    channel: str = "in_app",
    recipient_id: int | None = None,
    alert: EmergencyAlert | None = None,
) -> dict:
    """Deliver an admin message to a user, all users, or an emergency contact."""
    channel = channel if channel in {"in_app", "sms", "whatsapp"} else "in_app"
    target_phone = None
    audience = "user"

    if alert is not None:
        audience = "emergency"
        target_phone = alert.phone
        users = []
        matched = User.query.filter(User.phone == alert.phone).first()
        if matched:
            users = [matched]
        sms_recipient = alert.phone
    elif recipient_id:
        recipient = db.get_or_404(User, recipient_id)
        users = [recipient]
        sms_recipient = recipient.phone
    else:
        audience = "all"
        users = User.query.filter(User.status == "active").all()
        sms_recipient = None

    record = AdminMessage(
        sender_id=sender.id,
        recipient_id=users[0].id if audience == "user" and users else None,
        target_phone=target_phone,
        audience=audience,
        title=title.strip(),
        body=body.strip(),
        channel=channel,
        recipients_count=len(users) if audience != "emergency" else 1,
    )
    db.session.add(record)

    for user in users:
        notify(
            user.id,
            "admin_message",
            record.title,
            record.body,
            link="/notifications/",
            commit=False,
        )

    delivered = 0
    if channel in {"sms", "whatsapp"} and sms_recipient:
        result = send_text(sms_recipient, record.body, channel)
        if result.get("status") not in {"failed", "invalid"}:
            delivered = 1
            if audience == "emergency":
                alert.status = "contacted"
                alert.handled_by = sender.id

    db.session.flush()
    log_action(
        sender.id,
        "send_admin_message",
        f"message:{record.id}",
        f"{audience}:{channel}:{record.recipients_count}",
    )
    return {
        "record": record,
        "recipients": record.recipients_count,
        "delivered": delivered,
        "preview": channel in {"sms", "whatsapp"} and not is_configured(),
    }


def resolve_alert(alert: EmergencyAlert, admin: User) -> None:
    """Mark an emergency alert as resolved."""
    alert.status = "resolved"
    alert.resolved_at = utcnow()
    alert.handled_by = admin.id
    db.session.flush()
    log_action(admin.id, "resolve_emergency_alert", f"alert:{alert.id}", alert.hospital_name)
