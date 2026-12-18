from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.forms import ActivityForm, InterviewForm, ResourceForm, TopicForm, VideoForm
from app.models import ACTIVITY_LABELS, InterviewPreparation, LearningActivity, Resource, Skill, Topic, VideoPractice
from app.services.progress import activity_scores, topic_mastery

bp = Blueprint("topics", __name__, url_prefix="/topics")


def _skill(skill_id):
    return Skill.query.filter_by(id=skill_id, user_id=current_user.id).first_or_404()


def _topic(topic_id):
    topic = db.session.get(Topic, topic_id)
    if topic is None or topic.skill.user_id != current_user.id:
        from flask import abort
        abort(404)
    return topic


def _parent_choices(skill, current=None):
    choices = [(0, "No parent")]
    for topic in skill.topics:
        if current and (topic.id == current.id or _creates_cycle(current, topic)):
            continue
        choices.append((topic.id, topic.name))
    return choices


def _creates_cycle(topic, candidate):
    seen = set()
    cursor = candidate
    while cursor:
        if cursor.id == topic.id or cursor.id in seen:
            return True
        seen.add(cursor.id)
        cursor = cursor.parent
    return False


@bp.route("/skill/<int:skill_id>/new", methods=["GET", "POST"])
@login_required
def create(skill_id):
    skill = _skill(skill_id)
    form = TopicForm()
    form.parent_id.choices = _parent_choices(skill)
    if form.validate_on_submit():
        topic = Topic(skill_id=skill.id)
        if not _save(topic, form, skill):
            return render_template("topics/form.html", form=form, skill=skill, title="New topic")
        db.session.add(topic)
        db.session.commit()
        flash("Topic saved.", "success")
        return redirect(url_for("topics.detail", topic_id=topic.id))
    return render_template("topics/form.html", form=form, skill=skill, title="New topic")


@bp.route("/<int:topic_id>/edit", methods=["GET", "POST"])
@login_required
def edit(topic_id):
    topic = _topic(topic_id)
    form = TopicForm(obj=topic)
    form.parent_id.choices = _parent_choices(topic.skill, topic)
    if form.validate_on_submit():
        if not _save(topic, form, topic.skill):
            return render_template("topics/form.html", form=form, skill=topic.skill, title="Edit topic")
        db.session.commit()
        flash("Topic updated.", "success")
        return redirect(url_for("topics.detail", topic_id=topic.id))
    form.parent_id.data = topic.parent_id or 0
    return render_template("topics/form.html", form=form, skill=topic.skill, title="Edit topic")


@bp.get("/<int:topic_id>")
@login_required
def detail(topic_id):
    topic = _topic(topic_id)
    weights = current_user.weights()
    return render_template(
        "topics/detail.html",
        topic=topic,
        scores=activity_scores(topic),
        mastery=topic_mastery(topic, weights),
        labels=ACTIVITY_LABELS,
        activity_form=ActivityForm(),
        interview_form=InterviewForm(),
        video_form=VideoForm(),
        resource_form=ResourceForm(),
        children=topic.children,
    )


@bp.post("/<int:topic_id>/delete")
@login_required
def delete(topic_id):
    topic = _topic(topic_id)
    skill_id = topic.skill_id
    db.session.delete(topic)
    db.session.commit()
    flash("Topic deleted.", "success")
    return redirect(url_for("skills.detail", skill_id=skill_id))


@bp.post("/<int:topic_id>/activities")
@login_required
def add_activity(topic_id):
    topic = _topic(topic_id)
    form = ActivityForm()
    if form.validate_on_submit():
        db.session.add(
            LearningActivity(
                topic_id=topic.id,
                activity_type=form.activity_type.data,
                title=form.title.data.strip(),
                status=form.status.data,
                progress=form.progress.data,
                notes=form.notes.data or "",
            )
        )
        db.session.commit()
        flash("Activity saved.", "success")
    else:
        flash("Check the activity fields.", "danger")
    return redirect(url_for("topics.detail", topic_id=topic.id))


@bp.post("/<int:topic_id>/interview")
@login_required
def add_interview(topic_id):
    topic = _topic(topic_id)
    form = InterviewForm()
    if form.validate_on_submit():
        db.session.add(
            InterviewPreparation(
                topic_id=topic.id,
                question=form.question.data.strip(),
                answer=form.answer.data or "",
                readiness=form.readiness.data,
            )
        )
        db.session.commit()
        flash("Interview question saved.", "success")
    else:
        flash("Question and readiness are required.", "danger")
    return redirect(url_for("topics.detail", topic_id=topic.id))


@bp.post("/<int:topic_id>/videos")
@login_required
def add_video(topic_id):
    topic = _topic(topic_id)
    form = VideoForm()
    if form.validate_on_submit():
        db.session.add(
            VideoPractice(
                topic_id=topic.id,
                video_url=(form.video_url.data or "").strip(),
                recorded_on=form.recorded_on.data,
                confidence=form.confidence.data,
                clarity=form.clarity.data,
                communication=form.communication.data,
                accuracy=form.accuracy.data,
                notes=form.notes.data or "",
            )
        )
        db.session.commit()
        flash("Video practice saved.", "success")
    else:
        flash("Check the video scores. Each score must be from 1 to 10.", "danger")
    return redirect(url_for("topics.detail", topic_id=topic.id))


@bp.post("/<int:topic_id>/resources")
@login_required
def add_resource(topic_id):
    topic = _topic(topic_id)
    form = ResourceForm()
    if form.validate_on_submit():
        db.session.add(Resource(topic_id=topic.id, title=form.title.data.strip(), url=form.url.data.strip()))
        db.session.commit()
        flash("Resource added.", "success")
    else:
        flash("Enter a title and a valid link.", "danger")
    return redirect(url_for("topics.detail", topic_id=topic.id))


def _save(topic, form, skill):
    parent_id = form.parent_id.data or 0
    parent = None
    if parent_id:
        parent = Topic.query.filter_by(id=parent_id, skill_id=skill.id).first()
        if not parent:
            form.parent_id.errors.append("Pick a topic from this skill.")
            return False
        if topic.id and _creates_cycle(topic, parent):
            form.parent_id.errors.append("A topic cannot be placed under itself or its own child.")
            return False
    topic.name = form.name.data.strip()
    topic.description = form.description.data or ""
    topic.parent = parent
    topic.start_date = form.start_date.data
    topic.target_date = form.target_date.data
    topic.completed_date = form.completed_date.data
    topic.difficulty = form.difficulty.data
    topic.priority = form.priority.data
    topic.status = form.status.data
    topic.estimated_hours = form.estimated_hours.data or 0
    topic.actual_hours = form.actual_hours.data or 0
    topic.notes = form.notes.data or ""
    return True
