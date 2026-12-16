from datetime import date

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for

from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from sqlalchemy.exc import IntegrityError
from app import db

main_bp = Blueprint("main", __name__)
task_repo = TaskRepository()
user_repo = UserRepository()

STATUSES = ["pending", "in_progress", "done"]
PRIORITIES = ["low", "medium", "high"]


def parse_form(task=None):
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
    assignee_id = None
    if assignee_raw:
        try:
            assignee_id = int(assignee_raw)
        except ValueError:
            return None, "Please select a valid team member."
        if user_repo.get(assignee_id) is None:
            return None, "Selected team member does not exist."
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
    tasks = task_repo.search(query=query, status=status, priority=priority, sort=sort)
    stats = task_repo.get_stats()
    return render_template(
        "index.html", tasks=tasks, stats=stats, statuses=STATUSES,
        priorities=PRIORITIES, active_status=status, active_priority=priority,
        query=query, sort=sort, view=view, today=date.today(), members=user_repo.all(),
    )


@main_bp.route("/tasks/new", methods=["GET", "POST"])
def new_task():
    if request.method == "POST":
        fields, error = parse_form()
        if error:
            flash(error, "error")
            return render_template("task_form.html", task=None, statuses=STATUSES,
                                   priorities=PRIORITIES, form=request.form, members=user_repo.all()), 400
        task = task_repo.create(**fields)
        if request.accept_mimetypes.best == "application/json":
            return jsonify({"ok": True, "id": task.id}), 201
        flash("Task successfully created.", "success")
        return redirect(url_for("main.index"))
    return render_template("task_form.html", task=None, statuses=STATUSES,
                           priorities=PRIORITIES, form={}, members=user_repo.all())


@main_bp.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
def edit_task(task_id):
    task = task_repo.get_by_id(task_id)
    if task is None:
        flash("Task not found.", "error")
        return redirect(url_for("main.index"))
    if request.method == "POST":
        fields, error = parse_form(task)
        if error:
            flash(error, "error")
            return render_template("task_form.html", task=task, statuses=STATUSES,
                                   priorities=PRIORITIES, form=request.form, members=user_repo.all()), 400
        task_repo.update(task_id, **fields)
        flash("Task successfully updated.", "success")
        return redirect(url_for("main.index"))
    return render_template("task_form.html", task=task, statuses=STATUSES,
                           priorities=PRIORITIES, form={}, members=user_repo.all())


@main_bp.route("/tasks/<int:task_id>/status", methods=["POST"])
def change_status(task_id):
    status = request.form.get("status", "")
    if status not in STATUSES:
        flash("Invalid status.", "error")
    elif task_repo.update(task_id, status=status) is None:
        flash("Task not found.", "error")
    else:
        flash("Task status updated.", "success")
    return redirect(request.referrer if request.referrer and request.referrer.startswith(request.host_url) else url_for("main.index"))


@main_bp.route("/tasks/<int:task_id>/delete", methods=["POST"])
def delete_task(task_id):
    deleted = task_repo.delete(task_id)
    flash("Task deleted." if deleted else "Task not found.", "success" if deleted else "error")
    return redirect(url_for("main.index"))


@main_bp.route("/healthz")
def healthz():
    try:
        task_repo.get_all()
        return {"status": "ok"}, 200
    except Exception:
        return {"status": "error"}, 500


@main_bp.route("/api/tasks/<int:task_id>/status", methods=["POST"])
def board_status(task_id):
    status = (request.get_json(silent=True) or {}).get("status")
    if status not in STATUSES:
        return jsonify({"ok": False, "error": "Invalid status"}), 400
    if task_repo.update(task_id, status=status) is None:
        return jsonify({"ok": False, "error": "Task not found"}), 404
    return jsonify({"ok": True})


@main_bp.route("/members", methods=["GET", "POST"])
def members():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip() or None
        if not name or len(name) > 100 or (email and (len(email) > 255 or "@" not in email)):
            flash("Enter a valid name and optional email.", "error")
        else:
            try:
                user_repo.add(name, email)
                flash("Team member added.", "success")
            except IntegrityError:
                db.session.rollback()
                flash("That name or email is already registered.", "error")
        return redirect(url_for("main.members"))
    return render_template("members.html", members=user_repo.all())


@main_bp.route("/members/<int:member_id>/delete", methods=["POST"])
def delete_member(member_id):
    removed = user_repo.remove(member_id)
    flash("Team member removed." if removed else "Member not found.", "success" if removed else "error")
    return redirect(url_for("main.members"))
