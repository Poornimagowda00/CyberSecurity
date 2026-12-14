import json, random, os
import threading
from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.models import *
from app.security import hash_password, verify_password, create_token, decode_token
from app.ml_service import ml_service
from app.git_service import git_service
from app.render_service import render_service

app=FastAPI(title="CYBER TWIN AI",version="1.0.0")
allowed_origins = [origin.strip() for origin in os.getenv("CORS_ALLOWED_ORIGINS", "*").split(",") if origin.strip()]
app.add_middleware(CORSMiddleware,allow_origins=allowed_origins,allow_credentials=False,allow_methods=["*"],allow_headers=["*"])

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"error":{"code":"HTTP_%d" % exc.status_code,"message":str(exc.detail),"path":request.url.path}})

@app.exception_handler(Exception)
async def async_exception_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"error":{"code":"INTERNAL_SERVER_ERROR","message":"An unexpected backend error occurred","path":request.url.path}})

class AuthRequest(BaseModel):
    email:str
    password:str
    name:str="Analyst"
    role:str="SECURITY_ANALYST"
class AssetRequest(BaseModel):
    asset_id:str
    name:str
    asset_type:str
    ip_address:str
    criticality:int=Field(50,ge=0,le=100)
    vulnerability_score:int=Field(50,ge=0,le=100)
class SimulationRequest(BaseModel):
    scenario:str
    target_asset_id:str
    intensity:int=Field(50,ge=1,le=100)
    duration:int=Field(30,ge=1,le=3600)
    event_count:int=Field(100,ge=1,le=5000)
    random_seed:int=42
class PredictionRequest(BaseModel):
    packet_count:int=100
    bytes_transferred:int=10000
    duration:float=1
    packet_rate:float=10
    failed_logins:int=0
    unique_connections:int=3
    protocol:str="TCP"
    destination_port:int=443
    source_frequency:float=5
    asset_criticality:int=50
    vulnerability_score:int=50
    historical_incidents:int=1
@app.get("/")
def backend_root():
    return {"name":"CYBER TWIN AI API","status":"ONLINE","docs":"/docs","api":"/openapi.json"}

@app.get("/health")
def health():
    return {"status":"healthy","service":"cyber-twin-backend"}

class GitConnectRequest(BaseModel):
    repository_url:str

class GitCommitRequest(BaseModel):
    message:str="Project update"
    confirmed:bool=False

class GitPushRequest(BaseModel):
    confirmed:bool=False

class RiskRequest(BaseModel):
    asset_id:str
    threat_likelihood:float=Field(.5,ge=0,le=1)
    impact:float=Field(50,ge=0,le=100)

Base.metadata.create_all(bind=engine)

@app.on_event("startup")
def startup():
    threading.Thread(target=ml_service.load_models, daemon=True).start()
    db=next(get_db())
    if db.scalar(select(User)) is None:
        admin=User(email="admin@cybertwin.ai",name="Cyber Twin Admin",role="ADMINISTRATOR",password_hash=hash_password("admin123"))
        db.add(admin); db.commit(); db.refresh(admin)
        for i,(name,typ,ip,crit,vuln) in enumerate([
            ("Edge Firewall","FIREWALL","10.0.0.1",85,35),("Core Router","ROUTER","10.0.0.2",95,25),("Auth Server","SERVER","10.0.1.10",90,70),("Customer DB","DATABASE","10.0.2.20",100,60),("Analyst Endpoint","ENDPOINT","10.0.3.15",60,45),("Cloud Gateway","GATEWAY","10.0.4.1",75,55)]):
            db.add(Asset(owner_id=admin.id,asset_id=f"AST-{i+1:03}",name=name,asset_type=typ,ip_address=ip,criticality=crit,vulnerability_score=vuln,status="SECURE" if vuln<50 else "WATCH"))
        db.commit()
    db.close()

def current_user(authorization:str|None=Header(default=None),db:Session=Depends(get_db)):
    if not authorization or not authorization.startswith("Bearer "): raise HTTPException(401,"Authentication required")
    try:
        uid=decode_token(authorization.split(" ",1)[1])
    except Exception:
        raise HTTPException(401,"Invalid token")
    user=db.get(User,uid)
    if not user: raise HTTPException(401,"User not found")
    return user

