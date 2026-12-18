from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.models import NotificationLog
from app.services.notify import run_reminders, send_email, send_sms

bp = Blueprint("notifications", __name__, url_prefix="/notifications")


@bp.get("/")
@login_required
def log():
    rows = (
        NotificationLog.query.filter_by(user_id=current_user.id)
        .order_by(NotificationLog.sent_at.desc())
        .limit(100)
        .all()
    )
    return render_template("notifications/log.html", rows=rows)


@bp.post("/test-email")
@login_required
def test_email():
    row = send_email(current_user, "SkillForge test", "This is a test email from SkillForge.")
    flash(f"Email result: {row.status if row else 'not sent'}.", "success" if row and row.status == "sent" else "warning")
    return redirect(url_for("notifications.log"))


@bp.post("/test-sms")
@login_required
def test_sms():
    row = send_sms(current_user, "SkillForge test message.")
    flash(f"SMS result: {row.status if row else 'not sent'}.", "success" if row and row.status == "sent" else "warning")
    return redirect(url_for("notifications.log"))


@bp.post("/run")
@login_required
def run_now():
    count = run_reminders(current_user)
    flash(f"Reminder check finished. Sent {count}.", "success")
    return redirect(url_for("notifications.log"))
