from flask import Blueprint, render_template, request, redirect, url_for, flash

from app.repositories.task_repository import TaskRepository

main_bp = Blueprint("main", __name__)

# Business logic depends on the repository ABSTRACTION, not on SQLAlchemy
# directly. This is the Repository Pattern in action.
task_repo = TaskRepository()

STATUSES = ["pending", "in_progress", "done"]


@main_bp.route("/")
def index():
    status_filter = request.args.get("status")
    if status_filter in STATUSES:
        tasks = task_repo.filter_by_status(status_filter)
    else:
        tasks = task_repo.get_all()
    return render_template("index.html", tasks=tasks, statuses=STATUSES, active_status=status_filter)


@main_bp.route("/tasks/new", methods=["GET", "POST"])
def new_task():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        assigned_to = request.form.get("assigned_to", "").strip()

        if not title:
            flash("Title is required.", "error")
            return render_template("task_form.html", task=None, statuses=STATUSES)

        task_repo.create(title=title, description=description, assigned_to=assigned_to)
        flash("Task created.", "success")
        return redirect(url_for("main.index"))

    return render_template("task_form.html", task=None, statuses=STATUSES)


@main_bp.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
def edit_task(task_id):
    task = task_repo.get_by_id(task_id)
    if task is None:
        flash("Task not found.", "error")
        return redirect(url_for("main.index"))

    if request.method == "POST":
        task_repo.update(
            task_id,
            title=request.form.get("title", task.title).strip(),
            description=request.form.get("description", task.description),
            assigned_to=request.form.get("assigned_to", task.assigned_to),
            status=request.form.get("status", task.status),
        )
        flash("Task updated.", "success")
        return redirect(url_for("main.index"))

    return render_template("task_form.html", task=task, statuses=STATUSES)


@main_bp.route("/tasks/<int:task_id>/delete", methods=["POST"])
def delete_task(task_id):
    deleted = task_repo.delete(task_id)
    flash("Task deleted." if deleted else "Task not found.", "success" if deleted else "error")
    return redirect(url_for("main.index"))


@main_bp.route("/healthz")
def healthz():
    """Simple endpoint used to confirm the container is up and can reach the DB."""
    try:
        task_repo.get_all()
        return {"status": "ok"}, 200
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "detail": str(exc)}, 500
