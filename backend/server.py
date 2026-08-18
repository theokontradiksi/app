from datetime import datetime, timezone
from pathlib import Path
import logging
import os
import uuid

from dotenv import load_dotenv
from fastapi import APIRouter, FastAPI, HTTPException
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field, ConfigDict
from starlette.middleware.cors import CORSMiddleware

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")
client = AsyncIOMotorClient(os.environ["MONGO_URL"])
db = client[os.environ["DB_NAME"]]
app = FastAPI(title="Main Engine Predictive Maintenance API")
api = APIRouter(prefix="/api")

class Telemetry(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    source: str = "SIMULASI"
    running_hours: float
    exhaust_temp: float
    lube_pressure: float
    vibration: float
    note: str = ""

class TelemetryCreate(BaseModel):
    source: str = "OPERATOR"
    running_hours: float
    exhaust_temp: float
    lube_pressure: float
    vibration: float
    note: str = ""

PDF_BASELINES = {
    "exhaust_temp": {"baseline": 350.0, "critical": 450.0, "unit": "°C", "label": "Exhaust Gas Temperature"},
    "lube_pressure": {"baseline": 4.5, "critical": 3.5, "unit": "bar", "label": "Lube Oil Pressure"},
    "vibration": {"baseline": 2.0, "critical": 6.0, "unit": "mm/s", "label": "Vibration"},
}

class BaselineOverride(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    parameter: str
    baseline: float
    critical: float
    reason: str = ""
    proposed_by: str
    status: str = "PENDING"
    senior_engineer: str = ""
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    decided_at: str = ""

class OverrideCreate(BaseModel):
    parameter: str
    baseline: float
    critical: float
    reason: str = ""
    proposed_by: str

class OverrideDecision(BaseModel):
    decision: str
    senior_engineer: str

@api.get("/")
async def root():
    return {"message": "Main Engine monitoring API ready"}

@api.get("/baselines")
async def get_baselines():
    result = []
    for param, pdf in PDF_BASELINES.items():
        doc = await db.baseline_overrides.find_one(
            {"parameter": param, "status": "APPROVED"}, {"_id": 0}, sort=[("decided_at", -1)]
        )
        entry = {"parameter": param, "unit": pdf["unit"], "label": pdf["label"],
                 "pdf_baseline": pdf["baseline"], "pdf_critical": pdf["critical"]}
        if doc:
            entry.update(baseline=doc["baseline"], critical=doc["critical"], source="OVERRIDE",
                         approved_by=doc["senior_engineer"], approved_at=doc["decided_at"])
        else:
            entry.update(baseline=pdf["baseline"], critical=pdf["critical"], source="PDF",
                         approved_by="", approved_at="")
        result.append(entry)
    return result

@api.get("/baselines/overrides", response_model=list[BaselineOverride])
async def list_overrides():
    return await db.baseline_overrides.find({}, {"_id": 0}).sort("created_at", -1).to_list(50)

@api.post("/baselines/overrides", response_model=BaselineOverride)
async def create_override(payload: OverrideCreate):
    if payload.parameter not in PDF_BASELINES:
        raise HTTPException(400, "Parameter tidak dikenal")
    pdf = PDF_BASELINES[payload.parameter]
    up = pdf["critical"] > pdf["baseline"]
    if (up and payload.critical <= payload.baseline) or (not up and payload.critical >= payload.baseline):
        raise HTTPException(400, "Nilai kritis tidak konsisten dengan arah parameter")
    item = BaselineOverride(**payload.model_dump())
    await db.baseline_overrides.insert_one(item.model_dump())
    return item

@api.post("/baselines/overrides/{override_id}/decision", response_model=BaselineOverride)
async def decide_override(override_id: str, payload: OverrideDecision):
    if payload.decision not in ("APPROVED", "REJECTED"):
        raise HTTPException(400, "Keputusan harus APPROVED atau REJECTED")
    doc = await db.baseline_overrides.find_one_and_update(
        {"id": override_id, "status": "PENDING"},
        {"$set": {"status": payload.decision, "senior_engineer": payload.senior_engineer,
                  "decided_at": datetime.now(timezone.utc).isoformat()}},
        projection={"_id": 0}, return_document=True,
    )
    if not doc:
        raise HTTPException(404, "Usulan override tidak ditemukan atau sudah diputuskan")
    return doc

@api.get("/telemetry", response_model=list[Telemetry])
async def get_telemetry():
    docs = await db.telemetry.find({}, {"_id": 0}).sort("timestamp", -1).to_list(120)
    for doc in docs:
        if isinstance(doc.get("timestamp"), str):
            doc["timestamp"] = datetime.fromisoformat(doc["timestamp"])
    return docs

@api.post("/telemetry", response_model=Telemetry)
async def create_telemetry(payload: TelemetryCreate):
    item = Telemetry(**payload.model_dump())
    doc = item.model_dump()
    doc["timestamp"] = doc["timestamp"].isoformat()
    await db.telemetry.insert_one(doc)
    return item

app.include_router(api)
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)
logging.basicConfig(level=logging.INFO)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()