@app.post("/api/auth/register")
def register(req:AuthRequest,db:Session=Depends(get_db)):
    if db.scalar(select(User).where(User.email==req.email.lower())): raise HTTPException(409,"Email already registered")
    user=User(email=req.email.lower(),name=req.name,role=req.role,password_hash=hash_password(req.password)); db.add(user); db.commit(); db.refresh(user)
    return {"access_token":create_token(user.id),"token_type":"bearer","user":{"id":user.id,"email":user.email,"name":user.name,"role":user.role}}

@app.post("/api/auth/login")
def login(req:AuthRequest,db:Session=Depends(get_db)):
    user=db.scalar(select(User).where(User.email==req.email.lower()))
    if not user or not verify_password(req.password,user.password_hash): raise HTTPException(401,"Invalid email or password")
    return {"access_token":create_token(user.id),"token_type":"bearer","user":{"id":user.id,"email":user.email,"name":user.name,"role":user.role}}

@app.post("/api/auth/logout")
def logout(): return {"message":"Logged out"}

@app.get("/api/git/status")
def git_status(user:User=Depends(current_user)):
    available, executable = git_service.git_available()
    if not available:
        return {"git_installed":False,"git_executable":None,"initialized":False,"branch":"","changed_count":0,"changed_files":[],"remotes":[],"secret_files":[],"has_conflicts":False}
    status = git_service.status()
    status.update({"git_installed":True,"git_executable":executable,"secret_files":git_service.check_secrets()})
    return status

@app.post("/api/git/init")
def git_init(user:User=Depends(current_user)):
    try:
        return git_service.initialize()
    except RuntimeError as exc:
        raise HTTPException(400, str(exc))

@app.post("/api/git/connect")
def git_connect(req:GitConnectRequest,user:User=Depends(current_user)):
    try:
        return git_service.connect(req.repository_url)
    except RuntimeError as exc:
        raise HTTPException(400, str(exc))

@app.post("/api/git/commit")
def git_commit(req:GitCommitRequest,user:User=Depends(current_user)):
    try:
        return git_service.stage_and_commit(req.message, req.confirmed)
    except RuntimeError as exc:
        raise HTTPException(400, str(exc))

@app.post("/api/git/push")
def git_push(req:GitPushRequest,user:User=Depends(current_user)):
    try:
        return git_service.push(req.confirmed)
    except RuntimeError as exc:
        raise HTTPException(400, str(exc))

@app.post("/api/git/pull")
def git_pull(user:User=Depends(current_user)):
    try:
        return git_service.pull()
    except RuntimeError as exc:
        raise HTTPException(400, str(exc))

@app.get("/api/git/verify")
def git_verify(user:User=Depends(current_user)):
    try:
        return git_service.verify_remote()
    except RuntimeError as exc:
        raise HTTPException(400, str(exc))

@app.get("/api/deployment/status")
def deployment_status(user:User=Depends(current_user)):
    github = git_service.status()
    github["secret_files"] = git_service.check_secrets()
    return {"github": github, "render": render_service.status()}

@app.get("/api/dashboard")
def dashboard(db:Session=Depends(get_db),user:User=Depends(current_user)):
    assets=db.scalars(select(Asset).where(Asset.owner_id==user.id)).all(); sims=db.scalars(select(Simulation).where(Simulation.owner_id==user.id)).all(); incidents=db.scalars(select(Incident).where(Incident.owner_id==user.id)).all(); risks=db.scalars(select(RiskAssessment).where(RiskAssessment.owner_id==user.id).order_by(RiskAssessment.created_at.desc()).limit(100)).all()
    avg_risk=sum(r.risk_score for r in risks)/len(risks) if risks else 18
    return {"total_assets":len(assets),"active_simulations":sum(s.status in ("RUNNING","PAUSED") for s in sims),"detected_threats":len(incidents),"critical_incidents":sum(i.severity=="CRITICAL" for i in incidents),"high_risk_assets":sum(r.risk_category in ("HIGH","CRITICAL") for r in risks),"network_security_score":round(max(0,100-avg_risk),1),"risk_categories":{"LOW":sum(r.risk_category=="LOW" for r in risks),"MEDIUM":sum(r.risk_category=="MEDIUM" for r in risks),"HIGH":sum(r.risk_category=="HIGH" for r in risks),"CRITICAL":sum(r.risk_category=="CRITICAL" for r in risks)},"recent_incidents":[{"id":i.incident_id,"category":i.category,"severity":i.severity,"asset":i.related_asset,"status":i.status,"timestamp":i.timestamp.isoformat()} for i in incidents[-5:]],"assets":[{"id":a.asset_id,"name":a.name,"type":a.asset_type,"status":a.status,"criticality":a.criticality} for a in assets],"model_status":{"version":"1.0.0","trained":ml_service.rf is not None,"algorithms":["Random Forest","Isolation Forest"]}}

