from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.forms import ResourceForm, SkillForm
from app.models import Resource, Skill
from app.services.progress import can_master, skill_report

bp = Blueprint("skills", __name__, url_prefix="/skills")

STARTERS = [
    ("Python", "Language fundamentals and practice."),
    ("Flask", "Web apps, routes, forms, and databases."),
    ("HTML", "Page structure."),
    ("CSS", "Layout and visual design."),
    ("JavaScript", "Browser behavior."),
    ("React", "Component interfaces."),
    ("SQL", "Queries and table design."),
    ("PostgreSQL", "Production database."),
    ("Git and GitHub", "Version control and remotes."),
    ("REST API", "HTTP APIs."),
    ("Full Stack Development", "Join the pieces into one app."),
    ("Data Structures and Algorithms", "Problem solving for interviews."),
]


def _mine(skill_id):
    return Skill.query.filter_by(id=skill_id, user_id=current_user.id).first_or_404()


@bp.get("/")
@login_required
def list_skills():
    skills = Skill.query.filter_by(user_id=current_user.id).order_by(Skill.name).all()
    cards = [(skill, skill_report(skill, current_user.weights())) for skill in skills]
    return render_template("skills/list.html", cards=cards)


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = SkillForm()
    if form.validate_on_submit():
        if Skill.query.filter_by(user_id=current_user.id, name=form.name.data.strip()).first():
            form.name.errors.append("You already have a skill with this name.")
        else:
            skill = Skill(user_id=current_user.id)
            _apply(skill, form)
            if not _mastery_ok(skill, form):
                return render_template("skills/form.html", form=form, title="New skill")
            db.session.add(skill)
            db.session.commit()
            flash("Skill saved.", "success")
            return redirect(url_for("skills.detail", skill_id=skill.id))
    return render_template("skills/form.html", form=form, title="New skill")


@bp.route("/<int:skill_id>/edit", methods=["GET", "POST"])
@login_required
def edit(skill_id):
    skill = _mine(skill_id)
    form = SkillForm(obj=skill)
    if form.validate_on_submit():
        other = Skill.query.filter_by(user_id=current_user.id, name=form.name.data.strip()).first()
        if other and other.id != skill.id:
            form.name.errors.append("You already have a skill with this name.")
        else:
            _apply(skill, form)
            if not _mastery_ok(skill, form):
                return render_template("skills/form.html", form=form, title="Edit skill", skill=skill)
            db.session.commit()
            flash("Skill updated.", "success")
            return redirect(url_for("skills.detail", skill_id=skill.id))
    return render_template("skills/form.html", form=form, title="Edit skill", skill=skill)


@bp.get("/<int:skill_id>")
@login_required
def detail(skill_id):
    skill = _mine(skill_id)
    report = skill_report(skill, current_user.weights())
    roots = [topic for topic in skill.topics if topic.parent_id is None]
    return render_template(
        "skills/detail.html",
        skill=skill,
        report=report,
        roots=roots,
        resource_form=ResourceForm(),
        threshold=current_user.mastery_threshold,
        weights=current_user.weights(),
    )


@bp.post("/<int:skill_id>/delete")
@login_required
def delete(skill_id):
    skill = _mine(skill_id)
    db.session.delete(skill)
    db.session.commit()
    flash("Skill deleted.", "success")
    return redirect(url_for("skills.list_skills"))


@bp.post("/<int:skill_id>/resources")
@login_required
def add_resource(skill_id):
    skill = _mine(skill_id)
    form = ResourceForm()
    if form.validate_on_submit():
        db.session.add(Resource(skill_id=skill.id, title=form.title.data.strip(), url=form.url.data.strip()))
        db.session.commit()
        flash("Resource added.", "success")
    else:
        flash("Enter a title and a valid link.", "danger")
    return redirect(url_for("skills.detail", skill_id=skill.id))


@bp.post("/starter")
@login_required
def starter():
    added = 0
    for name, description in STARTERS:
        if not Skill.query.filter_by(user_id=current_user.id, name=name).first():
            db.session.add(Skill(user_id=current_user.id, name=name, description=description, category="Software"))
            added += 1
    db.session.commit()
    flash(f"Added {added} starter skills.", "success")
    return redirect(url_for("skills.list_skills"))


def _apply(skill, form):
    skill.name = form.name.data.strip()
    skill.description = form.description.data or ""
    skill.category = form.category.data or "General"
    skill.difficulty = form.difficulty.data
    skill.start_date = form.start_date.data
    skill.target_date = form.target_date.data
    skill.proficiency = form.proficiency.data
    skill.target_proficiency = form.target_proficiency.data
    skill.status = form.status.data
    skill.notes = form.notes.data or ""


def _mastery_ok(skill, form):
    if form.status.data != "Mastered":
        return True
    report = skill_report(skill, current_user.weights())
    if can_master(skill, report, current_user.mastery_threshold):
        return True
    form.status.errors.append(
        f"Mastered needs mastery {current_user.mastery_threshold}% and proficiency at the target. Current mastery is {report['mastery']}%."
    )
    return False
