from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, login_manager

SKILL_STATUSES = ("Not Started", "Learning", "Practicing", "On Hold", "Completed", "Mastered")
TASK_STATUSES = (
    "Not Started",
    "Pending",
    "In Progress",
    "On Hold",
    "Deferred",
    "Blocked",
    "Completed",
    "Cancelled",
)
PRIORITIES = ("Critical", "High", "Medium", "Low")
DIFFICULTIES = ("Beginner", "Intermediate", "Advanced")
ACTIVITY_TYPES = ("learning", "practical", "interview", "video", "revision")
ACTIVITY_LABELS = {
    "learning": "Learning",
    "practical": "Practical Implementation",
    "interview": "Interview Preparation",
    "video": "Video Explanation",
    "revision": "Revision",
}
CLOSED_TASK = {"Completed", "Cancelled"}


def utcnow():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    mobile = db.Column(db.String(20), nullable=False, default="")
    timezone = db.Column(db.String(64), nullable=False, default="Asia/Kolkata")
    password_hash = db.Column(db.String(255), nullable=False)
    picture = db.Column(db.String(255))
    daily_goal_minutes = db.Column(db.Integer, nullable=False, default=120)
    weekly_goal_minutes = db.Column(db.Integer, nullable=False, default=600)
    email_reminders = db.Column(db.Boolean, nullable=False, default=True)
    sms_reminders = db.Column(db.Boolean, nullable=False, default=False)
    mastery_threshold = db.Column(db.Integer, nullable=False, default=80)
    weight_learning = db.Column(db.Integer, nullable=False, default=25)
    weight_practical = db.Column(db.Integer, nullable=False, default=30)
    weight_interview = db.Column(db.Integer, nullable=False, default=20)
    weight_video = db.Column(db.Integer, nullable=False, default=15)
    weight_revision = db.Column(db.Integer, nullable=False, default=10)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    skills = db.relationship("Skill", back_populates="user", cascade="all, delete-orphan")
    tasks = db.relationship("Task", back_populates="user", cascade="all, delete-orphan")
    milestones = db.relationship("Milestone", back_populates="user", cascade="all, delete-orphan")
    plans = db.relationship("DailyPlan", back_populates="user", cascade="all, delete-orphan")
    sessions = db.relationship("StudySession", back_populates="user", cascade="all, delete-orphan")
    notifications = db.relationship("NotificationLog", back_populates="user", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def weights(self):
        return {
            "learning": self.weight_learning,
            "practical": self.weight_practical,
            "interview": self.weight_interview,
            "video": self.weight_video,
            "revision": self.weight_revision,
        }


class PasswordResetToken(db.Model):
    __tablename__ = "password_reset_tokens"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = db.Column(db.String(255), nullable=False, unique=True)
    expires_at = db.Column(db.DateTime, nullable=False)
    used = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    user = db.relationship("User")


class Skill(db.Model):
    __tablename__ = "skills"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, default="")
    category = db.Column(db.String(80), default="General")
    difficulty = db.Column(db.String(32), default="Beginner")
    start_date = db.Column(db.Date)
    target_date = db.Column(db.Date)
    proficiency = db.Column(db.Integer, nullable=False, default=1)
    target_proficiency = db.Column(db.Integer, nullable=False, default=8)
    status = db.Column(db.String(32), nullable=False, default="Not Started")
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)
    user = db.relationship("User", back_populates="skills")
    topics = db.relationship("Topic", back_populates="skill", cascade="all, delete-orphan")
    tasks = db.relationship("Task", back_populates="skill", cascade="all, delete-orphan")
    milestones = db.relationship("Milestone", back_populates="skill")
    resources = db.relationship("Resource", back_populates="skill", cascade="all, delete-orphan")

    __table_args__ = (db.UniqueConstraint("user_id", "name", name="uq_skill_user_name"),)


class Topic(db.Model):
    __tablename__ = "topics"
    id = db.Column(db.Integer, primary_key=True)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    parent_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="SET NULL"), index=True)
    name = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, default="")
    start_date = db.Column(db.Date)
    target_date = db.Column(db.Date)
    completed_date = db.Column(db.Date)
    difficulty = db.Column(db.String(32), default="Beginner")
    priority = db.Column(db.String(16), default="Medium")
    status = db.Column(db.String(32), nullable=False, default="Not Started")
    estimated_hours = db.Column(db.Float, default=0)
    actual_hours = db.Column(db.Float, default=0)
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)
    skill = db.relationship("Skill", back_populates="topics")
    parent = db.relationship("Topic", remote_side=[id], backref=db.backref("children", cascade="all"))
    tasks = db.relationship("Task", back_populates="topic")
    activities = db.relationship("LearningActivity", back_populates="topic", cascade="all, delete-orphan")
    interviews = db.relationship("InterviewPreparation", back_populates="topic", cascade="all, delete-orphan")
    videos = db.relationship("VideoPractice", back_populates="topic", cascade="all, delete-orphan")
    resources = db.relationship("Resource", back_populates="topic", cascade="all, delete-orphan")


