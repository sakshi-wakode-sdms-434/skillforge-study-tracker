from flask import Blueprint, redirect, render_template, session, url_for
from flask_login import current_user, login_required

from app.forms import ChatForm
from app.services.assistant import reply

bp = Blueprint("chatbot", __name__, url_prefix="/assistant")


@bp.route("/", methods=["GET", "POST"])
@login_required
def chat():
    form = ChatForm()
    history = session.get("chat_history", [])
    if form.validate_on_submit():
        question = form.message.data.strip()
        answer = reply(current_user, question)
        history.append({"role": "you", "text": question})
        history.append({"role": "assistant", "text": answer})
        session["chat_history"] = history[-20:]
        return redirect(url_for("chatbot.chat"))
    return render_template("chatbot/chat.html", form=form, history=history)


@bp.post("/clear")
@login_required
def clear():
    session["chat_history"] = []
    return redirect(url_for("chatbot.chat"))
