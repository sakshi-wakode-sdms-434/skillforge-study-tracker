import calendar
from datetime import date, timedelta

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.forms import PlanForm, SessionForm
from app.models import DailyPlan, StudySession

bp = Blueprint("planner", __name__, url_prefix="/planner")


def _plan(plan_id):
    return DailyPlan.query.filter_by(id=plan_id, user_id=current_user.id).first_or_404()


def _summary(plans):
    planned = sum(item.estimated_minutes or 0 for item in plans)
    actual = sum(item.actual_minutes or 0 for item in plans)
    done = sum(1 for item in plans if item.status == "Completed")
    remaining = len(plans) - done
    productivity = round(100 * actual / planned) if planned else 0
    return planned, actual, done, remaining, min(productivity, 100)


@bp.get("/")
@login_required
def today():
    day = request.args.get("date")
    try:
        current = date.fromisoformat(day) if day else date.today()
    except ValueError:
        current = date.today()
    plans = DailyPlan.query.filter_by(user_id=current_user.id, plan_date=current).order_by(DailyPlan.start_time).all()
    missed = DailyPlan.query.filter(
        DailyPlan.user_id == current_user.id,
        DailyPlan.plan_date < date.today(),
        DailyPlan.status != "Completed",
    ).order_by(DailyPlan.plan_date.desc()).limit(8).all()
    planned, actual, done, remaining, productivity = _summary(plans)
    return render_template(
        "planner/day.html",
        current=current,
        plans=plans,
        missed=missed,
        form=PlanForm(plan_date=current),
        session_form=SessionForm(session_date=current),
        planned=planned,
        actual=actual,
        done=done,
        remaining=remaining,
        productivity=productivity,
    )


@bp.route("/add", methods=["POST"])
@login_required
def add():
    form = PlanForm()
    if form.validate_on_submit():
        db.session.add(
            DailyPlan(
                user_id=current_user.id,
                plan_date=form.plan_date.data,
                title=form.title.data.strip(),
                start_time=(form.start_time.data or "").strip(),
                end_time=(form.end_time.data or "").strip(),
                estimated_minutes=form.estimated_minutes.data,
                actual_minutes=form.actual_minutes.data or 0,
                status=form.status.data,
                notes=form.notes.data or "",
            )
        )
        db.session.commit()
        flash("Study block saved.", "success")
    else:
        flash("Check the study block. A title, date, and duration are required.", "danger")
    return redirect(url_for("planner.today", date=form.plan_date.data.isoformat() if form.plan_date.data else None))


@bp.post("/<int:plan_id>/done")
@login_required
def done(plan_id):
    plan = _plan(plan_id)
    plan.status = "Completed"
    if not plan.actual_minutes:
        plan.actual_minutes = plan.estimated_minutes
    db.session.commit()
    flash("Marked complete.", "success")
    return redirect(url_for("planner.today", date=plan.plan_date.isoformat()))


@bp.post("/<int:plan_id>/reschedule")
@login_required
def reschedule(plan_id):
    plan = _plan(plan_id)
    if plan.status == "Completed":
        flash("Completed blocks stay on their day.", "warning")
        return redirect(url_for("planner.today", date=plan.plan_date.isoformat()))
    plan.plan_date = plan.plan_date + timedelta(days=1)
    plan.status = "Pending"
    db.session.commit()
    flash("Moved to the next day.", "success")
    return redirect(url_for("planner.today", date=plan.plan_date.isoformat()))


@bp.post("/<int:plan_id>/delete")
@login_required
def delete(plan_id):
    plan = _plan(plan_id)
    day = plan.plan_date
    db.session.delete(plan)
    db.session.commit()
    flash("Study block deleted.", "success")
    return redirect(url_for("planner.today", date=day.isoformat()))


@bp.post("/session")
@login_required
def session():
    form = SessionForm()
    if form.validate_on_submit():
        db.session.add(
            StudySession(
                user_id=current_user.id,
                session_date=form.session_date.data,
                minutes=form.minutes.data,
                notes=form.notes.data or "",
            )
        )
        db.session.commit()
        flash("Study time logged.", "success")
    else:
        flash("Enter a date and at least 1 minute.", "danger")
    return redirect(url_for("planner.today"))


@bp.get("/week")
@login_required
def week():
    anchor = date.today()
    raw = request.args.get("date")
    if raw:
        try:
            anchor = date.fromisoformat(raw)
        except ValueError:
            anchor = date.today()
    start = anchor - timedelta(days=anchor.weekday())
    days = []
    for offset in range(7):
        day = start + timedelta(days=offset)
        plans = DailyPlan.query.filter_by(user_id=current_user.id, plan_date=day).all()
        days.append({"date": day, "plans": plans, "minutes": sum(item.actual_minutes or 0 for item in plans)})
    return render_template("planner/week.html", days=days, start=start)


@bp.get("/calendar")
@login_required
def month():
    today = date.today()
    year = request.args.get("year", today.year, type=int)
    month_number = request.args.get("month", today.month, type=int)
    if month_number < 1 or month_number > 12:
        month_number = today.month
    cal = calendar.Calendar(firstweekday=0)
    weeks = []
    for week in cal.monthdatescalendar(year, month_number):
        cells = []
        for day in week:
            count = DailyPlan.query.filter_by(user_id=current_user.id, plan_date=day).count()
            cells.append({"date": day, "count": count, "in_month": day.month == month_number})
        weeks.append(cells)
    return render_template("planner/calendar.html", weeks=weeks, year=year, month=month_number, today=today)
