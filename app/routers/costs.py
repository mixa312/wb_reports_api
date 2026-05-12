"""
CRUD для себестоимостей.
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.auth.deps import get_current_user
from app.database import get_db
from app.models import Cost, User
from app.schemas.cost import CostCreate, CostOut, CostUpdate

router = APIRouter(prefix="/costs", tags=["costs"])

@router.post("", response_model=CostOut, status_code=status.HTTP_201_CREATED)
def create_cost(
    payload: CostCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """себес для артикула."""
    cost = Cost(user_id=user.id, vendor_code=payload.vendor_code, cost_rub=payload.cost_rub)
    db.add(cost)
    try:
        db.commit()
    except IntegrityError:
        #Если уже есть запись с таким vendor_code, то UNIQUE-конфликт.
        db.rollback()
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Для артикула {payload.vendor_code} себестоимость уже задана. Используй PUT.",
        )
    db.refresh(cost)
    return cost


@router.get("", response_model=List[CostOut])
def list_costs(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Список всех себестоимостей пользователя."""
    return db.query(Cost).filter(Cost.user_id == user.id).order_by(Cost.vendor_code).all()


@router.get("/{cost_id}", response_model=CostOut)
def get_cost(
    cost_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cost = db.get(Cost, cost_id)
    #Не показываем чужие записи: 404
    if cost is None or cost.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Не найдено")
    return cost


@router.put("/{cost_id}", response_model=CostOut)
def update_cost(
    cost_id: int,
    payload: CostUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Обновить себес"""
    cost = db.get(Cost, cost_id)
    if cost is None or cost.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Не найдено")
    cost.cost_rub = payload.cost_rub
    db.commit()
    db.refresh(cost)
    return cost


@router.delete("/{cost_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_cost(
    cost_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Удалить себес"""
    cost = db.get(Cost, cost_id)
    if cost is None or cost.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Не найдено")
    db.delete(cost)
    db.commit()
    return None
