from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from datetime import datetime
from bson import ObjectId

from app.db import db

router = APIRouter(prefix="/projects", tags=["projects"])


# --------- Schemas ---------
class ProjectCreate(BaseModel):
    name: str
    description: str | None = None


class ProjectUpdate(BaseModel):
    name: str | None = None
    description: str | None = None


# --------- Helpers ---------
def oid(id: str) -> ObjectId:
    try:
        return ObjectId(id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid ObjectId")


# --------- Endpoints ---------
@router.post("")
def create_project(data: ProjectCreate):
    project = {
        "name": data.name.strip(),
        "description": (data.description or "").strip(),
        "ownerId": "demo-user",  
        "createdAt": datetime.utcnow(),
        "updatedAt": datetime.utcnow(),
        "isDeleted": False,
    }
    res = db.projects.insert_one(project)
    return {"status": "ok", "projectId": str(res.inserted_id)}


@router.get("")
def list_projects():
    items = []
    for p in db.projects.find({"isDeleted": False}).sort("createdAt", -1):
        p["_id"] = str(p["_id"])
        items.append(p)
    return {"items": items}


@router.patch("/{project_id}")
def update_project(project_id: str, data: ProjectUpdate):
    update = {"updatedAt": datetime.utcnow()}
    if data.name is not None:
        update["name"] = data.name.strip()
    if data.description is not None:
        update["description"] = data.description.strip()

    res = db.projects.update_one(
        {"_id": oid(project_id), "isDeleted": False},
        {"$set": update},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"status": "ok"}


@router.delete("/{project_id}")
def delete_project(project_id: str):
    # soft delete 
    res = db.projects.update_one(
        {"_id": oid(project_id)},
        {"$set": {"isDeleted": True, "updatedAt": datetime.utcnow()}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"status": "ok"}