"""SMS / WhatsApp reminder tests (preview mode by default)."""

from datetime import date, timedelta

import pytest

from app.models import AuditLog
from app.services.messaging import broadcast_reminder, is_configured, reminder_text, send_text


@pytest.fixture(autouse=True)
def no_twilio(app):
    app.config.update(
        TWILIO_ACCOUNT_SID=None,
        TWILIO_AUTH_TOKEN=None,
        TWILIO_FROM_NUMBER=None,
        TWILIO_WHATSAPP_NUMBER=None,
        REMINDER_BATCH_LIMIT=20,
    )


def test_preview_mode_when_no_credentials(app):
    assert is_configured() is False


def test_reminder_body_has_no_private_contact_details(app, make_user, make_request):
    requester = make_user(
        email="requester@example.com",
        phone="9111111111",
        blood_group="A+",
        is_donor=False,
        full_name="Requester One",
    )
    donor = make_user(
        email="donor@example.com",
        phone="9222222222",
        blood_group="O-",
        full_name="Donor One",
    )
    blood_request = make_request(
        requester,
        patient_name="Secret Patient",
        contact_phone="9333333333",
        address="77 Hidden Street",
    )

    body = reminder_text(blood_request)

    assert blood_request.blood_group in body
    assert str(blood_request.id) in body
    assert "Secret Patient" not in body
    assert "9333333333" not in body
    assert "77 Hidden Street" not in body
    assert donor.phone not in body


def test_broadcast_reaches_only_compatible_donors(app, make_user, make_request):
    requester = make_user(email="owner2@example.com", phone="9111111111", blood_group="A+", is_donor=False)
    compatible = make_user(
        email="good@example.com", phone="9222222222", blood_group="O-", full_name="Good Donor"
    )
    incompatible = make_user(
        email="bad@example.com", phone="9333333333", blood_group="B+", full_name="Bad Donor"
    )
    blood_request = make_request(requester)

    result = broadcast_reminder(blood_request, "sms")

    assert result["preview"] is True
    assert result["attempted"] == 1
    assert result["delivered"] == 1
    assert result["results"][0]["donor"] == compatible.full_name
    assert incompatible.full_name not in [item["donor"] for item in result["results"]]


def test_unavailable_and_cooling_down_donors_are_skipped(app, make_user, make_request):
    requester = make_user(email="owner3@example.com", phone="9111111111", blood_group="A+", is_donor=False)
    make_user(
        email="away@example.com",
        phone="9222222222",
        blood_group="O-",
        is_available=False,
    )
    make_user(
        email="recent@example.com",
        phone="9333333333",
        blood_group="O-",
        last_donation_date=date.today() - timedelta(days=10),
    )
    blood_request = make_request(requester)

    result = broadcast_reminder(blood_request, "whatsapp")

    assert result["channel"] == "whatsapp"
    assert result["attempted"] == 0


def test_inactive_request_is_not_broadcast(app, make_user, make_request):
    requester = make_user(email="owner4@example.com", phone="9111111111", blood_group="A+", is_donor=False)
    make_user(email="helper@example.com", phone="9222222222", blood_group="O-")
    blood_request = make_request(requester, status="fulfilled")

    assert broadcast_reminder(blood_request)["attempted"] == 0


def test_invalid_channel_is_rejected():
    assert send_text("9222222222", "hello", "carrier-pigeon")["status"] == "invalid"
    assert send_text("not-a-phone", "hello")["status"] == "invalid"


def test_admin_only_reminder_page(client, make_user, login_as):
    make_user(email="member@example.com", role="user")
    login_as(client, "member@example.com")

    assert client.get("/admin/reminders").status_code == 403


def test_admin_can_send_preview_reminder(client, make_user, make_request, login_as, app):
    make_user(email="boss@example.com", role="admin", blood_group="B+")
    requester = make_user(email="requester5@example.com", phone="9111111111", blood_group="A+", is_donor=False)
    make_user(email="helper5@example.com", phone="9222222222", blood_group="O-")
    blood_request = make_request(requester)
    login_as(client, "boss@example.com")

    response = client.post(
        f"/admin/reminders/{blood_request.id}/send",
        data={"channel": "sms"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Preview mode" in response.data
    with app.app_context():
        assert AuditLog.query.filter_by(action="send_ai_reminder").count() == 1


def test_reminder_page_shows_active_requests(client, make_user, make_request, login_as):
    make_user(email="boss2@example.com", role="admin", blood_group="B+")
    requester = make_user(email="requester6@example.com", phone="9111111111", blood_group="A+", is_donor=False)
    make_request(requester)
    login_as(client, "boss2@example.com")

    response = client.get("/admin/reminders")

    assert response.status_code == 200
    assert b"AI reminders" in response.data
    assert b"SMS" in response.data
    assert b"WhatsApp" in response.data
