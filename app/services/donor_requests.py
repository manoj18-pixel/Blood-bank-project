"""Direct requester-to-donor request workflow.

A requester may pick a compatible donor from the directory and ask them
directly. The donor replies with "I Will Help" (accept) and only then is the
donor's phone number revealed to the requester. Every step creates an in-app
notification and an SMS (preview mode when Twilio is not configured).
"""

from app.extensions import db
from app.models import BloodRequest, DonorRequest, DonorResponse
from app.services.eligibility import eligibility, reason_label
from app.services.matching import donor_can_donate_to
from app.services.messaging import (
    notify_direct_request,
    notify_direct_request_accepted,
)
from app.services.notifications import notify
from app.utils.time import utcnow


class WorkflowError(Exception):
    """A business-rule violation shown to the user."""


def can_view_donor_phone(donor, viewer) -> bool:
    """Phone numbers stay private until a donor agrees to help."""
    if not viewer or not getattr(viewer, "is_authenticated", False):
        return False
    if viewer.id == donor.id:
        return True

    accepted_direct = DonorRequest.query.filter_by(
        donor_id=donor.id, requester_id=viewer.id, status="accepted"
    ).first()
    if accepted_direct:
        return True

    own_request_ids = [
        row[0]
        for row in BloodRequest.query.with_entities(BloodRequest.id)
        .filter_by(requester_id=viewer.id)
        .all()
    ]
    if not own_request_ids:
        return False
    accepted_offer = DonorResponse.query.filter(
        DonorResponse.donor_id == donor.id,
        DonorResponse.request_id.in_(own_request_ids),
        DonorResponse.status.in_(["accepted", "donated"]),
    ).first()
    return accepted_offer is not None


def send_direct_request(
    donor,
    requester,
    blood_group: str,
    hospital_name: str,
    city: str,
    message: str | None = None,
) -> DonorRequest:
    if donor.id == requester.id:
        raise WorkflowError("You cannot send a donation request to yourself.")
    if not donor.is_donor or donor.status != "active":
        raise WorkflowError("This donor is not currently available for donation requests.")
    if not donor_can_donate_to(donor.blood_group, blood_group):
        raise WorkflowError(
            "This donor's blood group is not compatible with the group you need."
        )
    ok, reason = eligibility(donor)
    if not ok:
        raise WorkflowError(
            f"This donor cannot donate right now: {reason_label(reason).lower()}."
        )

    duplicate = DonorRequest.query.filter_by(
        donor_id=donor.id, requester_id=requester.id, status="pending"
    ).first()
    if duplicate:
        raise WorkflowError("You already have a pending request with this donor.")

    donor_request = DonorRequest(
        requester_id=requester.id,
        donor_id=donor.id,
        blood_group=blood_group,
        hospital_name=hospital_name.strip(),
        city=city.strip(),
        message=(message or "").strip() or None,
        status="pending",
    )
    db.session.add(donor_request)
    db.session.flush()

    notify(
        donor.id,
        "donor_request_received",
        "New donation request",
        f"{requester.full_name} needs {blood_group} at {hospital_name}, {city}. "
        "Open Donor requests and reply 'I Will Help' if you can.",
        link="/donor-requests/",
        commit=False,
    )
    notify_direct_request(donor_request)
    db.session.commit()
    return donor_request


def respond(donor_request: DonorRequest, donor, accept: bool) -> None:
    if donor_request.donor_id != donor.id:
        raise PermissionError("Only the requested donor can respond.")
    if donor_request.status != "pending":
        raise WorkflowError("You have already responded to this request.")

    donor_request.status = "accepted" if accept else "declined"
    donor_request.responded_at = utcnow()

    if accept:
        notify(
            donor_request.requester_id,
            "donor_request_accepted",
            "A donor will help — contact shared",
            f"{donor.full_name} ({donor.blood_group}) will help with your "
            f"{donor_request.blood_group} request at {donor_request.hospital_name}. "
            f"Phone: {donor.phone}",
            link="/donor-requests/",
            commit=False,
        )
        notify_direct_request_accepted(donor_request)
    else:
        notify(
            donor_request.requester_id,
            "donor_request_declined",
            "Donor cannot help this time",
            f"{donor.full_name} cannot help with your "
            f"{donor_request.blood_group} request. Try another compatible donor.",
            link="/donor-requests/",
            commit=False,
        )
    db.session.commit()
