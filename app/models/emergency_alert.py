"""Public emergency alerts sent to administrators."""

from app.extensions import db
from app.utils.time import utcnow


class EmergencyAlert(db.Model):
    __tablename__ = "emergency_alerts"
    __table_args__ = (
        db.Index("idx_emergency_alerts_status", "status", "created_at"),
    )

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(80), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    hospital_name = db.Column(db.String(160), nullable=False)
    status = db.Column(db.String(12), nullable=False, default="new")
    handled_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    resolved_at = db.Column(db.DateTime, nullable=True)

    handler = db.relationship("User", foreign_keys=[handled_by])

    @property
    def is_open(self) -> bool:
        return self.status != "resolved"

    def __repr__(self) -> str:  # pragma: no cover
        return f"<EmergencyAlert {self.id} {self.status}>"
