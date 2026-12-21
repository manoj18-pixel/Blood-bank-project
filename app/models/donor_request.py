"""A direct donation request sent by a requester to one chosen donor."""

from app.extensions import db
from app.utils.time import utcnow


class DonorRequest(db.Model):
    __tablename__ = "donor_requests"
    __table_args__ = (
        db.Index("idx_donor_requests_donor", "donor_id", "status"),
        db.Index("idx_donor_requests_requester", "requester_id", "created_at"),
    )

    id = db.Column(db.Integer, primary_key=True)
    requester_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=False
    )
    donor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    blood_group = db.Column(db.String(3), nullable=False)
    hospital_name = db.Column(db.String(160), nullable=False)
    city = db.Column(db.String(80), nullable=False)
    message = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(10), nullable=False, default="pending")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )
    responded_at = db.Column(db.DateTime, nullable=True)

    requester = db.relationship(
        "User",
        back_populates="sent_donor_requests",
        foreign_keys=[requester_id],
    )
    donor = db.relationship(
        "User",
        back_populates="received_donor_requests",
        foreign_keys=[donor_id],
    )

    @property
    def is_pending(self) -> bool:
        return self.status == "pending"

    def __repr__(self) -> str:  # pragma: no cover - debugging helper
        return (
            f"<DonorRequest requester={self.requester_id} "
            f"donor={self.donor_id} {self.status}>"
        )
