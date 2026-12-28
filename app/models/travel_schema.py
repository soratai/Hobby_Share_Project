from datetime import date, datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

Priority = Literal["low", "medium", "high"]
WishStatus = Literal["wish", "planned", "visited"]


class TripPlaceIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    address: Optional[str] = Field(default=None, max_length=300)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    sort_order: int = 0
    notes: Optional[str] = Field(default=None, max_length=1000)


class TripPlaceOut(BaseModel):
    id: str
    name: str
    address: Optional[str] = None
    latitude: float
    longitude: float
    sort_order: int
    notes: Optional[str] = None


class TripCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    start_date: date
    end_date: date
    cover_url: Optional[str] = Field(default=None, max_length=512)
    notes: Optional[str] = Field(default=None, max_length=5000)
    companions: Optional[str] = Field(default=None, max_length=200)
    tags: List[str] = Field(default_factory=list, max_length=20)
    places: List[TripPlaceIn] = Field(default_factory=list, max_length=100)


class TripUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    cover_url: Optional[str] = Field(default=None, max_length=512)
    notes: Optional[str] = Field(default=None, max_length=5000)
    companions: Optional[str] = Field(default=None, max_length=200)
    tags: Optional[List[str]] = Field(default=None, max_length=20)
    places: Optional[List[TripPlaceIn]] = Field(default=None, max_length=100)
    version: Optional[int] = None


class TripPhotoOut(BaseModel):
    id: str
    place_id: Optional[str] = None
    url: str
    thumbnail_url: Optional[str] = None
    sort_order: int
    created_at: datetime


class TripPhotoCreate(BaseModel):
    url: str = Field(min_length=1, max_length=512)
    thumbnail_url: Optional[str] = Field(default=None, max_length=512)
    place_id: Optional[str] = None
    sort_order: int = 0


class TripSummaryOut(BaseModel):
    id: str
    title: str
    start_date: date
    end_date: date
    cover_url: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    companions: Optional[str] = None
    place_count: int
    photo_count: int
    places: List[TripPlaceOut] = Field(default_factory=list)
    version: int
    owner_id: str = ""
    owner_name: str = ""
    is_me: bool = True


class TripDetailOut(TripSummaryOut):
    notes: Optional[str] = None
    photos: List[TripPhotoOut] = Field(default_factory=list)


class WishlistCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    address: Optional[str] = Field(default=None, max_length=300)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    priority: Priority = "medium"
    planned_date: Optional[date] = None
    budget: Optional[float] = Field(default=None, ge=0)
    notes: Optional[str] = Field(default=None, max_length=1000)
    status: WishStatus = "wish"


class WishlistUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    address: Optional[str] = Field(default=None, max_length=300)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    priority: Optional[Priority] = None
    planned_date: Optional[date] = None
    budget: Optional[float] = Field(default=None, ge=0)
    notes: Optional[str] = Field(default=None, max_length=1000)
    status: Optional[WishStatus] = None
    version: Optional[int] = None


class WishlistOut(BaseModel):
    id: str
    name: str
    address: Optional[str] = None
    latitude: float
    longitude: float
    priority: str
    planned_date: Optional[date] = None
    budget: Optional[float] = None
    notes: Optional[str] = None
    status: str
    converted_trip_id: Optional[str] = None
    version: int
    owner_id: str = ""
    owner_name: str = ""
    is_me: bool = True
    created_at: datetime
    updated_at: datetime


class TravelMapOut(BaseModel):
    trips: List[TripSummaryOut] = Field(default_factory=list)
    wishes: List[WishlistOut] = Field(default_factory=list)


class OssPolicyIn(BaseModel):
    filename: str = Field(min_length=1, max_length=255)


class OssPolicyOut(BaseModel):
    host: str
    key: str
    policy: str
    access_key_id: str
    signature: str
    public_url: str
    expire_at: str
    max_size: int
