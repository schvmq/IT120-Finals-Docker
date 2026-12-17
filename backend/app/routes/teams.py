"""Team workspace and member directory routes."""

from flask import abort, flash, jsonify, redirect, render_template, request, session, url_for
from sqlalchemy.exc import IntegrityError

from app import db
from app.auth import can_access_team, can_manage_members, get_current_user, is_team_leader
from app.routes import main_bp, team_repo, user_repo
from app.routes.helpers import current_team


@main_bp.route("/members", methods=["GET", "POST"])
def members():
    team = current_team()
    if request.method == "POST":
        if not can_manage_members(team, get_current_user(user_repo)):
            abort(403)
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip() or None
        if not name or len(name) > 100 or (email and (len(email) > 255 or "@" not in email)):
            flash("Enter a valid name and optional email.", "error")
        else:
            try:
                existing = next((u for u in user_repo.all() if u.name.lower() == name.lower()), None)
                member = existing or user_repo.add(name, email)
                team_repo.add_member(team.id, member)
                flash("Member added to this project.", "success")
            except IntegrityError:
                db.session.rollback()
                flash("That name or email is already registered.", "error")
        return redirect(url_for("main.members"))
    return render_template("members.html", members=team_repo.members(team.id))


@main_bp.route("/members/<int:member_id>/delete", methods=["POST"])
def delete_member(member_id):
    team = current_team()
    if not can_manage_members(team, get_current_user(user_repo)):
        abort(403)
    member = user_repo.get(member_id)
    removed = team_repo.remove_member(team.id, member) if member else False
    flash("Team member removed." if removed else "Member not found.", "success" if removed else "error")
    return redirect(url_for("main.members"))


@main_bp.route("/teams/new", methods=["POST"])
def new_team():
    name = request.form.get("name", "").strip()
    if not name or len(name) > 120:
        flash("Enter a project name (maximum 120 characters).", "error")
    else:
        try:
            me = get_current_user(user_repo)
            team = team_repo.create(name, leader_id=me.id if me else None)
            if me:
                team_repo.add_member(team.id, me)
            session["team_id"] = team.id
            flash("Project created. Add team members to get started.", "success")
        except IntegrityError:
            db.session.rollback()
            flash("That project name already exists.", "error")
    return redirect(url_for("main.members"))


@main_bp.route("/teams/<int:team_id>/switch", methods=["POST"])
def switch_team(team_id):
    team = team_repo.get(team_id)
    if not team:
        abort(404)
    if not can_access_team(team, get_current_user(user_repo)):
        abort(403)
    session["team_id"] = team_id
    destination = "main.members" if request.form.get("return_to") == "members" else "main.index"
    return redirect(url_for(destination))


@main_bp.route("/teams/<int:team_id>/delete", methods=["POST"])
def delete_team(team_id):
    team = team_repo.get(team_id)
    if not team:
        abort(404)
    if not is_team_leader(team, get_current_user(user_repo)):
        abort(403)
    if len(team_repo.all()) <= 1:
        flash("Cannot delete the only remaining team.", "error")
        return redirect(url_for("main.members"))
    name = team.name
    team_repo.delete(team_id)
    session.pop("team_id", None)
    flash(f"Deleted team '{name}'.", "success")
    return redirect(url_for("main.members"))


@main_bp.route("/api/teams/<int:team_id>/members", methods=["GET"])
def team_member_options(team_id):
    """Return only members belonging to the requested team."""
    team = team_repo.get(team_id)
    if team is None:
        return jsonify({"error": "Team not found"}), 404
    if not can_access_team(team, get_current_user(user_repo)):
        return jsonify({"error": "Forbidden"}), 403
    return jsonify({
        "team_id": team_id,
        "members": [{"id": m.id, "name": m.name} for m in team_repo.members(team_id)],
    })
