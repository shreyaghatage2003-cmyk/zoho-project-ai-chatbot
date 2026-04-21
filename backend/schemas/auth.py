from pydantic import BaseModel


class UserOut(BaseModel):
    id: int
    zoho_user_id: str
    email: str
    name: str

    class Config:
        from_attributes = True
