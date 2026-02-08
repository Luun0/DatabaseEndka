from fastapi import APIRouter, HTTPException
from bson import ObjectId
from app.db import db

router = APIRouter(prefix="/analytics", tags=["analytics"])

def oid(id: str) -> ObjectId:
    try:
        return ObjectId(id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid ObjectId")


@router.get("/project/{project_id}/stats")
def project_stats(project_id: str):
    project_oid = oid(project_id)

    proj = db.projects.find_one({"_id": project_oid, "isDeleted": False})
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")

    pipeline = [
        {"$match": {"projectId": project_oid, "isDeleted": False}},
        {
            "$group": {
                "_id": "$status",
                "count": {"$sum": 1},
                "sumProgress": {"$sum": "$progress"},
                "avgProgress": {"$avg": "$progress"},
            }
        },
        {"$sort": {"count": -1}},
    ]

    grouped = list(db.tasks.aggregate(pipeline))

    by_status = {"todo": 0, "in_progress": 0, "done": 0}
    sum_progress = 0
    avg_progress = 0.0
    total = 0

    for g in grouped:
        status = g["_id"]
        cnt = int(g["count"])
        by_status[status] = cnt
        total += cnt
        sum_progress += int(g.get("sumProgress", 0) or 0)

    if total > 0:
        avg_progress = round(sum_progress / total, 2)

    return {
        "projectId": project_id,
        "projectName": proj.get("name"),
        "totalTasks": total,
        "byStatus": by_status,
        "sumProgress": sum_progress,
        "avgProgress": avg_progress,
    }


@router.get("/projects/with-task-count")
def projects_with_task_count():
    # $lookup + $addFields + $project 
    pipeline = [
        {"$match": {"isDeleted": False}},
        {
            "$lookup": {
                "from": "tasks",
                "localField": "_id",
                "foreignField": "projectId",
                "as": "tasks",
            }
        },
        {
            "$addFields": {
                "tasksCount": {
                    "$size": {
                        "$filter": {
                            "input": "$tasks",
                            "as": "t",
                            "cond": {"$eq": ["$$t.isDeleted", False]},
                        }
                    }
                }
            }
        },
        {"$project": {"tasks": 0}},  # не отдаём массив задач, только count
        {"$sort": {"tasksCount": -1}},
    ]

    items = list(db.projects.aggregate(pipeline))
    for p in items:
        p["_id"] = str(p["_id"])
    return {"items": items}