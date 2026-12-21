"""Hospital photo attached to a donor profile.

Bytes are stored in the database (not on disk) so uploads survive Vercel's
ephemeral serverless filesystem and work with both SQLite and PostgreSQL.
"""

from app.extensions import db
from app.utils.time import utcnow


class HospitalPhoto(db.Model):
    __tablename__ = "hospital_photos"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    filename = db.Column(db.String(64), nullable=False)
    content_type = db.Column(db.String(40), nullable=False)
    data = db.Column(db.LargeBinary, nullable=False)
    caption = db.Column(db.String(120), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="hospital_photos")

    def __repr__(self) -> str:  # pragma: no cover - debugging helper
        return f"<HospitalPhoto {self.filename} user={self.user_id}>"
