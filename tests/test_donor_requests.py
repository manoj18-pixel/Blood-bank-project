"""Direct donor request workflow and contact-sharing tests."""

from datetime import date, timedelta

import pytest

from app.extensions import db
from app.models import DonorRequest, DonorResponse, Notification
from app.services.messaging import (
    direct_request_accepted_text,
    direct_request_text,
    request_created_text,
)


@pytest.fixture(autouse=True)
def no_twilio(app):
    app.config.update(
        TWILIO_ACCOUNT_SID=None,
        TWILIO_AUTH_TOKEN=None,
        TWILIO_FROM_NUMBER=None,
        TWILIO_WHATSAPP_NUMBER=None,
    )


def direct_payload(**overrides):
    payload = {
        "blood_group": "A+",
        "hospital_name": "Sassoon Hospital",
        "city": "Pune",
        "message": "Need this urgently",
    }
    payload.update(overrides)
    return payload


def make_pair(make_user):
    requester = make_user(
        email="seeker@example.com",
        phone="9444444444",
        blood_group="A+",
        is_donor=False,
        full_name="Ravi Seeker",
    )
    donor = make_user(
        email="helper@example.com",
        phone="9222222222",
        blood_group="O-",
        full_name="Asha Helper",
    )
    return requester, donor


def test_donor_requests_requires_login(client):
    response = client.get("/donor-requests/")

    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_donor_profile_has_direct_request_form(client, make_user, login_as):
    requester, donor = make_pair(make_user)
    login_as(client, requester.email)

    response = client.get(f"/donors/{donor.id}")

    assert response.status_code == 200
    assert b"I Will Help" in response.data
    assert b"Send request to donor" in response.data
    assert donor.phone.encode() not in response.data


def test_send_direct_request_creates_pending_request_and_notifies_donor(
    client, make_user, login_as, caplog
):
    requester, donor = make_pair(make_user)
    login_as(client, requester.email)

    import logging

    with caplog.at_level(logging.INFO):
        response = client.post(
            f"/donor-requests/to/{donor.id}",
            data=direct_payload(),
            follow_redirects=True,
        )

    assert response.status_code == 200
    item = DonorRequest.query.filter_by(
        donor_id=donor.id, requester_id=requester.id
    ).one()
    assert item.status == "pending"
    assert item.hospital_name == "Sassoon Hospital"
    assert Notification.query.filter_by(
        user_id=donor.id, type="donor_request_received"
    ).count() == 1
    assert "9222222222" in caplog.text


def test_send_direct_request_sms_text_has_link_and_no_private_numbers(app, make_user):
    requester, donor = make_pair(make_user)
    item = DonorRequest(
        requester_id=requester.id,
        donor_id=donor.id,
        blood_group="A+",
        hospital_name="Sassoon Hospital",
        city="Pune",
        status="pending",
    )
    db.session.add(item)
    db.session.commit()

    body = direct_request_text(item)

    assert "I Will Help" in body
    assert "Sassoon Hospital" in body
    assert requester.phone not in body
    assert donor.phone not in body


