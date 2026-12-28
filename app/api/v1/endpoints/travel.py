from datetime import date
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, HTTPException, Query, status as http_status
from sqlalchemy.orm import Session, selectinload

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.account import User
from app.models.response import ResponseModel
from app.models.travel import Trip, TripPhoto, TripPlace, WishlistPlace
from app.models.travel_schema import (
    OssPolicyIn,
    OssPolicyOut,
    TravelMapOut,
    TripCreate,
    TripDetailOut,
    TripPhotoCreate,
    TripPhotoOut,
    TripPlaceOut,
    TripSummaryOut,
    TripUpdate,
    WishlistCreate,
    WishlistOut,
    WishlistUpdate,
)
from app.services.oss import OssNotConfigured, create_post_policy
from app.services.couple import get_shared_user_ids

router = APIRouter(prefix="/travel", tags=["旅行"])


def _clean_title(value: str) -> str:
    title = value.strip()
    if not title:
        raise HTTPException(status_code=400, detail="标题不能为空")
    return title


def _tags_value(tags: Optional[List[str]]) -> Optional[str]:
    cleaned = [tag.strip() for tag in (tags or []) if tag and tag.strip()]
    return ",".join(cleaned)[:200] if cleaned else None


def _tags_list(value: Optional[str]) -> List[str]:
    return [item for item in (value or "").split(",") if item]


def _validate_dates(start_date: date, end_date: date) -> None:
    if end_date < start_date:
        raise HTTPException(status_code=400, detail="结束日期不能早于开始日期")


def _travel_user_ids(db: Session, current_user: Dict) -> List[str]:
    return get_shared_user_ids(db, current_user["id"], "trips")


def _name_map(db: Session, user_ids: List[str], current_user: Dict) -> Dict[str, str]:
    rows = db.query(User.id, User.username).filter(User.id.in_(user_ids)).all()
    names = {user_id: username for user_id, username in rows}
    names[current_user["id"]] = current_user["username"]
    return names


def _get_trip(db: Session, trip_id: str, user_ids: List[str]) -> Trip:
    trip = (
        db.query(Trip)
        .options(selectinload(Trip.places), selectinload(Trip.photos))
        .filter(Trip.id == trip_id, Trip.user_id.in_(user_ids))
        .first()
    )
    if not trip:
        raise HTTPException(status_code=404, detail="旅行记录不存在")
    return trip


def _get_wish(db: Session, wish_id: str, user_ids: List[str]) -> WishlistPlace:
    wish = (
        db.query(WishlistPlace)
        .filter(
            WishlistPlace.id == wish_id,
            WishlistPlace.user_id.in_(user_ids),
        )
        .first()
    )
    if not wish:
        raise HTTPException(status_code=404, detail="愿望地点不存在")
    return wish


def _check_version(expected: Optional[int], current: int) -> None:
    if expected is not None and expected != current:
        raise HTTPException(status_code=409, detail="数据已被修改，请刷新后重试")


def _place_out(place: TripPlace) -> TripPlaceOut:
    return TripPlaceOut(
        id=place.id,
        name=place.name,
        address=place.address,
        latitude=place.latitude,
        longitude=place.longitude,
        sort_order=place.sort_order,
        notes=place.notes,
    )


def _photo_out(photo: TripPhoto) -> TripPhotoOut:
    return TripPhotoOut(
        id=photo.id,
        place_id=photo.place_id,
        url=photo.url,
        thumbnail_url=photo.thumbnail_url,
        sort_order=photo.sort_order,
        created_at=photo.created_at,
    )


def _trip_summary(
    trip: Trip, names: Dict[str, str], current_user_id: str
) -> TripSummaryOut:
    return TripSummaryOut(
        id=trip.id,
        title=trip.title,
        start_date=trip.start_date,
        end_date=trip.end_date,
        cover_url=trip.cover_url,
        tags=_tags_list(trip.tags),
        companions=trip.companions,
        place_count=len(trip.places),
        photo_count=len(trip.photos),
        places=[_place_out(place) for place in trip.places],
        version=trip.version,
        owner_id=trip.user_id,
        owner_name=names.get(trip.user_id, ""),
        is_me=trip.user_id == current_user_id,
    )


