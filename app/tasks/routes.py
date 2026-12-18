from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.forms import ResourceForm, SubtaskForm, TaskForm
from app.models import CLOSED_TASK, Resource, Skill, Subtask, Task, Topic
from app.services.progress import is_overdue, mandatory_open, subtask_counts, task_percent

bp = Blueprint("tasks", __name__, url_prefix="/tasks")


def _task(task_id):
    return Task.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()


def _choices(form, skill_id=None, topic_id=None):
    skills = Skill.query.filter_by(user_id=current_user.id).order_by(Skill.name).all()
    form.skill_id.choices = [(skill.id, skill.name) for skill in skills] or [(0, "Create a skill first")]
    selected = skill_id or (form.skill_id.data if form.skill_id.data else (skills[0].id if skills else 0))
    topics = Topic.query.filter_by(skill_id=selected).order_by(Topic.name).all() if selected else []
    form.topic_id.choices = [(0, "No topic")] + [(topic.id, topic.name) for topic in topics]
    if topic_id:
        form.topic_id.data = topic_id
    return skills


@bp.get("/")
@login_required
def list_tasks():
    query = Task.query.filter_by(user_id=current_user.id)
    skill_id = request.args.get("skill", type=int)
    topic_id = request.args.get("topic", type=int)
    status = request.args.get("status", "")
    priority = request.args.get("priority", "")
    scope = request.args.get("scope", "")
    sort = request.args.get("sort", "newest")
    q = (request.args.get("q") or "").strip()
    if skill_id:
        query = query.filter_by(skill_id=skill_id)
    if topic_id:
        query = query.filter_by(topic_id=topic_id)
    if status:
        query = query.filter_by(status=status)
    if priority:
        query = query.filter_by(priority=priority)
    if q:
        query = query.filter(Task.title.ilike(f"%{q}%"))
    if sort == "oldest":
        query = query.order_by(Task.created_at.asc())
    elif sort == "due":
        query = query.order_by(Task.due_date.asc())
    elif sort == "priority":
        query = query.order_by(Task.priority.asc())
    else:
        query = query.order_by(Task.created_at.desc())
    rows = query.all()
    if scope == "overdue":
        rows = [task for task in rows if is_overdue(task)]
    elif scope == "completed":
        rows = [task for task in rows if task.status == "Completed"]
    elif scope == "pending":
        rows = [task for task in rows if task.status in {"Pending", "Not Started"}]
    elif scope == "hold":
        rows = [task for task in rows if task.status == "On Hold"]
    elif scope == "deferred":
        rows = [task for task in rows if task.status == "Deferred"]
    if sort == "percent":
        rows.sort(key=task_percent, reverse=True)
    page = request.args.get("page", 1, type=int)
    per_page = 8
    start = (page - 1) * per_page
    page_rows = rows[start : start + per_page]
    pages = max(1, (len(rows) + per_page - 1) // per_page)
    skills = Skill.query.filter_by(user_id=current_user.id).order_by(Skill.name).all()
    return render_template(
        "tasks/list.html",
        tasks=page_rows,
        total=len(rows),
        page=page,
        pages=pages,
        skills=skills,
        percents={task.id: task_percent(task) for task in page_rows},
        overdue_ids={task.id for task in page_rows if is_overdue(task)},
        args=request.args,
    )


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = TaskForm()
    skills = _choices(form, request.args.get("skill", type=int), request.args.get("topic", type=int))
    if request.method == "POST":
        _choices(form, request.form.get("skill_id", type=int))
    if form.validate_on_submit():
        if not skills:
            flash("Create a skill before adding a task.", "danger")
            return redirect(url_for("skills.create"))
        task = Task(user_id=current_user.id)
        error = _apply(task, form)
        if error:
            flash(error, "danger")
            return render_template("tasks/form.html", form=form, title="New task")
        db.session.add(task)
        db.session.commit()
        flash("Task saved.", "success")
        return redirect(url_for("tasks.detail", task_id=task.id))
    return render_template("tasks/form.html", form=form, title="New task")


@bp.route("/<int:task_id>", methods=["GET", "POST"])
@login_required
def detail(task_id):
    task = _task(task_id)
    sub_form = SubtaskForm()
    resource_form = ResourceForm()
    if request.form.get("form_name") == "subtask" and sub_form.validate_on_submit():
        db.session.add(
            Subtask(
                task_id=task.id,
                title=sub_form.title.data.strip(),
                start_date=sub_form.start_date.data,
                due_date=sub_form.due_date.data,
                priority=sub_form.priority.data,
                status=sub_form.status.data,
                is_mandatory=bool(sub_form.is_mandatory.data),
                notes=sub_form.notes.data or "",
            )
        )
        db.session.commit()
        flash("Subtask added.", "success")
        return redirect(url_for("tasks.detail", task_id=task.id))
    if request.form.get("form_name") == "resource" and resource_form.validate_on_submit():
        db.session.add(Resource(task_id=task.id, title=resource_form.title.data.strip(), url=resource_form.url.data.strip()))
        db.session.commit()
        flash("Link added.", "success")
        return redirect(url_for("tasks.detail", task_id=task.id))
    done, pending, total = subtask_counts(task)
    return render_template(
        "tasks/detail.html",
        task=task,
        percent=task_percent(task),
        done=done,
        pending=pending,
        total=total,
        overdue=is_overdue(task),
        sub_form=sub_form,
        resource_form=resource_form,
    )


@bp.route("/<int:task_id>/edit", methods=["GET", "POST"])
@login_required
def edit(task_id):
    task = _task(task_id)
    form = TaskForm(obj=task)
    _choices(form, task.skill_id, task.topic_id or 0)
    if request.method == "POST":
        _choices(form, request.form.get("skill_id", type=int), request.form.get("topic_id", type=int))
    if form.validate_on_submit():
        error = _apply(task, form)
        if error:
            flash(error, "danger")
            return render_template("tasks/form.html", form=form, title="Edit task", task=task)
        db.session.commit()
        flash("Task updated.", "success")
        return redirect(url_for("tasks.detail", task_id=task.id))
    return render_template("tasks/form.html", form=form, title="Edit task", task=task)


@bp.post("/<int:task_id>/delete")
@login_required
def delete(task_id):
    task = _task(task_id)
    db.session.delete(task)
    db.session.commit()
    flash("Task deleted.", "success")
    return redirect(url_for("tasks.list_tasks"))


@bp.post("/subtasks/<int:subtask_id>/status")
@login_required
def subtask_status(subtask_id):
    sub = db.session.get(Subtask, subtask_id)
    if sub is None or sub.task.user_id != current_user.id:
        from flask import abort
        abort(404)
    status = request.form.get("status")
    if status in CLOSED_TASK or status in {"Not Started", "Pending", "In Progress", "On Hold", "Deferred", "Blocked"}:
        sub.status = status
        db.session.commit()
    return redirect(url_for("tasks.detail", task_id=sub.task_id))


def _apply(task, form):
    skill = Skill.query.filter_by(id=form.skill_id.data, user_id=current_user.id).first()
    if not skill:
        return "Pick one of your skills."
    topic = None
    if form.topic_id.data:
        topic = Topic.query.filter_by(id=form.topic_id.data, skill_id=skill.id).first()
        if not topic:
            return "That topic does not belong to the selected skill."
    task.skill = skill
    task.topic = topic
    task.title = form.title.data.strip()
    task.description = form.description.data or ""
    task.start_date = form.start_date.data
    task.due_date = form.due_date.data
    task.priority = form.priority.data
    task.estimated_hours = form.estimated_hours.data or 0
    task.actual_hours = form.actual_hours.data or 0
    task.notes = form.notes.data or ""
    task.manual_percent = form.manual_percent.data or 0
    if form.status.data == "Completed" and mandatory_open(task):
        return "Finish the mandatory subtasks before marking this task completed."
    task.status = form.status.data
    return None