@app.get("/api/assets")
def get_assets(db:Session=Depends(get_db),user:User=Depends(current_user)): return {"assets":[{"id":a.id,"asset_id":a.asset_id,"name":a.name,"asset_type":a.asset_type,"ip_address":a.ip_address,"criticality":a.criticality,"vulnerability_score":a.vulnerability_score,"status":a.status} for a in db.scalars(select(Asset).where(Asset.owner_id==user.id)).all()]}

@app.post("/api/assets")
def add_asset(req:AssetRequest,db:Session=Depends(get_db),user:User=Depends(current_user)):
    if db.scalar(select(Asset).where(Asset.asset_id==req.asset_id,Asset.owner_id==user.id)): raise HTTPException(409,"Asset ID already exists")
    a=Asset(owner_id=user.id,asset_id=req.asset_id,name=req.name,asset_type=req.asset_type,ip_address=req.ip_address,criticality=req.criticality,vulnerability_score=req.vulnerability_score,status="WATCH" if req.vulnerability_score>=60 else "SECURE"); db.add(a); db.commit(); db.refresh(a)
    return {"id":a.id,"asset_id":a.asset_id,"name":a.name,"asset_type":a.asset_type,"ip_address":a.ip_address,"criticality":a.criticality,"vulnerability_score":a.vulnerability_score,"status":a.status}

@app.put("/api/assets/{asset_id}")
def update_asset(asset_id:str,req:AssetRequest,db:Session=Depends(get_db),user:User=Depends(current_user)):
    a=db.scalar(select(Asset).where(Asset.asset_id==asset_id,Asset.owner_id==user.id));
    if not a: raise HTTPException(404,"Asset not found")
    for k,v in req.model_dump().items(): setattr(a,k,v)
    a.status="WATCH" if a.vulnerability_score>=60 else "SECURE"; db.commit(); return {"asset_id":a.asset_id,"name":a.name,"status":a.status}

@app.delete("/api/assets/{asset_id}")
def delete_asset(asset_id:str,db:Session=Depends(get_db),user:User=Depends(current_user)):
    a=db.scalar(select(Asset).where(Asset.asset_id==asset_id,Asset.owner_id==user.id));
    if not a: raise HTTPException(404,"Asset not found")
    db.delete(a); db.commit(); return {"message":"Asset deleted"}