def _trip_detail(
    trip: Trip, names: Dict[str, str], current_user_id: str
) -> TripDetailOut:
    summary = _trip_summary(trip, names, current_user_id)
    return TripDetailOut(
        **summary.model_dump(),
        notes=trip.notes,
        photos=[
            _photo_out(photo)
            for photo in sorted(trip.photos, key=lambda item: (item.sort_order, item.created_at))
        ],
    )


def _wish_out(
    wish: WishlistPlace, names: Dict[str, str], current_user_id: str
) -> WishlistOut:
    return WishlistOut(
        id=wish.id,
        name=wish.name,
        address=wish.address,
        latitude=wish.latitude,
        longitude=wish.longitude,
        priority=wish.priority,
        planned_date=wish.planned_date,
        budget=float(wish.budget) if wish.budget is not None else None,
        notes=wish.notes,
        status=wish.status,
        converted_trip_id=wish.converted_trip_id,
        version=wish.version,
        owner_id=wish.user_id,
        owner_name=names.get(wish.user_id, ""),
        is_me=wish.user_id == current_user_id,
        created_at=wish.created_at,
        updated_at=wish.updated_at,
    )


def _replace_places(db: Session, trip: Trip, places: List) -> None:
    db.query(TripPlace).filter(TripPlace.trip_id == trip.id).delete(
        synchronize_session=False
    )
    for index, row in enumerate(places):
        db.add(
            TripPlace(
                trip_id=trip.id,
                name=_clean_title(row.name),
                address=row.address,
                latitude=row.latitude,
                longitude=row.longitude,
                sort_order=row.sort_order or index,
                notes=row.notes,
            )
        )


