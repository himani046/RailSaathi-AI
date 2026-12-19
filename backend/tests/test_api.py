import os,tempfile
from pathlib import Path
_tmp=tempfile.TemporaryDirectory()
os.environ["RAILSAATHI_DB"]=str(Path(_tmp.name)/"test.db")
from fastapi.testclient import TestClient
from app.main import app
def test_navigation_and_accessibility():
 with TestClient(app) as c:
  assert c.get("/health").json()["status"]=="ok"
  r=c.get("/api/route?coach=B2&accessible=true").json()
  assert "lift" in r["path"] and "stairs" not in r["path"]
def test_workflow():
 with TestClient(app) as c:
  j=c.post("/api/journeys",json={"coach":"B2","seat":"36"}).json()
  r=c.post("/api/incidents",json={"journey_id":j["id"],"description":"Passenger needs medical help"});assert r.status_code==201
  iid=r.json()["id"]
  assert c.patch("/api/incidents/"+iid,json={"status":"acknowledged"}).status_code==200
  assert c.patch("/api/incidents/"+iid,json={"status":"reported"}).status_code==400
def test_disruption():
 with TestClient(app) as c:
  c.post("/api/train/demo",json={"platform":"5","delay_minutes":60})
  assert c.get("/api/route?coach=B2").json()["platform"]=="5"
  assert "60" in c.get("/api/announcements").json()[1]["en"]