@app.post("/api/simulations")
def create_simulation(req:SimulationRequest,db:Session=Depends(get_db),user:User=Depends(current_user)):
    asset=db.scalar(select(Asset).where(Asset.asset_id==req.target_asset_id,Asset.owner_id==user.id));
    if not asset: raise HTTPException(404,"Target asset not found")
    sim=Simulation(owner_id=user.id,scenario=req.scenario,target_asset_id=req.target_asset_id,intensity=req.intensity,duration=req.duration,event_count=req.event_count,status="RUNNING",random_seed=req.random_seed); db.add(sim); db.commit(); db.refresh(sim)
    rng=random.Random(req.random_seed); payloads=[]; event_specs=[]
    for i in range(req.event_count):
        packets=int(rng.uniform(200,5000)*(req.intensity/50)); bytes_=packets*rng.randint(500,4000); failed=rng.randint(0,30) if req.scenario=="BRUTE_FORCE" else rng.randint(0,3)
        payload={"packet_count":packets,"bytes_transferred":bytes_,"duration":round(rng.uniform(.2,30),2),"packet_rate":round(packets/rng.uniform(1,15),2),"failed_logins":failed,"unique_connections":rng.randint(3,60),"protocol":"TCP","destination_port":rng.choice([22,80,443,445,3389]),"source_frequency":round(rng.uniform(5,100),2),"asset_criticality":asset.criticality,"vulnerability_score":asset.vulnerability_score,"historical_incidents":rng.randint(0,8)}
        payloads.append(payload)
        event_specs.append({"packets":packets,"bytes":bytes_,"failed":failed,"duration":payload["duration"]})
    results=ml_service.predict_many(payloads)
    events=[]
    for spec,result in zip(event_specs,results):
        ev=SyntheticEvent(simulation_id=sim.id,event_category=req.scenario,source_asset="EXT-SYNTHETIC",destination_asset=req.target_asset_id,protocol="TCP",packet_count=spec["packets"],byte_count=spec["bytes"],duration=spec["duration"],failed_logins=spec["failed"],prediction=result["predicted_class"],confidence=result["confidence"],anomaly_score=result["anomaly_score"]); db.add(ev); events.append({"event_category":ev.event_category,"packet_count":spec["packets"],"prediction":ev.prediction,"confidence":ev.confidence,"anomaly_score":ev.anomaly_score})
    suspicious=sum(e["prediction"]!="NORMAL" for e in events)
    if suspicious:
        incident=Incident(owner_id=user.id,incident_id=f"INC-{sim.id:05}-{datetime.utcnow().strftime('%H%M')}",category=req.scenario,severity="CRITICAL" if suspicious/max(len(events),1)>.7 else "HIGH",related_asset=req.target_asset_id,status="INVESTIGATING")
        db.add(incident)
        db.add(Recommendation(owner_id=user.id,title=f"Contain {req.scenario.replace('_',' ').title()} activity",reason="Synthetic model detected suspicious activity on a virtual asset.",priority="HIGH",related_asset=req.target_asset_id,expected_benefit="Reduce exposure and detection risk",action="Review traffic, restrict source access, and apply scenario-specific controls."))
    db.commit(); sim.status="COMPLETED"; db.commit()
    return {"id":sim.id,"scenario":req.scenario,"target_asset_id":req.target_asset_id,"status":sim.status,"event_count":len(events),"suspicious_events":suspicious,"model_version":"1.0.0","random_seed":req.random_seed}

@app.get("/api/simulations")
def list_sims(db:Session=Depends(get_db),user:User=Depends(current_user)): return {"simulations":[{"id":s.id,"scenario":s.scenario,"target_asset_id":s.target_asset_id,"status":s.status,"event_count":s.event_count,"created_at":s.created_at.isoformat()} for s in db.scalars(select(Simulation).where(Simulation.owner_id==user.id).order_by(Simulation.created_at.desc())).all()]}

@app.get("/api/simulations/{id}")
def get_sim(id:int,db:Session=Depends(get_db),user:User=Depends(current_user)):
    s=db.get(Simulation,id); 
    if not s or s.owner_id!=user.id: raise HTTPException(404,"Simulation not found")
    events=db.scalars(select(SyntheticEvent).where(SyntheticEvent.simulation_id==id).limit(500)).all()
    return {"id":s.id,"scenario":s.scenario,"target_asset_id":s.target_asset_id,"status":s.status,"event_count":s.event_count,"random_seed":s.random_seed,"events":[{"id":e.id,"category":e.event_category,"source":e.source_asset,"destination":e.destination_asset,"packet_count":e.packet_count,"prediction":e.prediction,"confidence":e.confidence,"anomaly_score":e.anomaly_score,"timestamp":e.timestamp.isoformat()} for e in events]}

def update_simulation_status(id: int, status: str, db: Session, user: User):
    simulation = db.get(Simulation, id)
    if not simulation or simulation.owner_id != user.id:
        raise HTTPException(404, "Simulation not found")
    simulation.status = status
    db.commit()
    db.refresh(simulation)
    return {"id":simulation.id,"status":simulation.status}

