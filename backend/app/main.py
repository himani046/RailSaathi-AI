import os, sqlite3, uuid, heapq
from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app=FastAPI(title="RailSaathi",version="1.0")
app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:5173"],allow_methods=["*"],allow_headers=["*"])
DATABASE=Path(os.getenv("RAILSAATHI_DB",str(Path(__file__).resolve().parent.parent/"railsaathi.db")))
TRAIN={"number":"12920","name":"Sample Express","from":"Indore Junction","to":"New Delhi","platform":"3","delay_minutes":0,"coaches":["GEN","S1","S2","S3","B1","B2","A1","A2"],"source":"SIMULATED / NOT LIVE"}
NODES={"gate":(8,55),"stairs":(29,20),"bridge":(55,20),"lift":(29,82),"concourse":(55,82),"A":(84,15),"B":(84,38),"C":(84,62),"D":(84,86)}
EDGES=[("gate","stairs",25,False),("stairs","bridge",35,False),("bridge","A",25,False),("bridge","B",43,False),("gate","lift",40,True),("lift","concourse",44,True),("concourse","A",85,True),("concourse","B",60,True),("concourse","C",33,True),("concourse","D",25,True),("A","B",22,True),("B","C",22,True),("C","D",22,True)]
@contextmanager
def db():
 DATABASE.parent.mkdir(parents=True,exist_ok=True)
 c=sqlite3.connect(DATABASE);c.row_factory=sqlite3.Row
 try: yield c;c.commit()
 finally:c.close()
@app.on_event("startup")
def setup():
 with db() as c:
  c.execute("CREATE TABLE IF NOT EXISTS journeys(id TEXT PRIMARY KEY,coach TEXT,seat TEXT,language TEXT,accessible INTEGER,created TEXT)")
  c.execute("CREATE TABLE IF NOT EXISTS incidents(id TEXT PRIMARY KEY,journey_id TEXT,category TEXT,description TEXT,status TEXT,created TEXT)")
def now():return datetime.now(timezone.utc).isoformat()
class Journey(BaseModel):
 coach:str="B2"
 seat:str="36"
 language:str="en"
 accessible:bool=True
class Incident(BaseModel):
 journey_id:str|None=None
 category:str="medical"
 description:str=Field(min_length=5,max_length=500)
class IncidentStatus(BaseModel):
 status:str
class DemoUpdate(BaseModel):
 platform:str|None=None
 delay_minutes:int|None=None
class Chat(BaseModel):
 message:str
 language:str="en"
 coach:str="B2"
 accessible:bool=True
@app.get("/health")
def health():return {"status":"ok","mode":"simulated"}
@app.get("/api/train")
def get_train():return TRAIN
@app.post("/api/train/demo")
def update_train(data:DemoUpdate):
 if data.platform is not None:
  if data.platform not in ("3","5"):raise HTTPException(400,"Demo platform must be 3 or 5")
  TRAIN["platform"]=data.platform
 if data.delay_minutes is not None:
  if not 0<=data.delay_minutes<=360:raise HTTPException(400,"Invalid delay")
  TRAIN["delay_minutes"]=data.delay_minutes
 return TRAIN
