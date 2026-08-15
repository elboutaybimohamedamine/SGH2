from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from app.routers.auth import router as auth_router
from app.routers.employees import router as employees_router
from app.routers.services import router as services_router
from app.routers.service_fields import router as service_fields_router
from app.routers.service_requests import router as service_requests_router
from app.database.models.user import User
from app.dependencies.auth import require_admin

app = FastAPI(title="SGH Service Management API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_credentials=True, allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"], allow_headers=["Content-Type", "X-CSRF-Token"])
app.include_router(auth_router)
app.include_router(employees_router)
app.include_router(services_router)
app.include_router(service_fields_router)
app.include_router(service_requests_router)

@app.get("/")
def root(): return {"message": "SGH API is running"}

@app.get("/admin-test")
def admin_test(current_user: User = Depends(require_admin)):
    return {"message": "Admin access granted", "username": current_user.username, "role": current_user.role}