@app.post("/api/simulations/{id}/pause")
def pause_simulation(id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return update_simulation_status(id, "PAUSED", db, user)

@app.post("/api/simulations/{id}/resume")
def resume_simulation(id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return update_simulation_status(id, "RUNNING", db, user)

@app.post("/api/simulations/{id}/stop")
def stop_simulation(id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return update_simulation_status(id, "STOPPED", db, user)

@app.post("/api/predictions")
def predict(req:PredictionRequest): return ml_service.predict(req.model_dump())
@app.get("/api/predictions")
def prediction_history(db:Session=Depends(get_db),user:User=Depends(current_user)): return {"predictions":[]}

@app.post("/api/risk/assess")
def assess_risk(req:RiskRequest,db:Session=Depends(get_db),user:User=Depends(current_user)):
    asset=db.scalar(select(Asset).where(Asset.asset_id==req.asset_id,Asset.owner_id==user.id));
    if not asset: raise HTTPException(404,"Asset not found")
    impact=(asset.criticality*.55)+(asset.vulnerability_score*.35)+(req.impact*.10)
    score=round(min(100,req.threat_likelihood*(impact)*100/100),1)
    category="LOW" if score<25 else "MEDIUM" if score<50 else "HIGH" if score<75 else "CRITICAL"
    factors=[]
    if asset.vulnerability_score>=60: factors.append("Elevated vulnerability severity")
    if asset.criticality>=75: factors.append("High asset criticality")
    if req.threat_likelihood>=.6: factors.append("Elevated estimated threat likelihood")
    explanation="Risk is derived from the configured likelihood and impact formula. "+(", ".join(factors) if factors else "No elevated risk factors were identified")+"."
    r=RiskAssessment(owner_id=user.id,asset_id=req.asset_id,likelihood=req.threat_likelihood,impact=impact,risk_score=score,risk_category=category,explanation=explanation); db.add(r); db.commit(); db.refresh(r)
    return {"asset_id":req.asset_id,"likelihood":req.threat_likelihood,"impact":round(impact,2),"risk_score":score,"risk_category":category,"explanation":explanation,"formula":"Risk Score = Threat Likelihood × Impact, scaled to 0–100"}

@app.get("/api/risk/summary")
def risk_summary(db:Session=Depends(get_db),user:User=Depends(current_user)):
    assets=db.scalars(select(Asset).where(Asset.owner_id==user.id)).all(); latest={}
    for r in db.scalars(select(RiskAssessment).where(RiskAssessment.owner_id==user.id).order_by(RiskAssessment.created_at.desc())).all(): latest.setdefault(r.asset_id,r)
    items=[]
    for a in assets:
        r=latest.get(a.asset_id); score=r.risk_score if r else round((a.criticality*.45+a.vulnerability_score*.55)*.45,1); cat="LOW" if score<25 else "MEDIUM" if score<50 else "HIGH" if score<75 else "CRITICAL"
        items.append({"asset_id":a.asset_id,"name":a.name,"risk_score":score,"risk_category":cat})
    return {"assets":items,"network_average":round(sum(i["risk_score"] for i in items)/len(items),1) if items else 0}

@app.get("/api/incidents")
def incidents(db:Session=Depends(get_db),user:User=Depends(current_user)): return {"incidents":[{"id":i.id,"incident_id":i.incident_id,"category":i.category,"severity":i.severity,"related_asset":i.related_asset,"status":i.status,"notes":i.notes,"timestamp":i.timestamp.isoformat()} for i in db.scalars(select(Incident).where(Incident.owner_id==user.id).order_by(Incident.timestamp.desc())).all()]}
@app.post("/api/incidents")
def add_incident(payload:dict,db:Session=Depends(get_db),user:User=Depends(current_user)):
    i=Incident(owner_id=user.id,incident_id=f"INC-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",category=payload.get("category","OTHER"),severity=payload.get("severity","MEDIUM"),related_asset=payload.get("related_asset","UNASSIGNED"),status=payload.get("status","INVESTIGATING"),notes=payload.get("notes","")); db.add(i); db.commit(); db.refresh(i); return {"id":i.id,"incident_id":i.incident_id}
@app.put("/api/incidents/{id}")
def update_incident(id:int,payload:dict,db:Session=Depends(get_db),user:User=Depends(current_user)):
    i=db.get(Incident,id); 
    if not i or i.owner_id!=user.id: raise HTTPException(404,"Incident not found")
    for k in ("status","notes","severity"): 
        if k in payload: setattr(i,k,payload[k])
    db.commit(); return {"id":i.id,"status":i.status}

@app.get("/api/recommendations")
def recommendations(db:Session=Depends(get_db),user:User=Depends(current_user)): return {"recommendations":[{"id":r.id,"title":r.title,"reason":r.reason,"priority":r.priority,"related_asset":r.related_asset,"expected_benefit":r.expected_benefit,"action":r.action,"status":r.status} for r in db.scalars(select(Recommendation).where(Recommendation.owner_id==user.id)).all()]}
@app.put("/api/recommendations/{id}")
def update_rec(id:int,payload:dict,db:Session=Depends(get_db),user:User=Depends(current_user)):
    r=db.get(Recommendation,id); 
    if not r or r.owner_id!=user.id: raise HTTPException(404,"Recommendation not found")
    r.status=payload.get("status",r.status); db.commit(); return {"id":r.id,"status":r.status}

@app.post("/api/experiments")
def create_experiment(payload:dict,db:Session=Depends(get_db),user:User=Depends(current_user)):
    e=Experiment(owner_id=user.id,name=payload.get("name","Untitled experiment"),configuration=json.dumps(payload.get("configuration",{})),random_seed=int(payload.get("random_seed",42)),model_version="1.0.0",results=json.dumps(payload.get("results",{}))); db.add(e); db.commit(); db.refresh(e); return {"id":e.id,"name":e.name,"created_at":e.created_at.isoformat()}
@app.get("/api/experiments")
def experiments(db:Session=Depends(get_db),user:User=Depends(current_user)): return {"experiments":[{"id":e.id,"name":e.name,"random_seed":e.random_seed,"model_version":e.model_version,"created_at":e.created_at.isoformat()} for e in db.scalars(select(Experiment).where(Experiment.owner_id==user.id)).all()]}
@app.get("/api/experiments/{id}")
def experiment(id:int,db:Session=Depends(get_db),user:User=Depends(current_user)):
    e=db.get(Experiment,id); 
    if not e or e.owner_id!=user.id: raise HTTPException(404,"Experiment not found")
    return {"id":e.id,"name":e.name,"configuration":json.loads(e.configuration),"random_seed":e.random_seed,"model_version":e.model_version,"results":json.loads(e.results)}

@app.get("/api/models")
def models(db:Session=Depends(get_db),user:User=Depends(current_user)): return {"models":[{"name":"Threat Classifier","algorithm":"Random Forest","version":"1.0.0","dataset":"Reproducible synthetic cyber traffic dataset","deployed":True},{"name":"Anomaly Detector","algorithm":"Isolation Forest","version":"1.0.0","dataset":"Reproducible synthetic cyber traffic dataset","deployed":True},{"name":"Risk Classifier","algorithm":"XGBoost","version":"1.0.0","dataset":"Reproducible synthetic cyber traffic dataset","deployed":True}]}
@app.get("/api/models/metrics")
def metrics(): return {"metrics":ml_service.metrics,"feature_importance":ml_service.feature_importance,"features":["packet_count","bytes_transferred","duration","packet_rate","failed_logins","unique_connections","protocol_code","destination_port","source_frequency","asset_criticality","vulnerability_score","historical_incidents"]}

@app.post("/api/reports")
def report(payload:dict): return {"id":"RPT-"+datetime.utcnow().strftime("%Y%m%d%H%M%S"),"title":payload.get("title","CYBER TWIN AI Security Assessment"),"created_at":datetime.utcnow().isoformat(),"format":"JSON","status":"GENERATED"}
@app.get("/api/reports/{id}")
def get_report(id:str): return {"id":id,"title":"CYBER TWIN AI Security Assessment","status":"GENERATED","sections":["Project information","Network asset summary","Detection results","Risk assessment","Recommendations","Model information"]}
