"""HTTP endpoints for the task API."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app.modules.access import require_admin
from app.modules.tasks.errors import TaskNotFoundError
from app.modules.tasks.entities import Task
from app.modules.tasks.schemas import TaskCreate
from app.modules.tasks.services.task_service import TaskService

task_blueprint = APIRouter(tags=["tasks"])


def _service(request: Request) -> TaskService:
    return request.app.state.task_service


@task_blueprint.get("/tasks")
def list_tasks(request: Request) -> list[Task]:
    return _service(request).list_tasks()


@task_blueprint.post("/tasks", status_code=status.HTTP_201_CREATED)
def create_task(task: TaskCreate, request: Request) -> Task:
    try:
        return _service(request).create_task(task.title)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error)) from error


@task_blueprint.delete("/tasks/{task_id}", dependencies=[Depends(require_admin)], status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, request: Request) -> Response:
    try:
        _service(request).delete_task(task_id)
    except TaskNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)
