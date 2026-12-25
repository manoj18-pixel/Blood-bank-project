"""Messages sent by administrators to users or emergency contacts."""

from app.extensions import db
from app.utils.time import utcnow


class AdminMessage(db.Model):
    __tablename__ = "admin_messages"
    __table_args__ = (
        db.Index("idx_admin_messages_created", "created_at"),
    )

    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    recipient_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    target_phone = db.Column(db.String(20), nullable=True)
    audience = db.Column(db.String(12), nullable=False, default="user")
    title = db.Column(db.String(120), nullable=False)
    body = db.Column(db.Text, nullable=False)
    channel = db.Column(db.String(10), nullable=False, default="in_app")
    recipients_count = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    sender = db.relationship("User", foreign_keys=[sender_id])
    recipient = db.relationship("User", foreign_keys=[recipient_id])

    def __repr__(self) -> str:  # pragma: no cover
        return f"<AdminMessage {self.id} {self.audience}>"
