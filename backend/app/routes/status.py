"""Task status update (form + drag-and-drop JSON API) and healthcheck routes."""

from flask import flash, jsonify, redirect, request, url_for

from app.auth import can_update_task_status, get_current_user
from app.routes import main_bp, task_repo, user_repo
from app.routes.helpers import STATUSES, current_team, scoped_task


@main_bp.route("/tasks/<int:task_id>/status", methods=["POST"])
def change_status(task_id):
    task = scoped_task(task_id)
    dest = request.referrer if request.referrer and request.referrer.startswith(request.host_url) else url_for("main.index")
    if not can_update_task_status(task, get_current_user(user_repo)):
        flash("Only the assigned member can update this task's status.", "error")
        return redirect(dest)
    status = request.form.get("status", "")
    if status not in STATUSES:
        flash("Invalid status.", "error")
    elif task_repo.update(task_id, team_id=current_team().id, status=status) is None:
        flash("Task not found.", "error")
    else:
        flash("Task status updated.", "success")
    return redirect(dest)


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


@main_bp.route("/healthz")
def healthz():
    try:
        task_repo.get_all(current_team().id)
        return {"status": "ok", "database": "connected", "active_project_id": current_team().id}, 200
    except Exception:
        return {"status": "error"}, 500
