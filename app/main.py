from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import auth, models, schemas
from .database import get_db

app = FastAPI(title="Coding Practice Tracker")

# Days until a problem should be practised again
REVIEW_DAYS = {"stuck": 1, "revisit": 3, "solved": 14}
IST = timezone(timedelta(hours=5, minutes=30))


def today() -> date:
    return datetime.now(IST).date()


def next_review(status: str) -> date:
    return today() + timedelta(days=REVIEW_DAYS[status])


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(Path(__file__).parent.parent / "static" / "index.html")


@app.post("/users", response_model=schemas.UserOut, status_code=201)
def sign_up(body: schemas.UserCreate, db: Session = Depends(get_db)):
    if len(body.password.encode()) > 72:
        raise HTTPException(422, "Password is too long")
    user = models.User(email=body.email.lower(), password_hash=auth.hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "Email already registered")
    return user


@app.post("/login", response_model=schemas.Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(models.User).where(models.User.email == form.username.lower()))
    if not user or not auth.check_password(form.password, user.password_hash):
        raise HTTPException(401, "Wrong email or password")
    return {"access_token": auth.create_token(user.id)}


def own_problem(problem_id: int, db: Session = Depends(get_db), user=Depends(auth.current_user)):
    problem = db.get(models.Problem, problem_id)
    if problem is None or problem.owner_id != user.id:
        raise HTTPException(404, "Problem not found")
    return problem


@app.post("/problems", response_model=schemas.ProblemOut, status_code=201)
def add_problem(body: schemas.ProblemIn, db: Session = Depends(get_db), user=Depends(auth.current_user)):
    problem = models.Problem(owner_id=user.id, review_on=next_review(body.status), **body.model_dump())
    db.add(problem)
    db.commit()
    return problem


@app.get("/problems", response_model=list[schemas.ProblemOut])
def list_problems(
    topic: str | None = None,
    difficulty: schemas.Difficulty | None = None,
    status: schemas.Status | None = None,
    search: str = "",
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user=Depends(auth.current_user),
):
    P = models.Problem
    query = select(P).where(P.owner_id == user.id)
    for column, value in ((P.topic, topic), (P.difficulty, difficulty), (P.status, status)):
        if value:
            query = query.where(column == value)
    if search:
        query = query.where(P.title.icontains(search, autoescape=True))
    return db.scalars(query.order_by(P.id.desc()).limit(limit).offset(offset)).all()


@app.get("/problems/due", response_model=list[schemas.ProblemOut])
def due_problems(db: Session = Depends(get_db), user=Depends(auth.current_user)):
    """Problems to practise today, including overdue ones."""
    P = models.Problem
    query = select(P).where(P.owner_id == user.id, P.review_on <= today())
    return db.scalars(query.order_by(P.review_on, P.id)).all()


@app.get("/problems/{problem_id}", response_model=schemas.ProblemOut)
def get_problem(problem=Depends(own_problem)):
    return problem


@app.put("/problems/{problem_id}", response_model=schemas.ProblemOut)
def update_problem(body: schemas.ProblemIn, problem=Depends(own_problem), db: Session = Depends(get_db)):
    for key, value in body.model_dump().items():
        setattr(problem, key, value)
    problem.review_on = next_review(body.status)
    db.commit()
    return problem


@app.delete("/problems/{problem_id}", status_code=204)
def delete_problem(problem=Depends(own_problem), db: Session = Depends(get_db)):
    db.delete(problem)
    db.commit()
    return Response(status_code=204)


@app.get("/stats", response_model=list[schemas.TopicStat])
def stats(db: Session = Depends(get_db), user=Depends(auth.current_user)):
    """Topics with the most unsolved problems first."""
    P = models.Problem
    unsolved = func.sum(case((P.status != "solved", 1), else_=0)).label("unsolved")
    query = (
        select(P.topic, func.count(P.id).label("total"), unsolved)
        .where(P.owner_id == user.id)
        .group_by(P.topic)
        .order_by(unsolved.desc(), P.topic)
    )
    return db.execute(query).mappings().all()
