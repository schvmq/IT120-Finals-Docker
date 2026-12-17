from datetime import date

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for, session, abort

from app.auth import can_update_task_status, get_current_user, login_user, logout_user
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.repositories.team_repository import TeamRepository
from sqlalchemy.exc import IntegrityError
from app import db

main_bp = Blueprint("main", __name__)
task_repo = TaskRepository()
user_repo = UserRepository()
team_repo = TeamRepository()

STATUSES = ["pending", "in_progress", "done"]
PRIORITIES = ["low", "medium", "high"]


def current_team():
    team_id = session.get("team_id")
    team = team_repo.get(team_id) if isinstance(team_id, int) else None
    if not team:
        teams = team_repo.all()
        if not teams:
            abort(503)
        team = teams[0]
        session["team_id"] = team.id
    return team


@main_bp.app_context_processor
def inject_teams():
    return {
        "active_team": current_team(),
        "all_teams": team_repo.all(),
        "current_user": get_current_user(user_repo),
        "all_users": user_repo.all(),
    }


def scoped_task(task_id):
    task = task_repo.get_by_id(task_id, team_id=current_team().id)
    if not task:
        abort(404)
    return task


def parse_form(task=None):
    # Tasks always belong to the team selected in the sidebar.
    active_team_id = current_team().id
    if request.form.get("team_id", "").strip() not in ("", str(active_team_id)):
        return None, "Switch teams in the sidebar before creating a task."
    title = request.form.get("title", "").strip()
    if not title or len(title) > 150:
        return None, "Please enter a title of up to 150 characters."
    assignee = request.form.get("assigned_to", "").strip()
    if len(assignee) > 100:
        return None, "Assignee must be 100 characters or fewer."
    status = request.form.get("status", "pending")
    priority = request.form.get("priority", "medium")
    if status not in STATUSES or priority not in PRIORITIES:
        return None, "Invalid status or priority."
    raw_date = request.form.get("due_date", "").strip()
    try:
        due_date = date.fromisoformat(raw_date) if raw_date else None
    except ValueError:
        return None, "Please enter a valid due date."
    assignee_raw = request.form.get("assignee_id", "").strip()
    if request.form.get("assign_self") == "1":
        me = get_current_user(user_repo)
        if me is None:
            return None, "Sign in first to assign a task to yourself."
        assignee_raw = str(me.id)
    assignee_id = None
    if assignee_raw:
        try:
            assignee_id = int(assignee_raw)
        except ValueError:
            return None, "Please select a valid team member."
        if not any(u.id == assignee_id for u in team_repo.members(active_team_id)):
            return None, "Assignee must belong to the active team."
    return {
        "assignee_id": assignee_id,
        "title": title,
        "description": request.form.get("description", "").strip(),
        "assigned_to": assignee,
        "status": status,
        "priority": priority,
        "due_date": due_date,
    }, None


@main_bp.route("/")
def index():
    query = request.args.get("q", "").strip()[:100]
    status = request.args.get("status", "")
    priority = request.args.get("priority", "")
    sort = request.args.get("sort", "newest")
    view = request.args.get("view", "board")
    if view not in ("board", "list"):
        view = "board"
    tasks = task_repo.search(query=query, status=status, priority=priority, sort=sort, team_id=current_team().id)
    stats = task_repo.get_stats(current_team().id)
    return render_template(
        "index.html", tasks=tasks, stats=stats, statuses=STATUSES,
        priorities=PRIORITIES, active_status=status, active_priority=priority,
        query=query, sort=sort, view=view, today=date.today(), members=team_repo.members(current_team().id),
    )


@main_bp.route("/tasks/new", methods=["GET", "POST"])
def new_task():
    if request.method == "POST":
        fields, error = parse_form()
        if error:
            flash(error, "error")
            return render_template("task_form.html", task=None, statuses=STATUSES,
                                   priorities=PRIORITIES, form=request.form, members=team_repo.members(current_team().id)), 400
        task = task_repo.create(**fields, team_id=current_team().id)
        if request.accept_mimetypes.best == "application/json":
            return jsonify({"ok": True, "id": task.id, "team_id": current_team().id}), 201
        flash("Task successfully created.", "success")
        return redirect(url_for("main.index"))
    return render_template("task_form.html", task=None, statuses=STATUSES,
                           priorities=PRIORITIES, form={}, members=team_repo.members(current_team().id))


@main_bp.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
def edit_task(task_id):
    task = scoped_task(task_id)
    if request.method == "POST":
        fields, error = parse_form(task)
        if error:
            flash(error, "error")
            return render_template("task_form.html", task=task, statuses=STATUSES,
                                   priorities=PRIORITIES, form=request.form, members=team_repo.members(current_team().id)), 400
        if fields["status"] != task.status and not can_update_task_status(task, get_current_user(user_repo)):
            flash("Only the assigned member can update this task's status.", "error")
            return render_template("task_form.html", task=task, statuses=STATUSES,
                                   priorities=PRIORITIES, form=request.form, members=team_repo.members(current_team().id)), 403
        task_repo.update(task_id, team_id=current_team().id, **fields)
        flash("Task successfully updated.", "success")
        return redirect(url_for("main.index"))
    return render_template("task_form.html", task=task, statuses=STATUSES,
                           priorities=PRIORITIES, form={}, members=team_repo.members(current_team().id))