@app.get("/api/station")
def station():return {"nodes":NODES,"edges":[{"from":a,"to":b,"distance":d,"step_free":ok} for a,b,d,ok in EDGES],"source":"illustrative"}
@app.get("/api/route")
def route(coach:str="B2",accessible:bool=True):
 coach=coach.upper()
 if coach not in TRAIN["coaches"]:raise HTTPException(400,"Unknown coach")
 zone="ABCD"[min(TRAIN["coaches"].index(coach)//2,3)]
 adj={n:[] for n in NODES}
 for a,b,d,ok in EDGES:
  if accessible and not ok:continue
  adj[a].append((b,d));adj[b].append((a,d))
 q=[(0,"gate",["gate"])];seen=set()
 while q:
  cost,node,path=heapq.heappop(q)
  if node in seen:continue
  seen.add(node)
  if node==zone:return {"coach":coach,"zone":zone,"platform":TRAIN["platform"],"distance_meters":cost,"path":path,"step_free":accessible,"source":"illustrative","note":"Confirm actual coach position on station displays."}
  for nxt,d in adj[node]:
   if nxt not in seen:heapq.heappush(q,(cost+d,nxt,path+[nxt]))
 raise HTTPException(404,"No route")
@app.post("/api/journeys")
def create_journey(data:Journey):
 if data.coach.upper() not in TRAIN["coaches"]:raise HTTPException(400,"Unknown coach")
 if data.language not in ("en","hi"):raise HTTPException(400,"Unsupported language")
 jid=uuid.uuid4().hex[:10]
 with db() as c:c.execute("INSERT INTO journeys VALUES (?,?,?,?,?,?)",(jid,data.coach.upper(),data.seat,data.language,int(data.accessible),now()))
 return {"id":jid,**data.model_dump(),"coach":data.coach.upper()}
@app.get("/api/journeys/{jid}")
def get_journey(jid:str):
 with db() as c:r=c.execute("SELECT * FROM journeys WHERE id=?",(jid,)).fetchone()
 if not r:raise HTTPException(404,"Unknown journey")
 return dict(r)
@app.post("/api/incidents",status_code=201)
def create_incident(data:Incident):
 if data.category not in ("medical","mobility","lost","other"):raise HTTPException(400,"Invalid category")
 if data.journey_id:
  with db() as c:
   if not c.execute("SELECT 1 FROM journeys WHERE id=?",(data.journey_id,)).fetchone():raise HTTPException(400,"Unknown journey")
 iid="RS-"+uuid.uuid4().hex[:7].upper()
 with db() as c:c.execute("INSERT INTO incidents VALUES (?,?,?,?,?,?)",(iid,data.journey_id,data.category,data.description,"reported",now()))
 return {"id":iid,"status":"reported","notice":"DEMO ONLY. No emergency service was contacted."}
@app.get("/api/incidents")
def get_incidents():
 with db() as c:return [dict(x) for x in c.execute("SELECT * FROM incidents ORDER BY created DESC LIMIT 100")]
@app.patch("/api/incidents/{iid}")
def update_incident(iid:str,data:IncidentStatus):
 order=["reported","acknowledged","assistance_arranged","resolved"]
 if data.status not in order:raise HTTPException(400,"Invalid status")
 with db() as c:
  r=c.execute("SELECT status FROM incidents WHERE id=?",(iid,)).fetchone()
  if not r:raise HTTPException(404,"Unknown incident")
  if order.index(data.status)<order.index(r["status"]):raise HTTPException(400,"Cannot reverse status")
  c.execute("UPDATE incidents SET status=? WHERE id=?",(data.status,iid))
 return {"id":iid,"status":data.status}
@app.post("/api/chat")
def chat(data:Chat):
 msg=data.message.lower();r=route(data.coach,data.accessible)
 if any(x in msg for x in ["medical","emergency","sos","help","मदद","आपात"]):
  en="For real help, alert railway staff or call railway helpline 139; for an emergency call 112. This demo does not contact them."
  hi="असली सहायता के लिए रेलवे कर्मचारियों या 139 पर कॉल करें। आपातकाल में 112 पर कॉल करें। डेमो कोई कॉल नहीं करता।"
 elif any(x in msg for x in ["coach","board","कोच","डिब्बा"]):
  en=f"Coach {data.coach} is shown near zone {r['zone']} on sample platform {TRAIN['platform']}. Verify at the station."
  hi=f"डेमो में कोच {data.coach}, ज़ोन {r['zone']} और प्लेटफॉर्म {TRAIN['platform']} पर दिखाया गया है। स्टेशन पर पुष्टि करें।"
 elif any(x in msg for x in ["delay","late","fog","देरी","कोहरा","लेट"]):
  en=f"The sample train has a simulated delay of {TRAIN['delay_minutes']} minutes."
  hi=f"डेमो ट्रेन {TRAIN['delay_minutes']} मिनट लेट है।"
 else:
  en=f"The sample train is on simulated platform {TRAIN['platform']}. Ask about your coach, delay or support."
  hi=f"डेमो ट्रेन प्लेटफॉर्म {TRAIN['platform']} पर है। कोच, देरी या मदद के बारे में पूछें।"
 return {"reply":hi if data.language=="hi" else en,"mode":"rule_based","source":"demo"}
@app.get("/api/announcements")
def announcements():
 return [{"en":f"Attention passengers. Our sample train is expected at platform {TRAIN['platform']}.","hi":f"यात्री ध्यान दें। डेमो ट्रेन प्लेटफॉर्म {TRAIN['platform']} पर आएगी।"},{"en":f"Due to fog, the sample train is delayed {TRAIN['delay_minutes']} minutes.","hi":f"कोहरे के कारण डेमो ट्रेन {TRAIN['delay_minutes']} मिनट देरी से चल रही है।"},{"en":"Passengers who need step-free access can use the lift.","hi":"जिन यात्रियों को सीढ़ी रहित रास्ता चाहिए, वे लिफ्ट का उपयोग करें।"}]
