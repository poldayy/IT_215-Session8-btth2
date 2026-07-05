from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, EmailStr
from typing import Literal, Optional

app = FastAPI()

# ================= DATABASE =================

assets = [
    {"id": 1, "serial_number": "SN-MAC-01", "model": "MacBook Pro M3", "stock_available": 5, "status": "READY"},
    {"id": 2, "serial_number": "SN-DELL-02", "model": "Dell UltraSharp 27", "stock_available": 10, "status": "READY"},
    {"id": 3, "serial_number": "SN-THINK-03", "model": "ThinkPad X1 Carbon", "stock_available": 0, "status": "REPAIRING"}
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12
    }
]

# ================= SCHEMA =================

class AssetSchema(BaseModel):
    serial_number: str
    model: str = Field(min_length=2, max_length=255)
    stock_available: int = Field(ge=0)
    status: Literal["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]

class AllocationSchema(BaseModel):
    asset_id: int
    employee_email: EmailStr
    allocated_quantity: int = Field(gt=0)
    start_date: str
    duration_months: int = Field(ge=1, le=12)

# ================= ASSET =================

@app.post("/assets")
def create_asset(asset: AssetSchema):

    if any(a["serial_number"] == asset.serial_number for a in assets):
        raise HTTPException(400, "Serial number already exists")

    new_asset = {
        "id": len(assets) + 1,
        **asset.model_dump()
    }

    assets.append(new_asset)

    return new_asset


@app.get("/assets")
def get_assets(
        keyword: Optional[str] = None,
        status: Optional[str] = None,
        min_stock: Optional[int] = None):

    result = assets

    if keyword:
        result = [
            a for a in result
            if keyword.lower() in a["serial_number"].lower()
            or keyword.lower() in a["model"].lower()
        ]

    if status:
        result = [a for a in result if a["status"] == status]

    if min_stock:
        result = [a for a in result if a["stock_available"] >= min_stock]

    return result


@app.get("/assets/{asset_id}")
def get_asset(asset_id: int):

    for asset in assets:
        if asset["id"] == asset_id:
            return asset

    raise HTTPException(404, "Asset not found")


@app.put("/assets/{asset_id}")
def update_asset(asset_id: int, asset: AssetSchema):

    for a in assets:
        if a["id"] == asset_id:
            a.update(asset.model_dump())
            return a

    raise HTTPException(404, "Asset not found")


@app.delete("/assets/{asset_id}")
def delete_asset(asset_id: int):

    for a in assets:
        if a["id"] == asset_id:
            assets.remove(a)
            return {"message": "Deleted successfully"}

    raise HTTPException(404, "Asset not found")

# ================= ALLOCATION =================

@app.post("/allocations")
def create_allocation(allocation: AllocationSchema):

    asset = None

    for a in assets:
        if a["id"] == allocation.asset_id:
            asset = a
            break

    if not asset:
        raise HTTPException(404, "Asset not found")

    if asset["status"] != "READY":
        raise HTTPException(400, "Asset is not ready")

    if allocation.allocated_quantity > asset["stock_available"]:
        raise HTTPException(400, "Not enough stock available")

    asset["stock_available"] -= allocation.allocated_quantity

    if asset["stock_available"] == 0:
        asset["status"] = "ALLOCATED"

    new_allocation = {
        "id": len(allocations) + 1,
        **allocation.model_dump()
    }

    allocations.append(new_allocation)

    return new_allocation


@app.get("/allocations")
def get_allocations():
    return allocations