"""SMS / WhatsApp reminder delivery.

Uses Twilio when credentials are configured. Without credentials the service
runs in preview mode: messages are logged and reported as ``preview`` instead of
being sent, so the full admin flow can be tested for free.

Privacy rule: a broadcast never contains the requester's phone number, patient
name or address — only public request facts and a link back to the site.
"""

import base64
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from flask import current_app, has_request_context, url_for

from app.services.ai import compose_reminder
from app.services.matching import find_matching_donors

CHANNELS = ("sms", "whatsapp")
_PHONE_RE = re.compile(r"^\+?[0-9]{8,15}$")


def is_configured() -> bool:
    config = current_app.config
    return bool(
        config.get("TWILIO_ACCOUNT_SID")
        and config.get("TWILIO_AUTH_TOKEN")
        and config.get("TWILIO_FROM_NUMBER")
    )


def _clean_number(value: str) -> str | None:
    number = re.sub(r"[^\d+]", "", (value or "").strip())
    if not _PHONE_RE.match(number):
        return None
    if number.startswith("+"):
        return number
    if len(number) == 10:
        return "+91" + number
    return "+" + number


def _link_for(request_id: int) -> str:
    if has_request_context():
        return url_for("requests.detail", request_id=request_id, _external=True)
    base = current_app.config.get("SITE_URL", "").rstrip("/")
    return f"{base}/requests/{request_id}"


def reminder_text(blood_request, channel: str = "sms") -> str:
    """Build the reminder body from public request facts only."""
    link = _link_for(blood_request.id)
    details = {
        "link": link,
        "blood_group": blood_request.blood_group,
        "city": blood_request.city,
        "hospital": blood_request.hospital_name,
    }
    crafted = compose_reminder(details)
    if crafted:
        return crafted

    need_by = blood_request.needed_by.strftime("%d %b")
    return (
        f"BloodLink: {blood_request.blood_group} is needed in {blood_request.city} "
        f"by {need_by} at {blood_request.hospital_name}. You are a compatible, "
        f"available donor. Open {link} to offer help. Reply STOP to opt out."
    )


def _donor_request_link() -> str:
    if has_request_context():
        return url_for("donor_requests.index", _external=True)
    base = current_app.config.get("SITE_URL", "").rstrip("/")
    return f"{base}/donor-requests/"


def request_created_text(blood_request) -> str:
    """Confirmation sent to the requester's registered mobile number."""
    return (
        f"BloodLink: Your {blood_request.blood_group} request in "
        f"{blood_request.city} is now live. We will message you when a donor "
        f"offers help. Open {_link_for(blood_request.id)}. Reply STOP to opt out."
    )


def notify_request_created(blood_request, requester) -> dict:
    """SMS a new request confirmation to the registered mobile number."""
    return send_text(requester.phone, request_created_text(blood_request), "sms")


def direct_request_text(donor_request) -> str:
    """Tell the chosen donor that someone asked them directly for help."""
    return (
        f"BloodLink: {donor_request.requester.full_name} needs "
        f"{donor_request.blood_group} at {donor_request.hospital_name}, "
        f"{donor_request.city}. Open {_donor_request_link()} and reply "
        "'I Will Help' if you can."
    )


def notify_direct_request(donor_request) -> dict:
    return send_text(donor_request.donor.phone, direct_request_text(donor_request), "sms")


def direct_request_accepted_text(donor_request) -> str:
    """Share the donor's contact number with the requester after acceptance."""
    donor = donor_request.donor
    return (
        f"BloodLink: {donor.full_name} ({donor.blood_group}) will help with your "
        f"{donor_request.blood_group} request at {donor_request.hospital_name}. "
        f"Donor contact: {donor.phone}. Open {_donor_request_link()}."
    )


def notify_direct_request_accepted(donor_request) -> dict:
    return send_text(
        donor_request.requester.phone,
        direct_request_accepted_text(donor_request),
        "sms",
    )


def send_text(to: str, body: str, channel: str = "sms") -> dict:
    """Send one message. Returns a status dictionary, never raises."""
    if channel not in CHANNELS:
        return {"status": "invalid", "error": "Unknown channel"}

    number = _clean_number(to)
    if not number:
        return {"status": "invalid", "error": "Invalid phone number"}

    if not is_configured():
        current_app.logger.info(
            "Preview %s to %s: %s", channel, number, body
        )
        return {"status": "preview", "to": number}

    config = current_app.config
    sid = config["TWILIO_ACCOUNT_SID"]
    token = config["TWILIO_AUTH_TOKEN"]
    sender = config["TWILIO_FROM_NUMBER"]
    if channel == "whatsapp":
        sender = config.get("TWILIO_WHATSAPP_NUMBER") or f"whatsapp:{sender}"
        recipient = f"whatsapp:{number}"
    else:
        recipient = number

    url = (
        "https://api.twilio.com/2010-04-01/Accounts/"
        f"{urllib.parse.quote(sid, safe='')}/Messages.json"
    )
    credentials = base64.b64encode(f"{sid}:{token}".encode()).decode()
    payload = urllib.parse.urlencode(
        {"To": recipient, "From": sender, "Body": body}
    ).encode()
    request = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Authorization": f"Basic {credentials}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
        return {"status": data.get("status", "queued"), "sid": data.get("sid"), "to": number}
    except urllib.error.HTTPError as error:
        current_app.logger.warning("Twilio rejected %s: %s", channel, error.code)
        return {"status": "failed", "error": str(error), "to": number}
    except (urllib.error.URLError, ValueError, TypeError) as error:
        current_app.logger.warning("Twilio unavailable: %s", error)
        return {"status": "failed", "error": str(error), "to": number}


def broadcast_reminder(blood_request, channel: str = "sms") -> dict:
    """Remind compatible, available donors about an active request."""
    if channel not in CHANNELS:
        return {"channel": channel, "attempted": 0, "sent": 0, "results": []}
    if not blood_request.is_active_request:
        return {"channel": channel, "attempted": 0, "sent": 0, "results": []}

    body = reminder_text(blood_request, channel)
    limit = int(current_app.config.get("REMINDER_BATCH_LIMIT", 20))
    seen: set[int] = set()
    results: list[dict] = []

    for match in find_matching_donors(blood_request, include_unavailable=False):
        donor = match["donor"]
        if donor.id in seen or not match.get("eligible") or not donor.is_available:
            continue
        if not donor.phone:
            continue
        seen.add(donor.id)
        if len(results) >= limit:
            break
        result = send_text(donor.phone, body, channel)
        result["donor"] = donor.full_name
        results.append(result)

    delivered = sum(1 for item in results if item["status"] not in {"failed", "invalid"})
    return {
        "channel": channel,
        "attempted": len(results),
        "delivered": delivered,
        "preview": is_configured() is False,
        "results": results,
    }
