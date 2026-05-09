from datetime import date, timedelta

from sqlalchemy import and_, extract, or_, select
from sqlalchemy.orm import Session

from app.models import Contact
from app.schemas import ContactCreate, ContactUpdate


def create_contact(db: Session, payload: ContactCreate) -> Contact:
    contact = Contact(**payload.model_dump())
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact


def get_contact(db: Session, contact_id: int) -> Contact | None:
    return db.get(Contact, contact_id)


def get_contacts(
    db: Session,
    *,
    first_name: str | None,
    last_name: str | None,
    email: str | None,
    skip: int = 0,
    limit: int = 100,
) -> list[Contact]:
    stmt = select(Contact)
    if first_name is not None:
        stmt = stmt.where(Contact.first_name.ilike(f"%{first_name}%"))
    if last_name is not None:
        stmt = stmt.where(Contact.last_name.ilike(f"%{last_name}%"))
    if email is not None:
        stmt = stmt.where(Contact.email.ilike(f"%{email}%"))
    stmt = stmt.offset(skip).limit(limit).order_by(Contact.id)
    return list(db.scalars(stmt).all())


def update_contact(db: Session, contact: Contact, payload: ContactUpdate) -> Contact:
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(contact, key, value)
    db.commit()
    db.refresh(contact)
    return contact


def delete_contact(db: Session, contact: Contact) -> None:
    db.delete(contact)
    db.commit()


def _month_day_tuples_window(start: date, days: int) -> list[tuple[int, int]]:
    pairs: list[tuple[int, int]] = []
    for i in range(days):
        d = start + timedelta(days=i)
        pairs.append((d.month, d.day))
    return pairs


def get_upcoming_birthdays(db: Session, *, days: int = 7) -> list[Contact]:
    """Контакти, у яких день і місяць народження припадають на наступні `days` календарних днів."""
    today = date.today()
    pairs = _month_day_tuples_window(today, days)
    clauses = [
        and_(extract("month", Contact.birthday) == m, extract("day", Contact.birthday) == dom)
        for m, dom in pairs
    ]
    stmt = select(Contact).where(or_(*clauses)).order_by(Contact.last_name, Contact.first_name)
    return list(db.scalars(stmt).all())
