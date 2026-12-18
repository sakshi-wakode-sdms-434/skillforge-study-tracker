# SkillForge

Personal study and skill tracker for Raj More. It stores skills, topics, tasks, practice, milestones, a daily plan, reminders, and a study assistant.

## What works

- Register, login, logout, forgot password, and reset.
- Profile, study goals, reminder toggles, and mastery weights.
- Skills, topics, subtopics, tasks, and subtasks.
- Learning, practical, interview, video, and revision records.
- Mastery score from those records, not from task count alone.
- Dashboard charts, milestones, daily and weekly planner, calendar.
- Email and SMS when the keys are set. Every attempt is stored in the reminder log.
- A database assistant that answers from your own data. An external model is optional.
- Search, filters, sorting, and pages on tasks.

## Local setup (Windows PowerShell)

```powershell
cd C:\Users\stark\Desktop\skillforge-study-tracker
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
flask --app run.py db init
flask --app run.py db migrate -m "initial"
flask --app run.py db upgrade
python run.py
```

Open http://127.0.0.1:5000 and create an account.

If `db init` says the migrations folder already exists, skip `db init` and run `db migrate` then `db upgrade`.

## macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
flask --app run.py db init
flask --app run.py db migrate -m "initial"
flask --app run.py db upgrade
python run.py
```

## Tests

```powershell
.\.venv\Scripts\Activate.ps1
pytest
```

## Notifications

Email and SMS stay off until `.env` has real values.

- Mail: `MAIL_SERVER`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_DEFAULT_SENDER`
- SMS: `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER`
- Turn the toggles on in Profile.
- Use Test email and Test SMS on the Reminders page. If a key is missing, the log says failed. It does not pretend the message was sent.
- Without mail configured, a local password reset shows the link on screen only while debug is on.

The default contact values are `rajumore4019@gmail.com` and `+919370819180`. The brief also wrote `rajmore4019@gmail.com`. Change the email in Profile if the second spelling is the real inbox.

Local scheduler (optional):

```powershell
$env:SCHEDULER_ENABLED="1"
python run.py
```

Production should not use that. Use the cron command instead:

```powershell
python -m app.notifications.worker
```

## Render

1. Push this repo to GitHub.
2. Create a Render Blueprint from `render.yaml`, or create a PostgreSQL database and a web service yourself.
3. Set `FLASK_ENV=production`, `SECRET_KEY`, and `DATABASE_URL`.
4. Set mail and Twilio values only if you want messages.
5. Set `APP_BASE_URL` to the public https address.
6. Build command: `pip install -r requirements.txt`
7. Start command: `gunicorn wsgi:app`
8. Release command: `flask --app run.py db upgrade`
9. Add a cron job, schedule `30 2 * * *` (08:00 IST), command `python -m app.notifications.worker`, with the same `DATABASE_URL` and `SECRET_KEY`.
10. Health check: `/health`

Profile pictures are stored on local disk. Render's free disk is temporary. Use a disk or object store if pictures must survive a restart.

## Screenshots

Add dashboard, skill, and planner screenshots here after the first login.

## Limits

- The assistant uses your database first. It calls an external model only if `LLM_API_KEY` and `LLM_API_URL` are both set. That optional call is not required.
- Login rate limiting is in memory for this one process.
- Mastered status is blocked until the weighted score and proficiency target are both met.
