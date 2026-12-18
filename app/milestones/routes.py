from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.forms import MilestoneForm
from app.models import Milestone, Skill

bp = Blueprint("milestones", __name__, url_prefix="/milestones")


def _mine(milestone_id):
    return Milestone.query.filter_by(id=milestone_id, user_id=current_user.id).first_or_404()


def _fill(form):
    skills = Skill.query.filter_by(user_id=current_user.id).order_by(Skill.name).all()
    form.skill_id.choices = [(0, "No skill")] + [(skill.id, skill.name) for skill in skills]


@bp.get("/")
@login_required
def list_milestones():
    rows = Milestone.query.filter_by(user_id=current_user.id).order_by(Milestone.target_date.asc()).all()
    done = [row for row in rows if row.status == "Completed" or (row.progress or 0) >= 100]
    upcoming = [row for row in rows if row not in done]
    return render_template("milestones/list.html", done=done, upcoming=upcoming)


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = MilestoneForm()
    _fill(form)
    if form.validate_on_submit():
        row = Milestone(user_id=current_user.id)
        _apply(row, form)
        db.session.add(row)
        db.session.commit()
        flash("Milestone saved.", "success")
        return redirect(url_for("milestones.list_milestones"))
    return render_template("milestones/form.html", form=form, title="New milestone")


@bp.route("/<int:milestone_id>/edit", methods=["GET", "POST"])
@login_required
def edit(milestone_id):
    row = _mine(milestone_id)
    form = MilestoneForm(obj=row)
    _fill(form)
    if form.validate_on_submit():
        _apply(row, form)
        db.session.commit()
        flash("Milestone updated.", "success")
        return redirect(url_for("milestones.list_milestones"))
    form.skill_id.data = row.skill_id or 0
    return render_template("milestones/form.html", form=form, title="Edit milestone")


@bp.post("/<int:milestone_id>/delete")
@login_required
def delete(milestone_id):
    db.session.delete(_mine(milestone_id))
    db.session.commit()
    flash("Milestone deleted.", "success")
    return redirect(url_for("milestones.list_milestones"))


def _apply(row, form):
    row.name = form.name.data.strip()
    row.description = form.description.data or ""
    row.skill_id = form.skill_id.data or None
    row.target_date = form.target_date.data
    row.status = form.status.data
    row.progress = form.progress.data
    if form.status.data == "Completed" and form.progress.data < 100:
        row.progress = 100
    row.achieved_on = form.achieved_on.data
    if row.skill_id:
        skill = Skill.query.filter_by(id=row.skill_id, user_id=current_user.id).first()
        row.skill = skill
