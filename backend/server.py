from datetime import datetime, timezone
from pathlib import Path
import logging
import os
import uuid

from dotenv import load_dotenv
from fastapi import APIRouter, FastAPI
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

@api.get("/")
async def root():
    return {"message": "Main Engine monitoring API ready"}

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