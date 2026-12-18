"""HTTP endpoints for the task API."""

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel, Field

from app.modules.tasks.service import TaskNotFoundError, TaskService

task_blueprint = APIRouter(tags=["tasks"])


class TaskCreate(BaseModel):
    title: str = Field(min_length=1)


def _service(request: Request) -> TaskService:
    return request.app.state.task_service


@task_blueprint.get("/tasks")
def list_tasks(request: Request):
    return _service(request).list_tasks()


@task_blueprint.post("/tasks", status_code=status.HTTP_201_CREATED)
def create_task(task: TaskCreate, request: Request):
    try:
        return _service(request).create_task(task.title)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error)) from error


@task_blueprint.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, request: Request) -> Response:
    try:
        _service(request).delete_task(task_id)
    except TaskNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)
