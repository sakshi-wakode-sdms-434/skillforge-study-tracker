from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import (
    BooleanField,
    DateField,
    IntegerField,
    PasswordField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Optional, URL

from app.models import DIFFICULTIES, PRIORITIES, SKILL_STATUSES, TASK_STATUSES

STATUS_CHOICES = [(item, item) for item in TASK_STATUSES]
SKILL_CHOICES = [(item, item) for item in SKILL_STATUSES]
PRIORITY_CHOICES = [(item, item) for item in PRIORITIES]
DIFFICULTY_CHOICES = [(item, item) for item in DIFFICULTIES]


class RegisterForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=120)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    mobile = StringField("Mobile", validators=[Optional(), Length(max=20)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8, max=128)])
    confirm = PasswordField("Confirm password", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Create account")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    remember = BooleanField("Remember me")
    submit = SubmitField("Log in")


class ForgotForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    submit = SubmitField("Send reset link")


class ResetForm(FlaskForm):
    password = PasswordField("New password", validators=[DataRequired(), Length(min=8, max=128)])
    confirm = PasswordField("Confirm password", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Update password")


class ProfileForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=120)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    mobile = StringField("Mobile", validators=[Optional(), Length(max=20)])
    timezone = StringField("Timezone", validators=[DataRequired(), Length(max=64)])
    picture = FileField("Profile picture", validators=[FileAllowed(["jpg", "jpeg", "png", "webp"])])
    daily_goal_minutes = IntegerField("Daily goal (minutes)", validators=[DataRequired(), NumberRange(min=15, max=720)])
    weekly_goal_minutes = IntegerField("Weekly goal (minutes)", validators=[DataRequired(), NumberRange(min=30, max=4000)])
    email_reminders = BooleanField("Email reminders")
    sms_reminders = BooleanField("SMS reminders")
    mastery_threshold = IntegerField("Mastery threshold %", validators=[DataRequired(), NumberRange(min=50, max=100)])
    weight_learning = IntegerField("Learning weight", validators=[DataRequired(), NumberRange(min=0, max=100)])
    weight_practical = IntegerField("Practical weight", validators=[DataRequired(), NumberRange(min=0, max=100)])
    weight_interview = IntegerField("Interview weight", validators=[DataRequired(), NumberRange(min=0, max=100)])
    weight_video = IntegerField("Video weight", validators=[DataRequired(), NumberRange(min=0, max=100)])
    weight_revision = IntegerField("Revision weight", validators=[DataRequired(), NumberRange(min=0, max=100)])
    submit = SubmitField("Save profile")


class SkillForm(FlaskForm):
    name = StringField("Skill name", validators=[DataRequired(), Length(max=120)])
    description = TextAreaField("Description", validators=[Optional()])
    category = StringField("Category", validators=[Optional(), Length(max=80)])
    difficulty = SelectField("Difficulty", choices=DIFFICULTY_CHOICES)
    start_date = DateField("Start date", validators=[Optional()])
    target_date = DateField("Target date", validators=[Optional()])
    proficiency = IntegerField("Current proficiency (1-10)", validators=[DataRequired(), NumberRange(min=1, max=10)])
    target_proficiency = IntegerField("Target proficiency (1-10)", validators=[DataRequired(), NumberRange(min=1, max=10)])
    status = SelectField("Status", choices=SKILL_CHOICES)
    notes = TextAreaField("Notes", validators=[Optional()])
    submit = SubmitField("Save skill")

    def validate(self, extra_validators=None):
        ok = super().validate(extra_validators=extra_validators)
        if self.start_date.data and self.target_date.data and self.target_date.data < self.start_date.data:
            self.target_date.errors.append("Target date cannot be earlier than the start date.")
            ok = False
        return ok


class TopicForm(FlaskForm):
    name = StringField("Topic name", validators=[DataRequired(), Length(max=160)])
    description = TextAreaField("Description", validators=[Optional()])
    parent_id = SelectField("Parent topic", coerce=int, validators=[Optional()])
    start_date = DateField("Start date", validators=[Optional()])
    target_date = DateField("Target date", validators=[Optional()])
    completed_date = DateField("Completion date", validators=[Optional()])
    difficulty = SelectField("Difficulty", choices=DIFFICULTY_CHOICES)
    priority = SelectField("Priority", choices=PRIORITY_CHOICES)
    status = SelectField("Status", choices=STATUS_CHOICES)
    estimated_hours = IntegerField("Estimated hours", validators=[Optional(), NumberRange(min=0, max=1000)])
    actual_hours = IntegerField("Actual hours", validators=[Optional(), NumberRange(min=0, max=1000)])
    notes = TextAreaField("Notes", validators=[Optional()])
    submit = SubmitField("Save topic")

    def validate(self, extra_validators=None):
        ok = super().validate(extra_validators=extra_validators)
        if self.start_date.data and self.target_date.data and self.target_date.data < self.start_date.data:
            self.target_date.errors.append("Target date cannot be earlier than the start date.")
            ok = False
        return ok


class TaskForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(max=200)])
    description = TextAreaField("Description", validators=[Optional()])
    skill_id = SelectField("Skill", coerce=int, validators=[DataRequired()])
    topic_id = SelectField("Topic", coerce=int, validators=[Optional()])
    start_date = DateField("Start date", validators=[Optional()])
    due_date = DateField("Due date", validators=[Optional()])
    priority = SelectField("Priority", choices=PRIORITY_CHOICES)
    estimated_hours = IntegerField("Estimated hours", validators=[Optional(), NumberRange(min=0, max=1000)])
    actual_hours = IntegerField("Actual hours", validators=[Optional(), NumberRange(min=0, max=1000)])
    status = SelectField("Status", choices=STATUS_CHOICES)
    manual_percent = IntegerField("Progress % (used only when there are no subtasks)", validators=[Optional(), NumberRange(min=0, max=100)])
    notes = TextAreaField("Notes", validators=[Optional()])
    submit = SubmitField("Save task")

    def validate(self, extra_validators=None):
        ok = super().validate(extra_validators=extra_validators)
        if self.start_date.data and self.due_date.data and self.due_date.data < self.start_date.data:
            self.due_date.errors.append("Due date cannot be earlier than the start date.")
            ok = False
        return ok


