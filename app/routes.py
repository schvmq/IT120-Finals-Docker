from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.repositories.task_repository import TaskRepository

main_bp = Blueprint("main", __name__)
task_repo = TaskRepository()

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
    return {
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
        query=query, sort=sort, view=view, today=date.today(),
    )


@main_bp.route("/tasks/new", methods=["GET", "POST"])
def new_task():
    if request.method == "POST":
        fields, error = parse_form()
        if error:
            flash(error, "error")
            return render_template("task_form.html", task=None, statuses=STATUSES,
                                   priorities=PRIORITIES, form=request.form), 400
        task_repo.create(**fields)
        flash("Task successfully created.", "success")
        return redirect(url_for("main.index"))
    return render_template("task_form.html", task=None, statuses=STATUSES,
                           priorities=PRIORITIES, form={})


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
                                   priorities=PRIORITIES, form=request.form), 400
        task_repo.update(task_id, **fields)
        flash("Task successfully updated.", "success")
        return redirect(url_for("main.index"))
    return render_template("task_form.html", task=task, statuses=STATUSES,
                           priorities=PRIORITIES, form={})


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