@main_bp.route("/tasks/<int:task_id>/status", methods=["POST"])
def change_status(task_id):
    task = scoped_task(task_id)
    if not can_update_task_status(task, get_current_user(user_repo)):
        flash("Only the assigned member can update this task's status.", "error")
        return redirect(request.referrer if request.referrer and request.referrer.startswith(request.host_url) else url_for("main.index"))
    status = request.form.get("status", "")
    if status not in STATUSES:
        flash("Invalid status.", "error")
    elif task_repo.update(task_id, team_id=current_team().id, status=status) is None:
        flash("Task not found.", "error")
    else:
        flash("Task status updated.", "success")
    return redirect(request.referrer if request.referrer and request.referrer.startswith(request.host_url) else url_for("main.index"))


@main_bp.route("/tasks/<int:task_id>/delete", methods=["POST"])
def delete_task(task_id):
    scoped_task(task_id)
    deleted = task_repo.delete(task_id, team_id=current_team().id)
    flash("Task deleted." if deleted else "Task not found.", "success" if deleted else "error")
    return redirect(url_for("main.index"))


@main_bp.route("/healthz")
def healthz():
    try:
        task_repo.get_all(current_team().id)
        return {"status": "ok", "database": "connected", "active_project_id": current_team().id}, 200
    except Exception:
        return {"status": "error"}, 500


@main_bp.route("/api/tasks/<int:task_id>/status", methods=["POST"])
def board_status(task_id):
    task = scoped_task(task_id)
    if not can_update_task_status(task, get_current_user(user_repo)):
        return jsonify({"ok": False, "error": "Only the assigned member can update this task's status."}), 403
    status = (request.get_json(silent=True) or {}).get("status")
    if status not in STATUSES:
        return jsonify({"ok": False, "error": "Invalid status"}), 400
    if task_repo.update(task_id, team_id=current_team().id, status=status) is None:
        return jsonify({"ok": False, "error": "Task not found"}), 404
    return jsonify({"ok": True})


@main_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user_id_raw = request.form.get("user_id", "").strip()
        identifier = request.form.get("identifier", "").strip()
        user = None
        if user_id_raw.isdigit():
            user = user_repo.get(int(user_id_raw))
        elif identifier:
            user = user_repo.find_by_identifier(identifier)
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


@main_bp.route("/members", methods=["GET", "POST"])
def members():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip() or None
        if not name or len(name) > 100 or (email and (len(email) > 255 or "@" not in email)):
            flash("Enter a valid name and optional email.", "error")
        else:
            try:
                existing = next((u for u in user_repo.all() if u.name.lower() == name.lower()), None)
                member = existing or user_repo.add(name, email)
                team_repo.add_member(current_team().id, member)
                flash("Member added to this project.", "success")
            except IntegrityError:
                db.session.rollback()
                flash("That name or email is already registered.", "error")
        return redirect(url_for("main.members"))
    return render_template("members.html", members=team_repo.members(current_team().id))


@main_bp.route("/members/<int:member_id>/delete", methods=["POST"])
def delete_member(member_id):
    member = user_repo.get(member_id)
    removed = team_repo.remove_member(current_team().id, member) if member else False
    flash("Team member removed." if removed else "Member not found.", "success" if removed else "error")
    return redirect(url_for("main.members"))


@main_bp.route("/teams/new", methods=["POST"])
def new_team():
    name = request.form.get("name", "").strip()
    if not name or len(name) > 120:
        flash("Enter a project name (maximum 120 characters).", "error")
    else:
        try:
            team = team_repo.create(name)
            session["team_id"] = team.id
            flash("Project created. Add team members to get started.", "success")
        except IntegrityError:
            db.session.rollback()
            flash("That project name already exists.", "error")
    return redirect(url_for("main.members"))


@main_bp.route("/teams/<int:team_id>/switch", methods=["POST"])
def switch_team(team_id):
    if not team_repo.get(team_id):
        abort(404)
    session["team_id"] = team_id
    destination = "main.members" if request.form.get("return_to") == "members" else "main.index"
    return redirect(url_for(destination))


@main_bp.route("/api/teams/<int:team_id>/members", methods=["GET"])
def team_member_options(team_id):
    """Return only members belonging to the requested team."""
    if team_repo.get(team_id) is None:
        return jsonify({"error": "Team not found"}), 404
    return jsonify({
        "team_id": team_id,
        "members": [{"id": member.id, "name": member.name}
                    for member in team_repo.members(team_id)],
    })
