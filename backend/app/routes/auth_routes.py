"""Simple session login and logout routes."""

from flask import flash, redirect, render_template, request, url_for

from app.auth import login_user, logout_user
from app.routes import main_bp, user_repo


@main_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user_id_raw = request.form.get("user_id", "").strip()
        identifier = request.form.get("identifier", "").strip()
        user = user_repo.get(int(user_id_raw)) if user_id_raw.isdigit() else user_repo.find_by_identifier(identifier)
        if user is None:
            flash("Member not found. Enter a registered name/email or select a member.", "error")
            return render_template("login.html", users=user_repo.all()), 404
        login_user(user)
        flash(f"Signed in as {user.name}.", "success")
        return redirect(url_for("main.index"))
    return render_template("login.html", users=user_repo.all())


@main_bp.route("/logout", methods=["POST"])
def logout():
    logout_user()
    flash("Signed out.", "success")
    return redirect(url_for("main.index"))