class Task(db.Model):
    __tablename__ = "tasks"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="SET NULL"), index=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default="")
    start_date = db.Column(db.Date)
    due_date = db.Column(db.Date, index=True)
    priority = db.Column(db.String(16), nullable=False, default="Medium", index=True)
    estimated_hours = db.Column(db.Float, default=0)
    actual_hours = db.Column(db.Float, default=0)
    status = db.Column(db.String(32), nullable=False, default="Not Started", index=True)
    manual_percent = db.Column(db.Integer, nullable=False, default=0)
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)
    user = db.relationship("User", back_populates="tasks")
    skill = db.relationship("Skill", back_populates="tasks")
    topic = db.relationship("Topic", back_populates="tasks")
    subtasks = db.relationship("Subtask", back_populates="task", cascade="all, delete-orphan")
    resources = db.relationship("Resource", back_populates="task", cascade="all, delete-orphan")


class Subtask(db.Model):
    __tablename__ = "subtasks"
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    start_date = db.Column(db.Date)
    due_date = db.Column(db.Date)
    priority = db.Column(db.String(16), nullable=False, default="Medium")
    status = db.Column(db.String(32), nullable=False, default="Not Started")
    is_mandatory = db.Column(db.Boolean, nullable=False, default=True)
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)
    task = db.relationship("Task", back_populates="subtasks")


class LearningActivity(db.Model):
    __tablename__ = "learning_activities"
    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="CASCADE"), nullable=False, index=True)
    activity_type = db.Column(db.String(32), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    status = db.Column(db.String(32), nullable=False, default="Not Started")
    progress = db.Column(db.Integer, nullable=False, default=0)
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)
    topic = db.relationship("Topic", back_populates="activities")


class InterviewPreparation(db.Model):
    __tablename__ = "interview_preparations"
    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="CASCADE"), nullable=False, index=True)
    question = db.Column(db.Text, nullable=False)
    answer = db.Column(db.Text, default="")
    readiness = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    topic = db.relationship("Topic", back_populates="interviews")


class VideoPractice(db.Model):
    __tablename__ = "video_practices"
    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="CASCADE"), nullable=False, index=True)
    video_url = db.Column(db.String(500), default="")
    recorded_on = db.Column(db.Date, nullable=False)
    confidence = db.Column(db.Integer, nullable=False)
    clarity = db.Column(db.Integer, nullable=False)
    communication = db.Column(db.Integer, nullable=False)
    accuracy = db.Column(db.Integer, nullable=False)
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    topic = db.relationship("Topic", back_populates="videos")


class Milestone(db.Model):
    __tablename__ = "milestones"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id", ondelete="SET NULL"), index=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default="")
    target_date = db.Column(db.Date)
    status = db.Column(db.String(32), nullable=False, default="Not Started")
    progress = db.Column(db.Integer, nullable=False, default=0)
    achieved_on = db.Column(db.Date)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)
    user = db.relationship("User", back_populates="milestones")
    skill = db.relationship("Skill", back_populates="milestones")


class StudySession(db.Model):
    __tablename__ = "study_sessions"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_date = db.Column(db.Date, nullable=False, index=True)
    minutes = db.Column(db.Integer, nullable=False)
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    user = db.relationship("User", back_populates="sessions")


class DailyPlan(db.Model):
    __tablename__ = "daily_plans"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    task_id = db.Column(db.Integer, db.ForeignKey("tasks.id", ondelete="SET NULL"))
    plan_date = db.Column(db.Date, nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    start_time = db.Column(db.String(8))
    end_time = db.Column(db.String(8))
    estimated_minutes = db.Column(db.Integer, nullable=False, default=30)
    actual_minutes = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(32), nullable=False, default="Pending")
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)
    user = db.relationship("User", back_populates="plans")
    task = db.relationship("Task")


class NotificationLog(db.Model):
    __tablename__ = "notification_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    task_id = db.Column(db.Integer, db.ForeignKey("tasks.id", ondelete="SET NULL"))
    notification_type = db.Column(db.String(64), nullable=False)
    channel = db.Column(db.String(16), nullable=False)
    recipient = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(32), nullable=False)
    error = db.Column(db.Text, default="")
    dedup_key = db.Column(db.String(255), unique=True)
    sent_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)
    user = db.relationship("User", back_populates="notifications")
    task = db.relationship("Task")


class Resource(db.Model):
    __tablename__ = "resources"
    id = db.Column(db.Integer, primary_key=True)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), index=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="CASCADE"), index=True)
    task_id = db.Column(db.Integer, db.ForeignKey("tasks.id", ondelete="CASCADE"), index=True)
    title = db.Column(db.String(200), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    skill = db.relationship("Skill", back_populates="resources")
    topic = db.relationship("Topic", back_populates="resources")
    task = db.relationship("Task", back_populates="resources")


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
