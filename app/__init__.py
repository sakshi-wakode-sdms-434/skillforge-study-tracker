import os

from flask import Flask, jsonify, render_template

from config import config_by_name
from app.extensions import csrf, db, login_manager, mail, migrate


def create_app(config_name=None):
    app = Flask(__name__)
    selected = config_name or os.getenv("FLASK_ENV", "development")
    app.config.from_object(config_by_name(selected))
    os.makedirs(app.config.get("UPLOAD_FOLDER", os.path.join(app.root_path, "static", "uploads")), exist_ok=True)
    app.config.setdefault("UPLOAD_FOLDER", os.path.join(app.root_path, "static", "uploads"))

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    mail.init_app(app)
    csrf.init_app(app)

    from app.auth.routes import bp as auth_bp
    from app.chatbot.routes import bp as chat_bp
    from app.dashboard.routes import bp as dash_bp
    from app.milestones.routes import bp as mile_bp
    from app.notifications.routes import bp as note_bp
    from app.planner.routes import bp as plan_bp
    from app.profile.routes import bp as profile_bp
    from app.skills.routes import bp as skill_bp
    from app.tasks.routes import bp as task_bp
    from app.topics.routes import bp as topic_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dash_bp)
    app.register_blueprint(skill_bp)
    app.register_blueprint(topic_bp)
    app.register_blueprint(task_bp)
    app.register_blueprint(mile_bp)
    app.register_blueprint(plan_bp)
    app.register_blueprint(note_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(profile_bp)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.errorhandler(404)
    def missing(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    def too_large(error):
        return render_template("errors/413.html"), 413

    if app.config.get("SCHEDULER_ENABLED"):
        from app.notifications.worker import start_scheduler

        start_scheduler(app)
    return app
