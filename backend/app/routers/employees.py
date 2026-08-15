from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.database.models.user import User
from app.dependencies.auth import require_admin
from app.schemas.employees import EmployeeCreate, EmployeePasswordReset, EmployeeResponse, EmployeeUpdate
from app.security import hash_password
from app.services.audit_service import log_action

router=APIRouter(prefix="/employees",tags=["Employees"])

@router.get("",response_model=list[EmployeeResponse])
def get_employees(db:Session=Depends(get_db),_:User=Depends(require_admin)):
    return db.query(User).filter(User.role=="EMPLOYEE").order_by(User.created_at.desc()).all()

@router.post("",response_model=EmployeeResponse,status_code=status.HTTP_201_CREATED)
def create_employee(data:EmployeeCreate,db:Session=Depends(get_db),current_user:User=Depends(require_admin)):
    if db.query(User).filter(User.username==data.username).first(): raise HTTPException(409,"Username already exists")
    employee=User(username=data.username.strip(),full_name=data.full_name.strip(),password_hash=hash_password(data.password),role="EMPLOYEE",is_active=True)
    db.add(employee);db.flush()
    log_action(db,current_user.id,"EMPLOYEE_CREATED","user",employee.id,{"username":employee.username})
    db.commit();db.refresh(employee);return employee

@router.put("/{employee_id}",response_model=EmployeeResponse)
def update_employee(employee_id:int,data:EmployeeUpdate,db:Session=Depends(get_db),current_user:User=Depends(require_admin)):
    employee=db.query(User).filter(User.id==employee_id,User.role=="EMPLOYEE").first()
    if not employee: raise HTTPException(404,"Employee not found")
    if data.username is not None:
        username=data.username.strip()
        if db.query(User).filter(User.username==username,User.id!=employee_id).first(): raise HTTPException(409,"Username already exists")
        employee.username=username
    if data.full_name is not None: employee.full_name=data.full_name.strip()
    log_action(db,current_user.id,"EMPLOYEE_UPDATED","user",employee.id)
    db.commit();db.refresh(employee);return employee

@router.patch("/{employee_id}/status",response_model=EmployeeResponse)
def update_employee_status(employee_id:int,db:Session=Depends(get_db),current_user:User=Depends(require_admin)):
    employee=db.query(User).filter(User.id==employee_id,User.role=="EMPLOYEE").first()
    if not employee: raise HTTPException(404,"Employee not found")
    employee.is_active=not employee.is_active
    log_action(db,current_user.id,"EMPLOYEE_STATUS_CHANGED","user",employee.id,{"is_active":employee.is_active})
    db.commit();db.refresh(employee);return employee

@router.post("/{employee_id}/reset-password",response_model=EmployeeResponse)
def reset_password(employee_id:int,data:EmployeePasswordReset,db:Session=Depends(get_db),current_user:User=Depends(require_admin)):
    employee=db.query(User).filter(User.id==employee_id,User.role=="EMPLOYEE").first()
    if not employee: raise HTTPException(404,"Employee not found")
    employee.password_hash=hash_password(data.new_password)
    log_action(db,current_user.id,"EMPLOYEE_PASSWORD_RESET","user",employee.id)
    db.commit();db.refresh(employee);return employee

@router.delete("/{employee_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(employee_id:int,db:Session=Depends(get_db),current_user:User=Depends(require_admin)):
    employee=db.query(User).filter(User.id==employee_id,User.role=="EMPLOYEE").first()
    if not employee: raise HTTPException(404,"Employee not found")
    employee.is_active=False
    log_action(db,current_user.id,"EMPLOYEE_DELETED","user",employee.id,{"username":employee.username})
    db.commit()
    return None
