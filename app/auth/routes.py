import hashlib
import secrets
from datetime import timedelta

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.extensions import db
from app.forms import ForgotForm, LoginForm, RegisterForm, ResetForm
from app.models import PasswordResetToken, User, utcnow
from app.security import too_many
from app.services.notify import send_email

bp = Blueprint("auth", __name__, url_prefix="/auth")


def _hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data.lower()).first():
            form.email.errors.append("An account with this email already exists.")
        else:
            user = User(
                name=form.name.data.strip(),
                email=form.email.data.lower().strip(),
                mobile=(form.mobile.data or current_app.config["DEFAULT_NOTIFY_PHONE"]).strip(),
                timezone=current_app.config["DEFAULT_TIMEZONE"],
            )
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Account created.", "success")
            return redirect(url_for("dashboard.home"))
    return render_template("auth/register.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))
    form = LoginForm()
    if form.validate_on_submit():
        ip_key = f"login:{request.remote_addr}"
        if too_many(ip_key, current_app.config["LOGIN_RATE_LIMIT"], current_app.config["LOGIN_RATE_WINDOW"]):
            flash("Too many login attempts. Wait 15 minutes and try again.", "danger")
            return render_template("auth/login.html", form=form), 429
        user = User.query.filter_by(email=form.email.data.lower().strip()).first()
        if not user or not user.check_password(form.password.data):
            flash("Email or password is incorrect.", "danger")
        else:
            login_user(user, remember=form.remember.data)
            flash("Welcome back.", "success")
            nxt = request.args.get("next")
            if nxt and nxt.startswith("/"):
                return redirect(nxt)
            return redirect(url_for("dashboard.home"))
    return render_template("auth/login.html", form=form)


@bp.post("/logout")
@login_required
def logout():
    logout_user()
    flash("You are logged out.", "success")
    return redirect(url_for("auth.login"))


@bp.route("/forgot", methods=["GET", "POST"])
def forgot():
    form = ForgotForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower().strip()).first()
        flash("If that email exists, a reset link is ready.", "success")
        if user:
            raw = secrets.token_urlsafe(32)
            row = PasswordResetToken(
                user_id=user.id,
                token_hash=_hash(raw),
                expires_at=utcnow() + timedelta(hours=1),
            )
            db.session.add(row)
            db.session.commit()
            link = url_for("auth.reset", token=raw, _external=True)
            send_email(user, "SkillForge password reset", f"Reset your password: {link}")
            if not current_app.config.get("MAIL_SERVER") and current_app.debug:
                flash(f"Mail is not configured. Use this reset link: {link}", "warning")
        return redirect(url_for("auth.login"))
    return render_template("auth/forgot.html", form=form)


@bp.route("/reset/<token>", methods=["GET", "POST"])
def reset(token):
    row = PasswordResetToken.query.filter_by(token_hash=_hash(token), used=False).first()
    if not row or row.expires_at.replace(tzinfo=None) < utcnow().replace(tzinfo=None):
        flash("This reset link is invalid or expired.", "danger")
        return redirect(url_for("auth.forgot"))
    form = ResetForm()
    if form.validate_on_submit():
        row.user.set_password(form.password.data)
        row.used = True
        db.session.commit()
        flash("Password updated. Log in with the new password.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/reset.html", form=form)