@router.get("/trips", response_model=ResponseModel[List[TripSummaryOut]])
async def list_trips(
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    user_ids = _travel_user_ids(db, current_user)
    names = _name_map(db, user_ids, current_user)
    trips = (
        db.query(Trip)
        .options(selectinload(Trip.places), selectinload(Trip.photos))
        .filter(Trip.user_id.in_(user_ids))
        .order_by(Trip.start_date.desc(), Trip.created_at.desc())
        .all()
    )
    return ResponseModel(
        data=[
            _trip_summary(trip, names, current_user["id"]) for trip in trips
        ]
    )


@router.post(
    "/trips",
    response_model=ResponseModel[TripDetailOut],
    status_code=http_status.HTTP_201_CREATED,
)
async def create_trip(
    payload: TripCreate,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    _validate_dates(payload.start_date, payload.end_date)
    user_id = current_user["id"]
    trip = Trip(
        user_id=user_id,
        title=_clean_title(payload.title),
        start_date=payload.start_date,
        end_date=payload.end_date,
        cover_url=payload.cover_url,
        notes=payload.notes,
        companions=payload.companions,
        tags=_tags_value(payload.tags),
        created_by=user_id,
        updated_by=user_id,
    )
    for index, place in enumerate(payload.places):
        trip.places.append(
            TripPlace(
                name=_clean_title(place.name),
                address=place.address,
                latitude=place.latitude,
                longitude=place.longitude,
                sort_order=place.sort_order or index,
                notes=place.notes,
            )
        )
    db.add(trip)
    db.commit()
    db.refresh(trip)
    names = {user_id: current_user["username"]}
    return ResponseModel(data=_trip_detail(trip, names, user_id))


@router.get("/trips/{trip_id}", response_model=ResponseModel[TripDetailOut])
async def get_trip(
    trip_id: str,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    user_ids = _travel_user_ids(db, current_user)
    trip = _get_trip(db, trip_id, user_ids)
    names = _name_map(db, user_ids, current_user)
    return ResponseModel(data=_trip_detail(trip, names, current_user["id"]))


@router.put("/trips/{trip_id}", response_model=ResponseModel[TripDetailOut])
async def update_trip(
    trip_id: str,
    payload: TripUpdate,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    user_ids = _travel_user_ids(db, current_user)
    trip = _get_trip(db, trip_id, user_ids)
    _check_version(payload.version, trip.version)

    provided = payload.model_dump(exclude_unset=True)
    updates = {
        key: value
        for key, value in provided.items()
        if key not in {"version", "tags", "places"}
    }
    if "title" in updates:
        if updates["title"] is None:
            raise HTTPException(status_code=400, detail="标题不能为空")
        updates["title"] = _clean_title(updates["title"])
    if "start_date" in updates and updates["start_date"] is None:
        raise HTTPException(status_code=400, detail="开始日期不能为空")
    if "end_date" in updates and updates["end_date"] is None:
        raise HTTPException(status_code=400, detail="结束日期不能为空")

    start_date = updates.get("start_date", trip.start_date)
    end_date = updates.get("end_date", trip.end_date)
    _validate_dates(start_date, end_date)

    for field, value in updates.items():
        setattr(trip, field, value)
    if "tags" in provided:
        trip.tags = _tags_value(payload.tags)
    if "places" in provided and payload.places is not None:
        _replace_places(db, trip, payload.places)

    trip.updated_by = current_user["id"]
    trip.version += 1
    db.commit()
    db.expire(trip, ["places", "photos"])
    names = _name_map(db, user_ids, current_user)
    return ResponseModel(data=_trip_detail(trip, names, current_user["id"]))


@router.delete("/trips/{trip_id}", response_model=ResponseModel[Dict])
async def delete_trip(
    trip_id: str,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    trip = _get_trip(db, trip_id, _travel_user_ids(db, current_user))
    db.delete(trip)
    db.commit()
    return ResponseModel(data={"id": trip_id})


@router.post(
    "/trips/{trip_id}/photos",
    response_model=ResponseModel[TripPhotoOut],
    status_code=http_status.HTTP_201_CREATED,
)
async def add_photo(
    trip_id: str,
    payload: TripPhotoCreate,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    trip = _get_trip(db, trip_id, _travel_user_ids(db, current_user))
    if payload.place_id:
        place = (
            db.query(TripPlace.id)
            .filter(
                TripPlace.id == payload.place_id,
                TripPlace.trip_id == trip.id,
            )
            .first()
        )
        if not place:
            raise HTTPException(status_code=400, detail="地点不属于这条旅行")

    photo = TripPhoto(
        trip_id=trip.id,
        place_id=payload.place_id,
        url=payload.url,
        thumbnail_url=payload.thumbnail_url,
        sort_order=payload.sort_order,
    )
    db.add(photo)
    db.commit()
    db.refresh(photo)
    return ResponseModel(data=_photo_out(photo))


@router.delete("/photos/{photo_id}", response_model=ResponseModel[Dict])
async def delete_photo(
    photo_id: str,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    photo = (
        db.query(TripPhoto)
        .join(Trip, Trip.id == TripPhoto.trip_id)
        .filter(
            TripPhoto.id == photo_id,
            Trip.user_id.in_(_travel_user_ids(db, current_user)),
        )
        .first()
    )
    if not photo:
        raise HTTPException(status_code=404, detail="图片不存在")
    db.delete(photo)
    db.commit()
    return ResponseModel(data={"id": photo_id})


@router.post("/upload-policy", response_model=ResponseModel[OssPolicyOut])
async def upload_policy(
    payload: OssPolicyIn,
    current_user: Dict = Depends(get_current_user),
):
    try:
        data = create_post_policy(current_user["id"], payload.filename)
    except OssNotConfigured:
        raise HTTPException(
            status_code=503, detail="图片存储未配置，请先配置阿里云 OSS"
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return ResponseModel(data=OssPolicyOut(**data))


@router.get("/wishlist", response_model=ResponseModel[List[WishlistOut]])
async def list_wishlist(
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    user_ids = _travel_user_ids(db, current_user)
    names = _name_map(db, user_ids, current_user)
    wishes = (
        db.query(WishlistPlace)
        .filter(WishlistPlace.user_id.in_(user_ids))
        .order_by(WishlistPlace.created_at.desc())
        .all()
    )
    return ResponseModel(
        data=[
            _wish_out(wish, names, current_user["id"]) for wish in wishes
        ]
    )


@router.post(
    "/wishlist",
    response_model=ResponseModel[WishlistOut],
    status_code=http_status.HTTP_201_CREATED,
)
async def create_wish(
    payload: WishlistCreate,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    user_id = current_user["id"]
    wish = WishlistPlace(
        user_id=user_id,
        name=_clean_title(payload.name),
        address=payload.address,
        latitude=payload.latitude,
        longitude=payload.longitude,
        priority=payload.priority,
        planned_date=payload.planned_date,
        budget=Decimal(str(payload.budget)) if payload.budget is not None else None,
        notes=payload.notes,
        status=payload.status,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(wish)
    db.commit()
    db.refresh(wish)
    names = {user_id: current_user["username"]}
    return ResponseModel(data=_wish_out(wish, names, user_id))


@router.put("/wishlist/{wish_id}", response_model=ResponseModel[WishlistOut])
async def update_wish(
    wish_id: str,
    payload: WishlistUpdate,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    user_ids = _travel_user_ids(db, current_user)
    wish = _get_wish(db, wish_id, user_ids)
    _check_version(payload.version, wish.version)

    updates = payload.model_dump(exclude_unset=True, exclude={"version"})
    if "name" in updates:
        if updates["name"] is None:
            raise HTTPException(status_code=400, detail="地点名称不能为空")
        updates["name"] = _clean_title(updates["name"])
    for field in ("latitude", "longitude", "priority", "status"):
        if field in updates and updates[field] is None:
            raise HTTPException(status_code=400, detail=f"{field} 不能为空")
    if "budget" in updates and updates["budget"] is not None:
        updates["budget"] = Decimal(str(updates["budget"]))

    for field, value in updates.items():
        setattr(wish, field, value)
    wish.updated_by = current_user["id"]
    wish.version += 1
    db.commit()
    db.refresh(wish)
    names = _name_map(db, user_ids, current_user)
    return ResponseModel(data=_wish_out(wish, names, current_user["id"]))


@router.delete("/wishlist/{wish_id}", response_model=ResponseModel[Dict])
async def delete_wish(
    wish_id: str,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    wish = _get_wish(db, wish_id, _travel_user_ids(db, current_user))
    db.delete(wish)
    db.commit()
    return ResponseModel(data={"id": wish_id})


@router.get("/map", response_model=ResponseModel[TravelMapOut])
async def travel_map(
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    user_ids = _travel_user_ids(db, current_user)
    names = _name_map(db, user_ids, current_user)
    trips = (
        db.query(Trip)
        .options(selectinload(Trip.places), selectinload(Trip.photos))
        .filter(Trip.user_id.in_(user_ids))
        .order_by(Trip.start_date.desc())
        .all()
    )
    wishes = (
        db.query(WishlistPlace)
        .filter(WishlistPlace.user_id.in_(user_ids))
        .order_by(WishlistPlace.created_at.desc())
        .all()
    )
    return ResponseModel(
        data=TravelMapOut(
            trips=[
                _trip_summary(trip, names, current_user["id"]) for trip in trips
            ],
            wishes=[
                _wish_out(wish, names, current_user["id"]) for wish in wishes
            ],
        )
    )
