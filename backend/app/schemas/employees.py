from pydantic import BaseModel, Field

class EmployeeCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")
    full_name: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=8, max_length=128)

class EmployeeResponse(BaseModel):
    id: int
    username: str
    full_name: str
    role: str
    is_active: bool
    created_at: object
    last_login_at: object | None
    class Config:
        from_attributes = True

class EmployeeUpdate(BaseModel):
    username: str | None = Field(default=None, min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")
    full_name: str | None = Field(default=None, min_length=2, max_length=100)

class EmployeePasswordReset(BaseModel):
    new_password: str = Field(min_length=8, max_length=128)
