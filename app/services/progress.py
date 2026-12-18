from datetime import date

from app.models import ACTIVITY_TYPES, CLOSED_TASK


def task_percent(task):
    subs = list(task.subtasks)
    if not subs:
        return max(0, min(100, task.manual_percent or 0))
    done = sum(1 for item in subs if item.status == "Completed")
    return round(100 * done / len(subs))


def subtask_counts(task):
    subs = list(task.subtasks)
    done = sum(1 for item in subs if item.status == "Completed")
    return done, len(subs) - done, len(subs)


def mandatory_open(task):
    return [item for item in task.subtasks if item.is_mandatory and item.status != "Completed"]


def is_overdue(task, today=None):
    today = today or date.today()
    return bool(task.due_date and task.due_date < today and task.status not in CLOSED_TASK)


def activity_scores(topic):
    scores = {}
    for kind in ACTIVITY_TYPES:
        rows = [row for row in topic.activities if row.activity_type == kind]
        if kind == "interview" and topic.interviews:
            extra = sum(min(100, max(0, row.readiness)) for row in topic.interviews) / len(topic.interviews)
            if rows:
                scores[kind] = round((sum(row.progress for row in rows) / len(rows) + extra) / 2)
            else:
                scores[kind] = round(extra)
            continue
        if kind == "video" and topic.videos:
            extra = sum((row.confidence + row.clarity + row.communication + row.accuracy) * 2.5 for row in topic.videos) / len(topic.videos)
            if rows:
                scores[kind] = round((sum(row.progress for row in rows) / len(rows) + extra) / 2)
            else:
                scores[kind] = round(extra)
            continue
        scores[kind] = round(sum(row.progress for row in rows) / len(rows)) if rows else 0
    return scores


def weighted_score(scores, weights):
    total = sum(max(0, weights.get(key, 0)) for key in ACTIVITY_TYPES)
    if total <= 0:
        return 0
    raw = sum(scores.get(key, 0) * max(0, weights.get(key, 0)) for key in ACTIVITY_TYPES)
    return round(raw / total)


def topic_mastery(topic, weights):
    return weighted_score(activity_scores(topic), weights)


def skill_report(skill, weights, today=None):
    today = today or date.today()
    topics = list(skill.topics)
    tasks = list(skill.tasks)
    topic_scores = [topic_mastery(topic, weights) for topic in topics]
    mastery = round(sum(topic_scores) / len(topic_scores)) if topic_scores else 0
    completed_topics = [topic for topic in topics if topic.status in {"Completed", "Mastered"}]
    completed_tasks = [task for task in tasks if task.status == "Completed"]
    overdue = [task for task in tasks if is_overdue(task, today)]
    done_sub = 0
    for task in tasks:
        done_sub += subtask_counts(task)[0]
    parts = {"learning": [], "practical": [], "interview": [], "video": [], "revision": []}
    for topic in topics:
        scores = activity_scores(topic)
        for key in parts:
            parts[key].append(scores[key])
    components = {key: (round(sum(values) / len(values)) if values else 0) for key, values in parts.items()}
    gap = max(0, skill.target_proficiency - skill.proficiency)
    return {
        "mastery": mastery,
        "components": components,
        "total_topics": len(topics),
        "completed_topics": len(completed_topics),
        "pending_topics": len(topics) - len(completed_topics),
        "total_tasks": len(tasks),
        "completed_tasks": len(completed_tasks),
        "pending_tasks": len(tasks) - len(completed_tasks),
        "overdue_tasks": len(overdue),
        "completed_subtasks": done_sub,
        "gap": gap,
        "next": _next_step(components, topics),
    }


def _next_step(components, topics):
    if not topics:
        return "Add the first topic for this skill."
    weakest = min(components, key=components.get)
    names = {
        "learning": "Read and take notes on the weakest topic.",
        "practical": "Write code or a mini project for the weakest topic.",
        "interview": "Add interview questions and practice explaining them.",
        "video": "Record a short explanation and score it.",
        "revision": "Do a revision pass on topics you already studied.",
    }
    return names[weakest]


def can_master(skill, report, threshold):
    return report["mastery"] >= threshold and skill.proficiency >= skill.target_proficiency
