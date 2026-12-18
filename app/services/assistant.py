from datetime import date

from app.models import Task
from app.services.progress import is_overdue, skill_report


def reply(user, text):
    question = (text or "").strip()
    answer = _local(user, question.lower())
    return _optional_model(question, answer) or answer


def _optional_model(question, local):
    from flask import current_app

    key = current_app.config.get("LLM_API_KEY")
    url = current_app.config.get("LLM_API_URL")
    if not key or not url:
        return None
    try:
        import json
        from urllib.request import Request, urlopen

        payload = json.dumps(
            {
                "model": current_app.config.get("LLM_MODEL") or "gpt-4o-mini",
                "messages": [
                    {"role": "system", "content": "You are a study coach. Prefer the tracker facts."},
                    {"role": "user", "content": f"Tracker facts:\n{local}\n\nQuestion: {question}"},
                ],
            }
        ).encode()
        request = Request(
            url,
            data=payload,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        )
        with urlopen(request, timeout=8) as response:
            data = json.loads(response.read().decode())
        return data["choices"][0]["message"]["content"]
    except Exception:
        return None


def _local(user, question):
    today = date.today()
    tasks = Task.query.filter_by(user_id=user.id).all()
    overdue = [task for task in tasks if is_overdue(task, today)]
    pending = [task for task in tasks if task.status in {"Pending", "Not Started", "In Progress"}]
    if any(word in question for word in ("overdue", "late")):
        if not overdue:
            return "No overdue tasks. You are clear for today."
        lines = [f"- {task.title} (due {task.due_date})" for task in overdue[:8]]
        return "Overdue tasks:\n" + "\n".join(lines)
    if any(word in question for word in ("pending", "left", "todo")):
        if not pending:
            return "No open tasks."
        lines = [f"- {task.title} [{task.status}]" for task in pending[:8]]
        return "Open tasks:\n" + "\n".join(lines)
    if "interview" in question:
        return (
            "For the topic you name, add 5 questions: what it is, why it is used, "
            "a small code example, one common bug, and one trade-off. Write the answer in your own words, then say it aloud."
        )
    if any(word in question for word in ("break", "subtask", "split")):
        return (
            "Split the topic into four tasks: 1) read and write notes, 2) code one small example, "
            "3) answer three interview questions, 4) record a two-minute explanation. Put a due date on each."
        )
    if "revision" in question:
        return "Revise in four passes: same day, after 2 days, after 7 days, then a short final check without notes."
    if any(word in question for word in ("next", "recommend", "study")):
        skills = list(user.skills)
        if not skills:
            return "Add a skill first. Start with Python if you are new to the stack."
        reports = [(skill, skill_report(skill, user.weights(), today)) for skill in skills]
        reports.sort(key=lambda item: item[1]["mastery"])
        skill, report = reports[0]
        return f"Study {skill.name} next. Mastery is {report['mastery']}%. {report['next']}"
    if any(word in question for word in ("summary", "progress", "today")):
        done = sum(1 for task in tasks if task.status == "Completed")
        return (
            f"You have {len(list(user.skills))} skills, {len(tasks)} tasks, "
            f"{done} completed, and {len(overdue)} overdue."
        )
    return (
        "I can help with: overdue tasks, pending tasks, what to study next, "
        "how to split a topic, interview practice, revision, and today's summary."
    )
