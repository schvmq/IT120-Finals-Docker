"""Task dashboard, creation, editing, and deletion routes."""

from datetime import date

from flask import flash, jsonify, redirect, render_template, request, url_for

from app.auth import can_update_task_status, get_current_user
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
    members = team_repo.members(current_team().id)
    if request.method == "POST":
        fields, error = parse_task_form()
        if error:
            flash(error, "error")
            return render_template("task_form.html", task=None, statuses=STATUSES,
                                   priorities=PRIORITIES, form=request.form, members=members), 400
        task = task_repo.create(**fields, team_id=current_team().id)
        if request.accept_mimetypes.best == "application/json":
            return jsonify({"ok": True, "id": task.id, "team_id": current_team().id}), 201
        flash("Task successfully created.", "success")
        return redirect(url_for("main.index"))
    return render_template("task_form.html", task=None, statuses=STATUSES,
                           priorities=PRIORITIES, form={}, members=members)


@main_bp.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
def edit_task(task_id):
    task = scoped_task(task_id)
    members = team_repo.members(current_team().id)
    if request.method == "POST":
        fields, error = parse_task_form()
        if error:
            flash(error, "error")
            return render_template("task_form.html", task=task, statuses=STATUSES,
                                   priorities=PRIORITIES, form=request.form, members=members), 400
        if fields["status"] != task.status and not can_update_task_status(task, get_current_user(user_repo)):
            flash("Only the assigned member can update this task's status.", "error")
            return render_template("task_form.html", task=task, statuses=STATUSES,
                                   priorities=PRIORITIES, form=request.form, members=members), 403
        task_repo.update(task_id, team_id=current_team().id, **fields)
        flash("Task successfully updated.", "success")
        return redirect(url_for("main.index"))
    return render_template("task_form.html", task=task, statuses=STATUSES,
                           priorities=PRIORITIES, form={}, members=members)


@main_bp.route("/tasks/<int:task_id>/delete", methods=["POST"])
def delete_task(task_id):
    scoped_task(task_id)
    deleted = task_repo.delete(task_id, team_id=current_team().id)
    flash("Task deleted." if deleted else "Task not found.", "success" if deleted else "error")
    return redirect(url_for("main.index"))
