from datetime import date, timedelta

from tests.conftest import register
from app.extensions import db
from app.models import LearningActivity, NotificationLog, Subtask, Task, Topic
from app.services.notify import run_reminders
from app.services.progress import can_master, mandatory_open, skill_report, task_percent


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_register_login_and_protection(client):
    page = client.get("/skills/", follow_redirects=True)
    assert b"Log in" in page.data
    created = register(client)
    assert b"Dashboard" in created.data or b"Skills" in created.data
    client.post("/auth/logout", follow_redirects=True)
    denied = client.get("/dashboard", follow_redirects=True)
    assert b"Log in" in denied.data
    logged = client.post(
        "/auth/login",
        data={"email": "raj@example.com", "password": "password123"},
        follow_redirects=True,
    )
    assert logged.status_code == 200


def test_skill_topic_task_flow(client, app):
    register(client)
    skill = client.post(
        "/skills/new",
        data={
            "name": "Python",
            "description": "Basics",
            "category": "Language",
            "difficulty": "Beginner",
            "proficiency": 2,
            "target_proficiency": 8,
            "status": "Learning",
            "notes": "",
        },
        follow_redirects=True,
    )
    assert b"Python" in skill.data
    topic = client.post(
        "/topics/skill/1/new",
        data={
            "name": "Functions",
            "description": "",
            "parent_id": 0,
            "difficulty": "Beginner",
            "priority": "High",
            "status": "Not Started",
            "estimated_hours": 2,
            "actual_hours": 0,
            "notes": "",
        },
        follow_redirects=True,
    )
    assert b"Functions" in topic.data
    bad_dates = client.post(
        "/tasks/new",
        data={
            "title": "Practice functions",
            "description": "Write three functions",
            "skill_id": 1,
            "topic_id": 1,
            "start_date": "2026-12-20",
            "due_date": "2026-12-01",
            "priority": "High",
            "status": "Pending",
            "manual_percent": 10,
        },
        follow_redirects=True,
    )
    assert b"cannot be earlier" in bad_dates.data
    ok = client.post(
        "/tasks/new",
        data={
            "title": "Practice functions",
            "description": "Write three functions",
            "skill_id": 1,
            "topic_id": 1,
            "start_date": "2026-12-01",
            "due_date": "2026-12-20",
            "priority": "High",
            "status": "Pending",
            "manual_percent": 10,
        },
        follow_redirects=True,
    )
    assert b"Practice functions" in ok.data
    with app.app_context():
        task = db.session.get(Task, 1)
        task.subtasks.append(Subtask(title="Write examples", status="Not Started", is_mandatory=True))
        db.session.commit()
        task = db.session.get(Task, 1)
        assert task_percent(task) == 0
        assert mandatory_open(task)
    blocked = client.post(
        "/tasks/1/edit",
        data={
            "title": "Practice functions",
            "skill_id": 1,
            "topic_id": 1,
            "priority": "High",
            "status": "Completed",
            "manual_percent": 100,
        },
        follow_redirects=True,
    )
    assert b"mandatory" in blocked.data
    summary = client.get("/api/summary")
    assert summary.get_json()["skills"] == 1
    assert summary.get_json()["tasks"] == 1


def test_mastery_uses_activities_not_task_count(app):
    register_user(app)
    with app.app_context():
        from app.models import Skill, User

        user = db.session.get(User, 1)
        skill = Skill(user_id=user.id, name="Flask", proficiency=3, target_proficiency=8, status="Learning")
        topic = Topic(name="Routes", skill=skill, status="Learning")
        skill.tasks.append(Task(user_id=user.id, title="Done task", status="Completed", manual_percent=100))
        db.session.add(skill)
        db.session.commit()
        report = skill_report(skill, user.weights())
        assert report["completed_tasks"] == 1
        assert report["mastery"] == 0
        assert can_master(skill, report, user.mastery_threshold) is False
        db.session.add(LearningActivity(topic_id=topic.id, activity_type="learning", title="Read", status="Completed", progress=100))
        db.session.add(LearningActivity(topic_id=topic.id, activity_type="practical", title="Build", status="Completed", progress=100))
        db.session.add(LearningActivity(topic_id=topic.id, activity_type="interview", title="Explain", status="Completed", progress=100))
        db.session.add(LearningActivity(topic_id=topic.id, activity_type="video", title="Record", status="Completed", progress=100))
        db.session.add(LearningActivity(topic_id=topic.id, activity_type="revision", title="Review", status="Completed", progress=100))
        db.session.commit()
        report = skill_report(db.session.get(Skill, skill.id), user.weights())
        assert report["mastery"] == 100


def test_cycle_rejected(client):
    register(client)
    client.post(
        "/skills/new",
        data={"name": "SQL", "difficulty": "Beginner", "proficiency": 1, "target_proficiency": 5, "status": "Not Started"},
        follow_redirects=True,
    )
    client.post(
        "/topics/skill/1/new",
        data={"name": "Parent", "parent_id": 0, "difficulty": "Beginner", "priority": "Medium", "status": "Not Started"},
        follow_redirects=True,
    )
    client.post(
        "/topics/skill/1/new",
        data={"name": "Child", "parent_id": 1, "difficulty": "Beginner", "priority": "Medium", "status": "Not Started"},
        follow_redirects=True,
    )
    cycled = client.post(
        "/topics/1/edit",
        data={"name": "Parent", "parent_id": 2, "difficulty": "Beginner", "priority": "Medium", "status": "Not Started"},
        follow_redirects=True,
    )
    assert b"cannot be placed under itself" in cycled.data or b"Not a valid choice" in cycled.data


def test_reminder_not_duplicated(app):
    register_user(app)
    with app.app_context():
        from app.models import User

        user = db.session.get(User, 1)
        user.email_reminders = True
        task = Task(
            user_id=user.id,
            skill_id=_skill(user),
            title="Due tomorrow",
            status="Pending",
            due_date=date.today() + timedelta(days=1),
        )
        db.session.add(task)
        db.session.commit()
        run_reminders(user)
        run_reminders(user)
        rows = NotificationLog.query.filter_by(user_id=user.id, notification_type="upcoming").all()
        assert len(rows) == 1
        assert rows[0].status == "failed"


def test_milestone_and_dashboard(client):
    register(client)
    saved = client.post(
        "/milestones/new",
        data={"name": "Complete Python fundamentals", "skill_id": 0, "status": "Not Started", "progress": 20},
        follow_redirects=True,
    )
    assert b"Complete Python fundamentals" in saved.data
    page = client.get("/dashboard")
    assert page.status_code == 200
    assert b"Milestones" in page.data


def register_user(app):
    from app.models import User

    with app.app_context():
        user = User(name="Raj More", email="raj@example.com", mobile="+919370819180", timezone="Asia/Kolkata")
        user.set_password("password123")
        db.session.add(user)
        db.session.commit()


def _skill(user):
    from app.models import Skill

    skill = Skill(user_id=user.id, name="Python", status="Learning", proficiency=1, target_proficiency=8)
    db.session.add(skill)
    db.session.commit()
    return skill.id