class SubtaskForm(FlaskForm):
    title = StringField("Subtask", validators=[DataRequired(), Length(max=200)])
    start_date = DateField("Start date", validators=[Optional()])
    due_date = DateField("Due date", validators=[Optional()])
    priority = SelectField("Priority", choices=PRIORITY_CHOICES)
    status = SelectField("Status", choices=STATUS_CHOICES)
    is_mandatory = BooleanField("Mandatory", default=True)
    notes = TextAreaField("Notes", validators=[Optional()])
    submit = SubmitField("Add subtask")

    def validate(self, extra_validators=None):
        ok = super().validate(extra_validators=extra_validators)
        if self.start_date.data and self.due_date.data and self.due_date.data < self.start_date.data:
            self.due_date.errors.append("Due date cannot be earlier than the start date.")
            ok = False
        return ok


class ActivityForm(FlaskForm):
    activity_type = SelectField(
        "Type",
        choices=[
            ("learning", "Learning"),
            ("practical", "Practical Implementation"),
            ("interview", "Interview Preparation"),
            ("video", "Video Explanation"),
            ("revision", "Revision"),
        ],
    )
    title = StringField("Title", validators=[DataRequired(), Length(max=200)])
    status = SelectField("Status", choices=STATUS_CHOICES)
    progress = IntegerField("Progress %", validators=[DataRequired(), NumberRange(min=0, max=100)])
    notes = TextAreaField("Notes", validators=[Optional()])
    submit = SubmitField("Save activity")


class InterviewForm(FlaskForm):
    question = TextAreaField("Question", validators=[DataRequired()])
    answer = TextAreaField("Answer", validators=[Optional()])
    readiness = IntegerField("Readiness %", validators=[DataRequired(), NumberRange(min=0, max=100)])
    submit = SubmitField("Save question")


class VideoForm(FlaskForm):
    video_url = StringField("Video URL or file reference", validators=[Optional(), Length(max=500)])
    recorded_on = DateField("Recording date", validators=[DataRequired()])
    confidence = IntegerField("Confidence 1-10", validators=[DataRequired(), NumberRange(min=1, max=10)])
    clarity = IntegerField("Clarity 1-10", validators=[DataRequired(), NumberRange(min=1, max=10)])
    communication = IntegerField("Communication 1-10", validators=[DataRequired(), NumberRange(min=1, max=10)])
    accuracy = IntegerField("Technical accuracy 1-10", validators=[DataRequired(), NumberRange(min=1, max=10)])
    notes = TextAreaField("Improvement notes", validators=[Optional()])
    submit = SubmitField("Save video practice")


class ResourceForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(max=200)])
    url = StringField("Link", validators=[DataRequired(), URL(), Length(max=500)])
    submit = SubmitField("Add link")


class MilestoneForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=200)])
    description = TextAreaField("Description", validators=[Optional()])
    skill_id = SelectField("Related skill", coerce=int, validators=[Optional()])
    target_date = DateField("Target date", validators=[Optional()])
    status = SelectField("Status", choices=STATUS_CHOICES)
    progress = IntegerField("Completion %", validators=[DataRequired(), NumberRange(min=0, max=100)])
    achieved_on = DateField("Achievement date", validators=[Optional()])
    submit = SubmitField("Save milestone")


class PlanForm(FlaskForm):
    title = StringField("Study block", validators=[DataRequired(), Length(max=200)])
    plan_date = DateField("Date", validators=[DataRequired()])
    start_time = StringField("Start time", validators=[Optional(), Length(max=8)])
    end_time = StringField("End time", validators=[Optional(), Length(max=8)])
    estimated_minutes = IntegerField("Estimated minutes", validators=[DataRequired(), NumberRange(min=5, max=720)])
    actual_minutes = IntegerField("Actual minutes", validators=[Optional(), NumberRange(min=0, max=720)])
    status = SelectField("Status", choices=[("Pending", "Pending"), ("Completed", "Completed"), ("Missed", "Missed")])
    notes = TextAreaField("Notes", validators=[Optional()])
    submit = SubmitField("Save plan")


class SessionForm(FlaskForm):
    session_date = DateField("Date", validators=[DataRequired()])
    minutes = IntegerField("Minutes", validators=[DataRequired(), NumberRange(min=1, max=720)])
    notes = TextAreaField("Notes", validators=[Optional()])
    submit = SubmitField("Log study time")


class ChatForm(FlaskForm):
    message = StringField("Ask", validators=[DataRequired(), Length(max=500)])
    submit = SubmitField("Ask")
