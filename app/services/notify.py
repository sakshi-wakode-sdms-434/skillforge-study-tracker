from datetime import date, timedelta

from flask import current_app
from flask_mail import Message

from app.extensions import db, mail
from app.models import CLOSED_TASK, NotificationLog, Task


def _log(user, kind, channel, recipient, status, error="", task=None, dedup_key=None):
    if dedup_key and NotificationLog.query.filter_by(dedup_key=dedup_key).first():
        return None
    row = NotificationLog(
        user_id=user.id,
        task_id=task.id if task else None,
        notification_type=kind,
        channel=channel,
        recipient=recipient,
        status=status,
        error=error or "",
        dedup_key=dedup_key,
    )
    db.session.add(row)
    db.session.commit()
    return row


def send_email(user, subject, body):
    if not user.email_reminders:
        return _log(user, "email", "email", user.email, "skipped", "Email reminders are off.")
    if not current_app.config.get("MAIL_SERVER"):
        return _log(user, "email", "email", user.email, "failed", "MAIL_SERVER is not configured.")
    try:
        message = Message(subject, recipients=[user.email], body=body)
        mail.send(message)
        return _log(user, "email", "email", user.email, "sent")
    except Exception as exc:
        return _log(user, "email", "email", user.email, "failed", str(exc)[:500])


def send_sms(user, body):
    phone = user.mobile
    if not user.sms_reminders:
        return _log(user, "sms", "sms", phone or "-", "skipped", "SMS reminders are off.")
    sid = current_app.config.get("TWILIO_ACCOUNT_SID")
    token = current_app.config.get("TWILIO_AUTH_TOKEN")
    sender = current_app.config.get("TWILIO_FROM_NUMBER")
    if not (sid and token and sender and phone):
        return _log(user, "sms", "sms", phone or "-", "failed", "Twilio settings or mobile number are missing.")
    try:
        from twilio.rest import Client

        Client(sid, token).messages.create(body=body[:300], from_=sender, to=phone)
        return _log(user, "sms", "sms", phone, "sent")
    except Exception as exc:
        return _log(user, "sms", "sms", phone, "failed", str(exc)[:500])


def _deliver(user, kind, subject, body, task, dedup_key):
    sent = False
    if user.email_reminders and not NotificationLog.query.filter_by(dedup_key=dedup_key + ":email").first():
        row = send_email(user, subject, body)
        if row:
            row.notification_type = kind
            row.task_id = task.id
            row.dedup_key = dedup_key + ":email"
            db.session.commit()
            sent = row.status == "sent"
    if user.sms_reminders and not NotificationLog.query.filter_by(dedup_key=dedup_key + ":sms").first():
        row = send_sms(user, body)
        if row:
            row.notification_type = kind
            row.task_id = task.id
            row.dedup_key = dedup_key + ":sms"
            db.session.commit()
    return sent


def run_reminders(user, today=None):
    today = today or date.today()
    tasks = Task.query.filter_by(user_id=user.id).all()
    count = 0
    for task in tasks:
        if task.status in CLOSED_TASK or not task.due_date:
            continue
        kind = None
        if task.due_date == today + timedelta(days=1):
            kind = "upcoming"
        elif task.due_date == today:
            kind = "due_today"
        elif task.due_date == today - timedelta(days=1):
            kind = "overdue"
        elif task.due_date <= today - timedelta(days=2) and task.status in {"Pending", "Not Started", "In Progress"}:
            kind = "pending_repeat"
        if not kind:
            continue
        key = f"{kind}:{task.id}:{today.isoformat()}"
        subject = f"SkillForge: {task.title}"
        body = f"{kind.replace('_', ' ').title()}: {task.title}. Due {task.due_date}. Status {task.status}."
        if _deliver(user, kind, subject, body, task, key):
            count += 1
    return count
