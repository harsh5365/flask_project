"""HTTP endpoints for task views."""

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from app.modules.tasks.service import TaskNotFoundError, TaskService

task_blueprint = Blueprint("tasks", __name__, template_folder="templates")


def _service() -> TaskService:
    return current_app.extensions["task_service"]


@task_blueprint.get("/")
def index():
    return render_template("tasks/index.html", tasks=_service().list_tasks())


@task_blueprint.post("/tasks")
def create():
    try:
        _service().create_task(request.form.get("title", ""))
    except ValueError as error:
        flash(str(error), "error")
    return redirect(url_for("tasks.index"))


@task_blueprint.post("/tasks/<int:task_id>/delete")
def delete(task_id: int):
    try:
        _service().delete_task(task_id)
    except TaskNotFoundError:
        pass
    return redirect(url_for("tasks.index"))
