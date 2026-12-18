import os

from flask import Blueprint, current_app, flash, redirect, render_template, url_for
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from app.extensions import db
from app.forms import ProfileForm
from app.models import User

bp = Blueprint("profile", __name__, url_prefix="/profile")


@bp.route("/", methods=["GET", "POST"])
@login_required
def edit():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        other = User.query.filter_by(email=email).first()
        if other and other.id != current_user.id:
            form.email.errors.append("That email is already in use.")
        else:
            weight_total = (
                form.weight_learning.data
                + form.weight_practical.data
                + form.weight_interview.data
                + form.weight_video.data
                + form.weight_revision.data
            )
            if weight_total <= 0:
                flash("At least one mastery weight must be greater than zero.", "danger")
                return render_template("profile/profile.html", form=form)
            current_user.name = form.name.data.strip()
            current_user.email = email
            current_user.mobile = (form.mobile.data or "").strip()
            current_user.timezone = form.timezone.data.strip()
            current_user.daily_goal_minutes = form.daily_goal_minutes.data
            current_user.weekly_goal_minutes = form.weekly_goal_minutes.data
            current_user.email_reminders = bool(form.email_reminders.data)
            current_user.sms_reminders = bool(form.sms_reminders.data)
            current_user.mastery_threshold = form.mastery_threshold.data
            current_user.weight_learning = form.weight_learning.data
            current_user.weight_practical = form.weight_practical.data
            current_user.weight_interview = form.weight_interview.data
            current_user.weight_video = form.weight_video.data
            current_user.weight_revision = form.weight_revision.data
            picture = form.picture.data
            if picture:
                filename = secure_filename(picture.filename)
                ext = os.path.splitext(filename)[1].lower()
                if ext not in current_app.config["UPLOAD_EXTENSIONS"]:
                    flash("Use a jpg, png, or webp picture.", "danger")
                    return render_template("profile/profile.html", form=form)
                stored = f"user-{current_user.id}{ext}"
                picture.save(os.path.join(current_app.config["UPLOAD_FOLDER"], stored))
                current_user.picture = stored
            db.session.commit()
            flash("Profile saved.", "success")
            return redirect(url_for("profile.edit"))
    return render_template("profile/profile.html", form=form)
