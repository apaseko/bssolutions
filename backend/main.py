from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from database import engine, get_db, Base
import models, schemas
import uvicorn
import os

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Forklifts Directory API")

# Setting up Jinja templates for the frontend
templates_dir = os.path.join(os.path.dirname(__file__), "templates")
os.makedirs(templates_dir, exist_ok=True)
templates = Jinja2Templates(directory=templates_dir)

def calculate_downtime(start_date: datetime, end_date: datetime = None) -> int:
    end = end_date if end_date else datetime.now()
    delta = end - start_date
    return int(delta.total_seconds() // 60)

from fastapi.responses import HTMLResponse, FileResponse
import os

@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    return FileResponse(os.path.join(templates_dir, "index.html"))

# ================= API ROUTES =================

@app.get("/api/forklifts", response_model=List[schemas.ForkliftResponse])
def read_forklifts(search: str = None, db: Session = Depends(get_db)):
    query = db.query(models.Forklift)
    if search:
        query = query.filter(models.Forklift.number.ilike(f"%{search}%"))
    forklifts = query.order_by(models.Forklift.id).all()
    
    for f in forklifts:
        for inc in f.incidents:
            inc.downtime_minutes = calculate_downtime(inc.start_date, inc.end_date)
            
    return forklifts

@app.post("/api/forklifts", response_model=schemas.ForkliftResponse)
def create_forklift(forklift: schemas.ForkliftCreate, db: Session = Depends(get_db)):
    db_forklift = models.Forklift(**forklift.model_dump())
    try:
        db.add(db_forklift)
        db.commit()
        db.refresh(db_forklift)
        return db_forklift
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail="Error creating forklift. Number might not be unique.")

@app.put("/api/forklifts/{forklift_id}", response_model=schemas.ForkliftResponse)
def update_forklift(forklift_id: int, forklift: schemas.ForkliftUpdate, db: Session = Depends(get_db)):
    db_forklift = db.query(models.Forklift).filter(models.Forklift.id == forklift_id).first()
    if not db_forklift:
        raise HTTPException(status_code=404, detail="Forklift not found")
    
    for key, value in forklift.model_dump().items():
        setattr(db_forklift, key, value)
    
    db_forklift.updated_at = datetime.utcnow()
    try:
        db.commit()
        db.refresh(db_forklift)
        return db_forklift
    except Exception:
        db.rollback()
        raise HTTPException(status_code=400, detail="Error updating forklift.")

@app.delete("/api/forklifts/{forklift_id}")
def delete_forklift(forklift_id: int, db: Session = Depends(get_db)):
    db_forklift = db.query(models.Forklift).filter(models.Forklift.id == forklift_id).first()
    if not db_forklift:
        raise HTTPException(status_code=404, detail="Forklift not found")
    
    if len(db_forklift.incidents) > 0:
        raise HTTPException(status_code=400, detail="Невозможно удалить погрузчик с зарегистрированными простоями.")
        
    db.delete(db_forklift)
    db.commit()
    return {"ok": True}

@app.get("/api/incidents", response_model=List[schemas.IncidentResponse])
def read_incidents(forklift_id: int, db: Session = Depends(get_db)):
    incidents = db.query(models.Incident).filter(models.Incident.forklift_id == forklift_id).order_by(models.Incident.start_date.desc()).all()
    for inc in incidents:
        inc.downtime_minutes = calculate_downtime(inc.start_date, inc.end_date)
    return incidents

@app.post("/api/incidents", response_model=schemas.IncidentResponse)
def create_incident(incident: schemas.IncidentCreate, db: Session = Depends(get_db)):
    db_incident = models.Incident(**incident.model_dump())
    db.add(db_incident)
    db.commit()
    db.refresh(db_incident)
    db_incident.downtime_minutes = calculate_downtime(db_incident.start_date, db_incident.end_date)
    return db_incident

@app.put("/api/incidents/{incident_id}", response_model=schemas.IncidentResponse)
def update_incident(incident_id: int, incident: schemas.IncidentUpdate, db: Session = Depends(get_db)):
    db_incident = db.query(models.Incident).filter(models.Incident.id == incident_id).first()
    if not db_incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    for key, value in incident.model_dump().items():
        setattr(db_incident, key, value)
        
    db.commit()
    db.refresh(db_incident)
    db_incident.downtime_minutes = calculate_downtime(db_incident.start_date, db_incident.end_date)
    return db_incident

@app.delete("/api/incidents/{incident_id}")
def delete_incident(incident_id: int, db: Session = Depends(get_db)):
    db_incident = db.query(models.Incident).filter(models.Incident.id == incident_id).first()
    if not db_incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    db.delete(db_incident)
    db.commit()
    return {"ok": True}

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
