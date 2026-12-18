from collections import Counter
from datetime import date, timedelta

from flask import Blueprint, jsonify, render_template
from flask_login import current_user, login_required

from app.models import DailyPlan, Milestone, StudySession, Task
from app.services.progress import is_overdue, skill_report, task_percent

bp = Blueprint("dashboard", __name__)


def _stats(user):
    today = date.today()
    tasks = Task.query.filter_by(user_id=user.id).all()
    skills = list(user.skills)
    topics = [topic for skill in skills for topic in skill.topics]
    counts = Counter(task.status for task in tasks)
    overdue = [task for task in tasks if is_overdue(task, today)]
    reports = []
    for skill in skills:
        report = skill_report(skill, user.weights(), today)
        reports.append({"skill": skill, "report": report})
    week_start = today - timedelta(days=today.weekday())
    plans = DailyPlan.query.filter_by(user_id=user.id).all()
    sessions = StudySession.query.filter_by(user_id=user.id).all()
    total_minutes = sum(plan.actual_minutes or 0 for plan in plans) + sum(row.minutes for row in sessions)
    week_minutes = sum(plan.actual_minutes or 0 for plan in plans if week_start <= plan.plan_date <= today)
    week_minutes += sum(row.minutes for row in sessions if week_start <= row.session_date <= today)
    day_minutes = sum(plan.actual_minutes or 0 for plan in plans if plan.plan_date == today)
    day_minutes += sum(row.minutes for row in sessions if row.session_date == today)
    upcoming = [task for task in tasks if task.due_date and today <= task.due_date <= today + timedelta(days=7) and task.status not in {"Completed", "Cancelled"}]
    upcoming.sort(key=lambda task: task.due_date)
    recent = sorted(tasks, key=lambda task: task.updated_at or task.created_at, reverse=True)[:6]
    milestones = Milestone.query.filter_by(user_id=user.id).all()
    done_miles = [item for item in milestones if item.status == "Completed" or item.progress == 100]
    open_miles = [item for item in milestones if item not in done_miles]
    weekly = []
    for offset in range(7, -1, -1):
        start = week_start - timedelta(weeks=offset)
        end = start + timedelta(days=6)
        done = sum(1 for task in tasks if task.status == "Completed" and task.updated_at and start <= task.updated_at.date() <= end)
        weekly.append({"label": start.strftime("%d %b"), "count": done})
    months = []
    for offset in range(5, -1, -1):
        month_start = date(today.year, today.month, 1)
        year = month_start.year
        month = month_start.month - offset
        while month <= 0:
            month += 12
            year -= 1
        minutes = sum(plan.actual_minutes or 0 for plan in plans if plan.plan_date.year == year and plan.plan_date.month == month)
        minutes += sum(row.minutes for row in sessions if row.session_date.year == year and row.session_date.month == month)
        months.append({"label": date(year, month, 1).strftime("%b"), "hours": round(minutes / 60, 1)})
    daily = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        minutes = sum(plan.actual_minutes or 0 for plan in plans if plan.plan_date == day)
        minutes += sum(row.minutes for row in sessions if row.session_date == day)
        daily.append({"label": day.strftime("%a"), "minutes": minutes})
    mastery_values = [item["report"]["mastery"] for item in reports]
    overall = round(sum(mastery_values) / len(mastery_values)) if mastery_values else 0
    return {
        "today": today,
        "skills": skills,
        "topics": topics,
        "tasks": tasks,
        "counts": counts,
        "overdue": overdue,
        "reports": reports,
        "total_minutes": total_minutes,
        "week_minutes": week_minutes,
        "day_minutes": day_minutes,
        "upcoming": upcoming[:8],
        "recent": recent,
        "done_miles": done_miles,
        "open_miles": open_miles,
        "weekly": weekly,
        "months": months,
        "daily": daily,
        "overall": overall,
        "goal_day": min(100, round(100 * day_minutes / user.daily_goal_minutes)) if user.daily_goal_minutes else 0,
    }


@bp.get("/")
def index():
    if not current_user.is_authenticated:
        return render_template("auth/login.html", form=_login_form())
    return redirect_home()


def _login_form():
    from app.forms import LoginForm

    return LoginForm()


def redirect_home():
    return render_template("dashboard/index.html", **_stats(current_user), percents={task.id: task_percent(task) for task in Task.query.filter_by(user_id=current_user.id)})


@bp.get("/dashboard")
@login_required
def home():
    data = _stats(current_user)
    data["percents"] = {task.id: task_percent(task) for task in data["tasks"]}
    return render_template("dashboard/index.html", **data)


@bp.get("/api/summary")
@login_required
def summary():
    data = _stats(current_user)
    return jsonify(
        {
            "skills": len(data["skills"]),
            "topics": len(data["topics"]),
            "tasks": len(data["tasks"]),
            "completed": data["counts"].get("Completed", 0),
            "overdue": len(data["overdue"]),
            "overall": data["overall"],
        }
    )
