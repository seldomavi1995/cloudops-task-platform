from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.cache import CacheClient, get_cache
from app.database import get_db
from app.metrics import TASKS_BY_STATUS
from app.models import Task
from app.schemas import (
    TaskCreate,
    TaskListResponse,
    TaskPriority,
    TaskResponse,
    TaskStatus,
    TaskUpdate,
)

router = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])

CACHE_PREFIX = "tasks:"


def _refresh_status_gauges(db: Session) -> None:
    counts = {row[0]: row[1] for row in db.execute(select(Task.status, func.count(Task.id)).group_by(Task.status)).all()}
    for st in ("todo", "in_progress", "resolved"):
        TASKS_BY_STATUS.labels(status=st).set(counts.get(st, 0))


@router.get("", response_model=TaskListResponse)
def list_tasks(
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    priority: TaskPriority | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    cache: CacheClient = Depends(get_cache),
) -> TaskListResponse:
    cache_key = f"{CACHE_PREFIX}list:{status_filter or 'all'}:{priority or 'all'}:{limit}:{offset}"
    cached = cache.get_json(cache_key)
    if cached is not None:
        return TaskListResponse(items=cached["items"], total=cached["total"], cached=True)

    query = select(Task)
    count_query = select(func.count(Task.id))

    if status_filter:
        query = query.where(Task.status == status_filter)
        count_query = count_query.where(Task.status == status_filter)
    if priority:
        query = query.where(Task.priority == priority)
        count_query = count_query.where(Task.priority == priority)

    total = int(db.execute(count_query).scalar_one())
    tasks = db.execute(query.order_by(Task.created_at.desc()).limit(limit).offset(offset)).scalars().all()
    items = [TaskResponse.model_validate(task).model_dump(mode="json") for task in tasks]

    _refresh_status_gauges(db)
    cache.set_json(cache_key, {"items": items, "total": total})
    return TaskListResponse(items=items, total=total, cached=False)


@router.get("/summary")
def tasks_summary(db: Session = Depends(get_db)) -> dict[str, dict[str, int]]:
    by_status = {st: 0 for st in ("todo", "in_progress", "resolved")}
    by_priority = {pr: 0 for pr in ("low", "medium", "high", "critical")}

    for st, cnt in db.execute(select(Task.status, func.count(Task.id)).group_by(Task.status)).all():
        by_status[st] = int(cnt)
    for pr, cnt in db.execute(select(Task.priority, func.count(Task.id)).group_by(Task.priority)).all():
        by_priority[pr] = int(cnt)

    return {"by_status": by_status, "by_priority": by_priority}


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db)) -> Task:
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    cache: CacheClient = Depends(get_cache),
) -> Task:
    task = Task(**payload.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    _refresh_status_gauges(db)
    cache.invalidate_prefix(CACHE_PREFIX)
    return task


@router.patch("/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    cache: CacheClient = Depends(get_cache),
) -> Task:
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(task, field, value)

    db.commit()
    db.refresh(task)
    _refresh_status_gauges(db)
    cache.invalidate_prefix(CACHE_PREFIX)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    cache: CacheClient = Depends(get_cache),
) -> None:
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    db.delete(task)
    db.commit()
    _refresh_status_gauges(db)
    cache.invalidate_prefix(CACHE_PREFIX)
