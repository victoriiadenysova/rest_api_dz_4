from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import crud, models
from app.database import engine, get_db
from app.schemas import ContactCreate, ContactResponse, ContactUpdate

models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Contacts REST API",
    description="REST API для зберігання та управління контактами (PostgreSQL + SQLAlchemy + Pydantic).",
    version="1.0.0",
)


@app.post("/contacts", response_model=ContactResponse, status_code=status.HTTP_201_CREATED)
def create_contact(contact: ContactCreate, db: Session = Depends(get_db)):
    try:
        return crud.create_contact(db, contact)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Контакт з такою електронною адресою вже існує.",
        )


@app.get("/contacts", response_model=list[ContactResponse])
def list_contacts(
    first_name: str | None = Query(None, description="Фільтр за ім'ям (частковий збіг)"),
    last_name: str | None = Query(None, description="Фільтр за прізвищем (частковий збіг)"),
    email: str | None = Query(None, description="Фільтр за email (частковий збіг)"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return crud.get_contacts(
        db,
        first_name=first_name,
        last_name=last_name,
        email=email,
        skip=skip,
        limit=limit,
    )


@app.get("/contacts/upcoming-birthdays", response_model=list[ContactResponse])
def upcoming_birthdays(
    days: int = Query(7, ge=1, le=366, description="Кількість найближчих календарних днів"),
    db: Session = Depends(get_db),
):
    return crud.get_upcoming_birthdays(db, days=days)


@app.get("/contacts/{contact_id}", response_model=ContactResponse)
def get_contact(contact_id: int, db: Session = Depends(get_db)):
    contact = crud.get_contact(db, contact_id)
    if contact is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Контакт не знайдено")
    return contact


@app.put("/contacts/{contact_id}", response_model=ContactResponse)
def update_contact(contact_id: int, payload: ContactUpdate, db: Session = Depends(get_db)):
    contact = crud.get_contact(db, contact_id)
    if contact is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Контакт не знайдено")
    try:
        return crud.update_contact(db, contact, payload)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Контакт з такою електронною адресою вже існує.",
        )


@app.delete("/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(contact_id: int, db: Session = Depends(get_db)):
    contact = crud.get_contact(db, contact_id)
    if contact is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Контакт не знайдено")
    crud.delete_contact(db, contact)
    return None
