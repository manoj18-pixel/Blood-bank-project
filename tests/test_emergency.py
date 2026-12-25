"""Emergency alert on the home page and admin messaging."""

import pytest

from app.extensions import db
from app.models import AdminMessage, AuditLog, EmergencyAlert, Notification


@pytest.fixture(autouse=True)
def no_twilio(app):
    app.config["TWILIO_ACCOUNT_SID"] = None
    app.config["TWILIO_AUTH_TOKEN"] = None
    app.config["TWILIO_FROM_NUMBER"] = None


def _admin(make_user):
    return make_user(
        email="admin@example.com",
        full_name="Site Admin",
        phone="9000000001",
        role="admin",
        is_donor=False,
    )


def test_home_page_has_emergency_form_with_ordered_fields(client):
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert 'id="emergency"' in body
    assert "Alert our admins" in body
    assert body.index('id="emergency-phone"') < body.index('id="emergency-name"')
    assert body.index('id="emergency-name"') < body.index('id="emergency-hospital"')


def test_emergency_page_is_public(client):
    resp = client.get("/emergency/")
    assert resp.status_code == 200
    assert b"Send an emergency alert" in resp.data


def test_public_emergency_submission_notifies_admin(client, make_user):
    admin = _admin(make_user)
    resp = client.post(
        "/emergency/",
        data={
            "phone": "9876543210",
            "full_name": "Urgent Person",
            "hospital_name": "City Care Hospital",
            "message": "Need O+ blood urgently",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Alert sent to admin" in resp.data
    assert b"9876543210" in resp.data
    assert b"Urgent Person" in resp.data
    assert b"City Care Hospital" in resp.data
    assert b"Need O+ blood urgently" in resp.data
    assert b"preview mode" in resp.data
    alert = EmergencyAlert.query.one()
    assert alert.phone == "9876543210"
    assert alert.full_name == "Urgent Person"
    assert alert.hospital_name == "City Care Hospital"
    assert alert.status == "new"
    notif = Notification.query.filter_by(user_id=admin.id, type="emergency_alert").one()
    assert "City Care Hospital" in notif.body
    assert "Need O+ blood urgently" in notif.body
    assert notif.link == "/admin/emergency"
    assert AuditLog.query.filter_by(action="emergency_alert").count() == 1


def test_emergency_validation_rejects_bad_input(client, make_user):
    _admin(make_user)
    resp = client.post(
        "/emergency/",
        data={"phone": "abc", "full_name": "A", "hospital_name": ""},
        follow_redirects=True,
    )
    assert b"Please enter a valid phone number" in resp.data
    assert EmergencyAlert.query.count() == 0


def test_admin_emergency_page_requires_admin(client, make_user, login_as):
    user = make_user()
    _admin(make_user)
    assert client.get("/admin/emergency").status_code == 302
    login_as(client, user.email)
    assert client.get("/admin/emergency").status_code == 403


def test_admin_can_resolve_emergency(client, make_user, login_as):
    admin = _admin(make_user)
    login_as(client, admin.email)
    client.post(
        "/emergency/",
        data={"phone": "9876543210", "full_name": "Ravi", "hospital_name": "Sassoon"},
    )
    alert = EmergencyAlert.query.one()
    resp = client.post(f"/admin/emergency/{alert.id}/resolve", follow_redirects=True)
    assert resp.status_code == 200
    db.session.refresh(alert)
    assert alert.status == "resolved"
    assert alert.handled_by == admin.id
    assert AuditLog.query.filter_by(action="resolve_emergency_alert").count() == 1


def test_admin_can_reply_to_emergency(client, make_user, login_as):
    admin = _admin(make_user)
    login_as(client, admin.email)
    client.post(
        "/emergency/",
        data={"phone": "9876543210", "full_name": "Ravi", "hospital_name": "Sassoon"},
    )
    alert = EmergencyAlert.query.one()
    resp = client.post(
        f"/admin/emergency/{alert.id}/reply",
        data={"title": "We received your alert", "body": "An admin will call you.", "channel": "sms"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Reply saved" in resp.data
    db.session.refresh(alert)
    assert alert.status == "contacted"
    msg = AdminMessage.query.one()
    assert msg.audience == "emergency"
    assert msg.target_phone == "9876543210"
    assert msg.channel == "sms"


def test_admin_messages_page_requires_admin(client, make_user, login_as):
    user = make_user()
    _admin(make_user)
    assert client.get("/admin/messages").status_code == 302
    login_as(client, user.email)
    assert client.get("/admin/messages").status_code == 403


def test_admin_message_to_one_user(client, make_user, login_as):
    admin = _admin(make_user)
    user = make_user(email="donor@example.com", phone="9222222222")
    login_as(client, admin.email)
    resp = client.get("/admin/messages")
    assert resp.status_code == 200
    assert b"Send a message" in resp.data
    resp = client.post(
        "/admin/messages",
        data={
            "recipient_id": str(user.id),
            "title": "Donor drive tomorrow",
            "body": "Please consider donating at the camp.",
            "channel": "in_app",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    msg = AdminMessage.query.one()
    assert msg.recipient_id == user.id
    assert msg.audience == "user"
    assert msg.recipients_count == 1
    notif = Notification.query.filter_by(user_id=user.id, type="admin_message").one()
    assert notif.title == "Donor drive tomorrow"
    assert Notification.query.filter_by(user_id=admin.id, type="admin_message").count() == 0
    assert AuditLog.query.filter_by(action="send_admin_message").count() == 1


def test_admin_message_to_all_users(client, make_user, login_as):
    admin = _admin(make_user)
    make_user(email="u1@example.com", phone="9111111111")
    make_user(email="u2@example.com", phone="9333333333")
    login_as(client, admin.email)
    resp = client.post(
        "/admin/messages",
        data={
            "recipient_id": "0",
            "title": "Community notice",
            "body": "BloodLink is free to use.",
            "channel": "sms",
        },
        follow_redirects=True,
    )
    assert b"delivered in-app to 3 user" in resp.data
    msg = AdminMessage.query.one()
    assert msg.audience == "all"
    assert msg.recipients_count == 3
    assert Notification.query.filter_by(type="admin_message").count() == 3