def test_incompatible_blood_group_is_rejected(client, make_user, login_as):
    requester, donor = make_pair(make_user)
    donor.blood_group = "B+"
    db.session.commit()
    login_as(client, requester.email)

    response = client.post(
        f"/donor-requests/to/{donor.id}",
        data=direct_payload(),
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"not compatible" in response.data
    assert DonorRequest.query.count() == 0


def test_self_request_is_rejected(client, make_user, login_as):
    requester, _ = make_pair(make_user)
    requester.is_donor = True
    db.session.commit()
    login_as(client, requester.email)

    response = client.post(
        f"/donor-requests/to/{requester.id}",
        data=direct_payload(),
        follow_redirects=True,
    )

    assert b"cannot send a donation request to yourself" in response.data
    assert DonorRequest.query.count() == 0


def test_duplicate_pending_request_is_rejected(client, make_user, login_as):
    requester, donor = make_pair(make_user)
    login_as(client, requester.email)

    client.post(f"/donor-requests/to/{donor.id}", data=direct_payload())
    response = client.post(
        f"/donor-requests/to/{donor.id}",
        data=direct_payload(),
        follow_redirects=True,
    )

    assert b"already have a pending request" in response.data
    assert DonorRequest.query.count() == 1


def test_only_donor_can_accept(client, make_user, login_as):
    requester, donor = make_pair(make_user)
    item = DonorRequest(
        requester_id=requester.id,
        donor_id=donor.id,
        blood_group="A+",
        hospital_name="Sassoon Hospital",
        city="Pune",
        status="pending",
    )
    db.session.add(item)
    db.session.commit()
    login_as(client, requester.email)

    assert client.post(f"/donor-requests/{item.id}/accept").status_code == 403
    db.session.refresh(item)
    assert item.status == "pending"


def test_accept_reveals_phone_and_sends_contact_sms(
    app, client, make_user, login_as, caplog
):
    import logging

    requester, donor = make_pair(make_user)
    item = DonorRequest(
        requester_id=requester.id,
        donor_id=donor.id,
        blood_group="A+",
        hospital_name="Sassoon Hospital",
        city="Pune",
        status="pending",
    )
    db.session.add(item)
    db.session.commit()

    donor_client = app.test_client()
    login_as(donor_client, donor.email)
    with caplog.at_level(logging.INFO):
        response = donor_client.post(
            f"/donor-requests/{item.id}/accept", follow_redirects=True
        )

    assert response.status_code == 200
    db.session.refresh(item)
    assert item.status == "accepted"
    assert item.responded_at is not None
    assert Notification.query.filter_by(
        user_id=requester.id, type="donor_request_accepted"
    ).count() == 1
    assert donor.phone in direct_request_accepted_text(item)
    assert "9444444444" in caplog.text

    # The requester now sees the full donor number on the inbox and directory.
    login_as(client, requester.email)
    inbox = client.get("/donor-requests/")
    assert donor.phone.encode() in inbox.data

    listing = client.get("/donors/?blood_group=A%2B")
    assert donor.phone.encode() in listing.data
    detail = client.get(f"/donors/{donor.id}")
    assert donor.phone.encode() in detail.data


def test_decline_keeps_phone_hidden(app, client, make_user, login_as):
    requester, donor = make_pair(make_user)
    item = DonorRequest(
        requester_id=requester.id,
        donor_id=donor.id,
        blood_group="A+",
        hospital_name="Sassoon Hospital",
        city="Pune",
        status="pending",
    )
    db.session.add(item)
    db.session.commit()

    donor_client = app.test_client()
    login_as(donor_client, donor.email)
    response = donor_client.post(
        f"/donor-requests/{item.id}/decline", follow_redirects=True
    )

    assert response.status_code == 200
    db.session.refresh(item)
    assert item.status == "declined"
    assert Notification.query.filter_by(
        user_id=requester.id, type="donor_request_declined"
    ).count() == 1

    login_as(client, requester.email)
    detail = client.get(f"/donors/{donor.id}")
    assert donor.phone.encode() not in detail.data


def test_respond_twice_is_rejected(client, make_user, login_as):
    requester, donor = make_pair(make_user)
    item = DonorRequest(
        requester_id=requester.id,
        donor_id=donor.id,
        blood_group="A+",
        hospital_name="Sassoon Hospital",
        city="Pune",
        status="accepted",
    )
    db.session.add(item)
    db.session.commit()

    login_as(client, donor.email)
    response = client.post(
        f"/donor-requests/{item.id}/accept", follow_redirects=True
    )

    assert b"already responded" in response.data


def test_accepted_offer_also_reveals_phone(client, make_user, make_request, login_as):
    requester, donor = make_pair(make_user)
    blood_request = make_request(requester, blood_group="A+")
    db.session.add(
        DonorResponse(
            request_id=blood_request.id,
            donor_id=donor.id,
            status="accepted",
        )
    )
    db.session.commit()

    login_as(client, requester.email)
    detail = client.get(f"/donors/{donor.id}")

    assert donor.phone.encode() in detail.data
    assert b"contact shared" in client.get("/donors/?blood_group=A%2B").data


def test_request_created_sms_text_uses_registered_number(app, make_user, make_request):
    requester, _ = make_pair(make_user)
    blood_request = make_request(requester, blood_group="A+")

    body = request_created_text(blood_request)

    assert "A+" in body
    assert "now live" in body
    assert requester.phone not in body
    assert "/requests/" in body
