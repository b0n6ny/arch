import json

from fastapi import FastAPI, HTTPException
from sqlalchemy.orm import Session
import redis

from LAB3.database import Base, engine, SessionLocal
from LAB3.models import User
from LAB3.rabbitmq import publish_user_created_event
from LAB3.schemas import UserCreate, UserUpdate, UserOut

app = FastAPI(title="LAB3 User Service")

Base.metadata.create_all(bind=engine)

r = redis.Redis(host="localhost", port=6379, db=0, decode_responses=True)

CACHE_PREFIX = "user:"
CACHE_TTL = 60


@app.post("/users", response_model=UserOut)
def create_user(user: UserCreate):
    db: Session = SessionLocal()
    try:
        new_user = User(name=user.name, email=user.email)
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        event = {
            "id": new_user.id,
            "name": new_user.name,
            "email": new_user.email,
            "event_type": "UserCreated",
        }
        publish_user_created_event(event)
        print(f"USER CREATED EVENT SENT: {event}")

        return new_user
    finally:
        db.close()


@app.get("/users/{user_id}", response_model=UserOut)
def get_user(user_id: int):
    cache_key = f"{CACHE_PREFIX}{user_id}"

    cached_user = r.get(cache_key)
    if cached_user:
        print("CACHE HIT")
        return json.loads(cached_user)

    print("CACHE MISS")
    db: Session = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        user_data = {"id": user.id, "name": user.name, "email": user.email}
        r.setex(cache_key, CACHE_TTL, json.dumps(user_data, ensure_ascii=False))
        return user_data
    finally:
        db.close()


@app.put("/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, user_update: UserUpdate):
    db: Session = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        user.name = user_update.name
        user.email = user_update.email
        db.commit()
        db.refresh(user)

        r.delete(f"{CACHE_PREFIX}{user_id}")
        print("CACHE EVICT ON UPDATE")

        return user
    finally:
        db.close()


@app.delete("/users/{user_id}")
def delete_user(user_id: int):
    db: Session = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        db.delete(user)
        db.commit()

        r.delete(f"{CACHE_PREFIX}{user_id}")
        print("CACHE EVICT ON DELETE")

        return {"message": "User deleted"}
    finally:
        db.close()
