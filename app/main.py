from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.db import db
from app.utils.indexes import ensure_indexes
from app.routes.auth import router as auth_router
from app.routes.projects import router as projects_router
from app.routes.tasks import router as tasks_router
from app.routes.analytics import router as analytics_router  

app = FastAPI(title="NoSQL Endterm API")

app.mount("/static", StaticFiles(directory="frontend"), name="static")

@app.get("/app")
def frontend():
    return FileResponse("frontend/index.html")

@app.on_event("startup")
def startup():
    try:
        ensure_indexes()
        print(" Indexes ensured")
    except Exception as e:
        print(" MongoDB not reachable during startup. Server started without indexes.")
        print("Error:", e)

# Routers
app.include_router(auth_router)
app.include_router(projects_router)
app.include_router(tasks_router)
app.include_router(analytics_router)  

@app.get("/")
def root():
    return {"status": "ok", "message": "API is running"}

@app.get("/health/db")
def health_db():
    return {"status": "ok", "collections": db.list_collection_names()}