"""Send due reminders. Run this on a schedule. Do not rely on the web process on Render."""

from app import create_app
from app.extensions import db
from app.models import User
from app.services.notify import run_reminders


def run_all():
    app = create_app()
    with app.app_context():
        total = 0
        for user in User.query.all():
            total += run_reminders(user)
        db.session.remove()
        return total


def start_scheduler(app):
    from apscheduler.schedulers.background import BackgroundScheduler

    scheduler = BackgroundScheduler(timezone=app.config.get("DEFAULT_TIMEZONE", "Asia/Kolkata"))

    def job():
        with app.app_context():
            for user in User.query.all():
                run_reminders(user)

    scheduler.add_job(job, "cron", hour=8, minute=0, id="skillforge-reminders", replace_existing=True)
    scheduler.start()


if __name__ == "__main__":
    print(f"sent {run_all()}")
