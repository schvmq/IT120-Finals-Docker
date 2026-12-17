"""Task dashboard, creation, editing, and deletion routes."""

from datetime import date

from flask import flash, jsonify, redirect, render_template, request, url_for

from app.auth import can_create_task, can_edit_task, can_update_task_status, get_current_user
from app.routes import main_bp, task_repo, team_repo, user_repo
from app.routes.helpers import PRIORITIES, STATUSES, current_team, parse_task_form, scoped_task


@main_bp.route("/")
def index():
    query = request.args.get("q", "").strip()[:100]
    status = request.args.get("status", "")
    priority = request.args.get("priority", "")
    sort = request.args.get("sort", "newest")
    view = request.args.get("view", "board")
    if view not in ("board", "list"):
        view = "board"
    team_id = current_team().id
    tasks = task_repo.search(query=query, status=status, priority=priority, sort=sort, team_id=team_id)
    stats = task_repo.get_stats(team_id)
    return render_template(
        "index.html", tasks=tasks, stats=stats, statuses=STATUSES,
        priorities=PRIORITIES, active_status=status, active_priority=priority,
        query=query, sort=sort, view=view, today=date.today(), members=team_repo.members(team_id),
    )


@main_bp.route("/tasks/new", methods=["GET", "POST"])
def new_task():
    team = current_team()
    user = get_current_user(user_repo)
    if not can_create_task(team, user):
        if request.accept_mimetypes.best == "application/json":
            return jsonify({"ok": False, "error": "Only the team leader can create and assign tasks."}), 403
        flash("Only the team leader can create and assign tasks.", "error")
        return redirect(url_for("main.index"))
    members = team_repo.members(team.id)
    if request.method == "POST":
        fields, error = parse_task_form()
        if error:
            flash(error, "error")
            return render_template("task_form.html", task=None, statuses=STATUSES,
                                   priorities=PRIORITIES, form=request.form, members=members), 400
        task = task_repo.create(**fields, team_id=team.id)
        if request.accept_mimetypes.best == "application/json":
            return jsonify({"ok": True, "id": task.id, "team_id": team.id}), 201
        flash("Task successfully created.", "success")
        return redirect(url_for("main.index"))
    return render_template("task_form.html", task=None, statuses=STATUSES,
                           priorities=PRIORITIES, form={}, members=members)


@main_bp.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
def edit_task(task_id):
    team = current_team()
    user = get_current_user(user_repo)
    task = scoped_task(task_id)
    if not can_edit_task(task, team, user):
        flash("Only the team leader can edit a task, and only before it is In Progress.", "error")
        return (render_template("task_form.html", task=task, statuses=STATUSES, priorities=PRIORITIES,
                                form=request.form, members=team_repo.members(team.id)), 403) if request.method == "POST" else redirect(url_for("main.index"))
    members = team_repo.members(team.id)
    if request.method == "POST":
        fields, error = parse_task_form()
        if error:
            flash(error, "error")
            return render_template("task_form.html", task=task, statuses=STATUSES,
                                   priorities=PRIORITIES, form=request.form, members=members), 400
        if fields["status"] != task.status and not can_update_task_status(task, user):
            flash("Only the assigned member can update this task's status.", "error")
            return render_template("task_form.html", task=task, statuses=STATUSES,
                                   priorities=PRIORITIES, form=request.form, members=members), 403
        task_repo.update(task_id, team_id=team.id, **fields)
        flash("Task successfully updated.", "success")
        return redirect(url_for("main.index"))
    return render_template("task_form.html", task=task, statuses=STATUSES,
                           priorities=PRIORITIES, form={}, members=members)


@main_bp.route("/tasks/<int:task_id>/delete", methods=["POST"])
def delete_task(task_id):
    team = current_team()
    task = scoped_task(task_id)
    if not can_edit_task(task, team, get_current_user(user_repo)):
        flash("Only the team leader can delete a task while it is Pending.", "error")
        return redirect(url_for("main.index"))
    deleted = task_repo.delete(task_id, team_id=team.id)
    flash("Task deleted." if deleted else "Task not found.", "success" if deleted else "error")
    return redirect(url_for("main.index"))
