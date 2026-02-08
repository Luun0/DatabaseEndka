from app.db import db

def ensure_indexes():
    db.users.create_index("email", unique=True)
    db.projects.create_index([("ownerId", 1), ("createdAt", -1)])
    db.tasks.create_index([("projectId", 1), ("status", 1)])
    db.tasks.create_index([("assigneeId", 1), ("status", 1)])