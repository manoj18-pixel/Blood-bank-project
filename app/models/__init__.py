"""Model package - importing this registers every table with SQLAlchemy."""

from app.models.admin_message import AdminMessage
from app.models.audit_log import AuditLog
from app.models.auth_token import AuthToken
from app.models.emergency_alert import EmergencyAlert
from app.models.blood_request import BloodRequest
from app.models.donation import Donation
from app.models.donor_request import DonorRequest
from app.models.donor_response import DonorResponse
from app.models.hospital_photo import HospitalPhoto
from app.models.notification import Notification
from app.models.user import User

__all__ = [
    "AdminMessage",
    "AuditLog",
    "AuthToken",
    "BloodRequest",
    "Donation",
    "DonorRequest",
    "DonorResponse",
    "EmergencyAlert",
    "HospitalPhoto",
    "Notification",
    "User",
]
