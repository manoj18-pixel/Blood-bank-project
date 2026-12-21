"""Profile, availability, password and hospital photo settings."""

import uuid

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    url_for,
)
from flask_login import current_user, login_required

from app.extensions import db
from app.forms import HospitalPhotoForm, PasswordForm, ProfileForm
from app.models import HospitalPhoto
from app.utils.time import utcnow

bp = Blueprint("profile", __name__)

_ALLOWED_TYPES = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
    "gif": "image/gif",
}


def _looks_like_image(extension: str, data: bytes) -> bool:
    """Cheap signature check so a renamed script cannot be served as an image."""
    if extension in {"jpg", "jpeg"}:
        return data[:3] == b"\xff\xd8\xff"
    if extension == "png":
        return data[:8] == b"\x89PNG\r\n\x1a\n"
    if extension == "gif":
        return data[:6] in {b"GIF87a", b"GIF89a"}
    if extension == "webp":
        return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    return False


def _apply_profile(form: ProfileForm) -> None:
    for name in (
        "full_name",
        "phone",
        "blood_group",
        "date_of_birth",
        "gender",
        "city",
        "area",
        "pincode",
        "last_donation_date",
    ):
        setattr(current_user, name, getattr(form, name).data)
    current_user.area = (form.area.data or "").strip() or None
    current_user.pincode = (form.pincode.data or "").strip() or None
    current_user.gender = form.gender.data or None
    current_user.is_donor = form.is_donor.data
    current_user.is_available = form.is_available.data
    current_user.updated_at = utcnow()


@bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    profile_form = ProfileForm(obj=current_user)
    password_form = PasswordForm()

    if profile_form.validate_on_submit():
        _apply_profile(profile_form)
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("profile.index"))

    return render_template(
        "profile/index.html",
        profile_form=profile_form,
        password_form=password_form,
        eligible=current_user.eligibility[0],
        reason=current_user.eligibility[1],
        eligible_from=current_user.eligible_from,
        cooldown_days_left=current_user.cooldown_days_left,
        donations=current_user.donations,
        photo_form=HospitalPhotoForm(),
    )


@bp.post("/availability")
@login_required
def toggle_availability():
    current_user.is_available = not current_user.is_available
    current_user.updated_at = utcnow()
    db.session.commit()
    if current_user.is_available:
        flash("You are now marked available to donate.", "success")
    else:
        flash("You are now marked unavailable. You can switch back anytime.", "info")
    return redirect(url_for("profile.index"))


@bp.post("/photos")
@login_required
def upload_photo():
    form = HospitalPhotoForm()
    if not form.validate_on_submit():
        for errors in form.errors.values():
            for error in errors:
                flash(error, "danger")
        return redirect(url_for("profile.index"))

    uploaded = form.photo.data
    filename = uploaded.filename or ""
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    limit = int(current_app.config.get("MAX_PHOTO_BYTES", 2 * 1024 * 1024))
    data = uploaded.read(limit + 1)

    if extension not in _ALLOWED_TYPES or len(data) > limit or not data:
        flash("Choose a JPG, PNG, WEBP or GIF photo under 2 MB.", "danger")
        return redirect(url_for("profile.index"))
    if not _looks_like_image(extension, data):
        flash("That file is not a valid image. Please try another photo.", "danger")
        return redirect(url_for("profile.index"))

    photo = HospitalPhoto(
        user_id=current_user.id,
        filename=f"{uuid.uuid4().hex}.{extension}",
        content_type=_ALLOWED_TYPES[extension],
        data=data,
        caption=(form.caption.data or "").strip() or None,
    )
    db.session.add(photo)
    db.session.commit()
    flash("Hospital photo added to your donor profile.", "success")
    return redirect(url_for("profile.index"))


@bp.get("/photos/<int:photo_id>")
@login_required
def photo(photo_id):
    item = db.get_or_404(HospitalPhoto, photo_id)
    return Response(
        item.data,
        mimetype=item.content_type,
        headers={"Cache-Control": "private, max-age=3600"},
    )


@bp.post("/photos/<int:photo_id>/delete")
@login_required
def delete_photo(photo_id):
    item = db.get_or_404(HospitalPhoto, photo_id)
    if item.user_id != current_user.id:
        abort(403)
    db.session.delete(item)
    db.session.commit()
    flash("Hospital photo removed.", "info")
    return redirect(url_for("profile.index"))


@bp.post("/password")
@login_required
def change_password():
    form = PasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash("Your current password is incorrect.", "danger")
        else:
            current_user.set_password(form.new_password.data)
            db.session.commit()
            flash("Password changed successfully.", "success")
            return redirect(url_for("profile.index"))
    else:
        for errors in form.errors.values():
            for error in errors:
                flash(error, "danger")
    return redirect(url_for("profile.index"))
