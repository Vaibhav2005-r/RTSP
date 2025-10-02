import os
from typing import List, Optional
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, constr
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId

# --- Configuration ---
DATABASE_URL = os.getenv("DATABASE_URL", "mongodb://localhost:27017")
client = AsyncIOMotorClient(DATABASE_URL)
db = client.mydatabase

# --- Pydantic Models (Data Schemas) ---
# This enforces data structure and provides validation

class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid objectid")
        return ObjectId(v)

    @classmethod
    def __modify_schema__(cls, field_schema):
        field_schema.update(type="string")

class Position(BaseModel):
    x: int = Field(..., ge=0)
    y: int = Field(..., ge=0)

class Size(BaseModel):
    width: int = Field(..., gt=0)
    height: int = Field(..., gt=0)

class OverlayBase(BaseModel):
    name: constr(min_length=1) = Field(..., description="A unique name for the overlay")
    type: str = Field(..., description="Type of overlay (e.g., 'logo', 'text')")
    position: Position
    size: Size
    content: str = Field(..., description="Content of the overlay (e.g., image URL or text string)")

class OverlayCreate(OverlayBase):
    pass

class OverlayDB(OverlayBase):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")

    class Config:
        json_encoders = {ObjectId: str}
        allow_population_by_field_name = True

# --- FastAPI App Initialization ---
app = FastAPI(
    title="Streaming Service API",
    description="API for managing video overlays.",
    version="1.0.0"
)

# --- API Endpoints (CRUD Operations) ---

@app.post("/api/overlays", response_model=OverlayDB, status_code=status.HTTP_201_CREATED)
async def create_overlay(overlay: OverlayCreate):
    """
    Create a new overlay configuration.
    """
    overlay_dict = overlay.dict()
    result = await db.overlays.insert_one(overlay_dict)
    new_overlay = await db.overlays.find_one({"_id": result.inserted_id})
    return new_overlay

@app.get("/api/overlays", response_model=List[OverlayDB])
async def get_all_overlays():
    """
    Retrieve all saved overlay configurations.
    """
    overlays = await db.overlays.find().to_list(1000)
    return overlays

@app.get("/api/overlays/{overlay_id}", response_model=OverlayDB)
async def get_overlay_by_id(overlay_id: str):
    """
    Retrieve a specific overlay by its ID.
    """
    if not ObjectId.is_valid(overlay_id):
        raise HTTPException(status_code=400, detail="Invalid MongoDB ObjectId")

    overlay = await db.overlays.find_one({"_id": ObjectId(overlay_id)})
    if overlay is None:
        raise HTTPException(status_code=404, detail=f"Overlay with id {overlay_id} not found")
    return overlay

@app.put("/api/overlays/{overlay_id}", response_model=OverlayDB)
async def update_overlay(overlay_id: str, overlay_update: OverlayCreate):
    """
    Update an existing overlay configuration.
    """
    if not ObjectId.is_valid(overlay_id):
        raise HTTPException(status_code=400, detail="Invalid MongoDB ObjectId")

    update_result = await db.overlays.update_one(
        {"_id": ObjectId(overlay_id)},
        {"$set": overlay_update.dict()}
    )

    if update_result.matched_count == 0:
        raise HTTPException(status_code=404, detail=f"Overlay with id {overlay_id} not found")

    updated_overlay = await db.overlays.find_one({"_id": ObjectId(overlay_id)})
    return updated_overlay

@app.delete("/api/overlays/{overlay_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_overlay(overlay_id: str):
    """
    Delete an overlay configuration.
    """
    if not ObjectId.is_valid(overlay_id):
        raise HTTPException(status_code=400, detail="Invalid MongoDB ObjectId")

    delete_result = await db.overlays.delete_one({"_id": ObjectId(overlay_id)})

    if delete_result.deleted_count == 0:
        raise HTTPException(status_code=404, detail=f"Overlay with id {overlay_id} not found")

    return