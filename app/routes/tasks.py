from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from datetime import datetime
from bson import ObjectId

from app.db import db

router = APIRouter(prefix="/tasks", tags=["tasks"])


# ---------- Schemas ----------
class TaskCreate(BaseModel):
    projectId: str
    title: str
    description: str | None = None
    assigneeId: str | None = None  # позже можно привязать к userId
    priority: int | None = 2       # 1 low, 2 medium, 3 high


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    status: str | None = None      # "todo" | "in_progress" | "done"
    assigneeId: str | None = None
    priority: int | None = None


class CommentAdd(BaseModel):
    text: str


class TagsAdd(BaseModel):
    tags: list[str]


class TagsRemove(BaseModel):
    tags: list[str]


class ProgressInc(BaseModel):
    delta: int = 1


# ---------- Helpers ----------
def oid(id: str) -> ObjectId:
    try:
        return ObjectId(id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid ObjectId")


def oid_or_none(id: str | None):
    if not id:
        return None
    return oid(id)


# ---------- CRUD ----------
@router.post("")
def create_task(data: TaskCreate):
    if not db.projects.find_one({"_id": oid(data.projectId), "isDeleted": False}):
        raise HTTPException(status_code=404, detail="Project not found")

    now = datetime.utcnow()
    task = {
        "projectId": oid(data.projectId),  # reference
        "title": data.title.strip(),
        "description": (data.description or "").strip(),
        "status": "todo",
        "priority": data.priority or 2,
        "assigneeId": oid_or_none(data.assigneeId),
        "comments": [],  # embedded model
        "tags": [],
        "progress": 0,
        "createdAt": now,
        "updatedAt": now,
        "isDeleted": False,
    }
    res = db.tasks.insert_one(task)
    return {"status": "ok", "taskId": str(res.inserted_id)}


@router.get("")
def list_tasks(
    projectId: str | None = Query(default=None),
    status: str | None = Query(default=None),
):
    q = {"isDeleted": False}
    if projectId:
        q["projectId"] = oid(projectId)
    if status:
        q["status"] = status

    items = []
    for t in db.tasks.find(q).sort("createdAt", -1):
        t["_id"] = str(t["_id"])
        t["projectId"] = str(t["projectId"])
        if t.get("assigneeId"):
            t["assigneeId"] = str(t["assigneeId"])
        items.append(t)

    return {"items": items}


@router.patch("/{task_id}")
def update_task(task_id: str, data: TaskUpdate):
    update = {"updatedAt": datetime.utcnow()}

    if data.title is not None:
        update["title"] = data.title.strip()
    if data.description is not None:
        update["description"] = data.description.strip()
    if data.status is not None:
        if data.status not in ("todo", "in_progress", "done"):
            raise HTTPException(status_code=400, detail="Invalid status")
        update["status"] = data.status
    if data.priority is not None:
        update["priority"] = data.priority
    if data.assigneeId is not None:
        update["assigneeId"] = oid_or_none(data.assigneeId)

    res = db.tasks.update_one(
        {"_id": oid(task_id), "isDeleted": False},
        {"$set": update},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"status": "ok"}


@router.delete("/{task_id}")
def delete_task(task_id: str):
    res = db.tasks.update_one(
        {"_id": oid(task_id)},
        {"$set": {"isDeleted": True, "updatedAt": datetime.utcnow()}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"status": "ok"}


# ---------- Advanced updates ----------
@router.patch("/{task_id}/comments")
def add_comment(task_id: str, data: CommentAdd):
    # $push embedded document
    comment = {"text": data.text.strip(), "createdAt": datetime.utcnow()}
    res = db.tasks.update_one(
        {"_id": oid(task_id), "isDeleted": False},
        {"$push": {"comments": comment}, "$set": {"updatedAt": datetime.utcnow()}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"status": "ok"}


@router.patch("/{task_id}/tags/add")
def add_tags(task_id: str, data: TagsAdd):
    # $addToSet + $each 
    clean = [t.strip() for t in data.tags if t.strip()]
    res = db.tasks.update_one(
        {"_id": oid(task_id), "isDeleted": False},
        {"$addToSet": {"tags": {"$each": clean}}, "$set": {"updatedAt": datetime.utcnow()}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"status": "ok"}


@router.patch("/{task_id}/tags/remove")
def remove_tags(task_id: str, data: TagsRemove):
    # $pull + $in
    clean = [t.strip() for t in data.tags if t.strip()]
    res = db.tasks.update_one(
        {"_id": oid(task_id), "isDeleted": False},
        {"$pull": {"tags": {"$in": clean}}, "$set": {"updatedAt": datetime.utcnow()}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"status": "ok"}


@router.patch("/{task_id}/progress/inc")
def inc_progress(task_id: str, data: ProgressInc):
    # $inc
    res = db.tasks.update_one(
        {"_id": oid(task_id), "isDeleted": False},
        {"$inc": {"progress": int(data.delta)}, "$set": {"updatedAt": datetime.utcnow()}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"status": "ok"}