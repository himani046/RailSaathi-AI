import re, unicodedata, io
from datetime import datetime, timedelta
from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel, Field
router=APIRouter()
LANGS={
"en":["Your coach is {coach}.","The sample platform is {platform}.","The sample delay is {delay} minutes.","For real emergencies call 112 or railway assistance 139. This demo does not dispatch help.","Ask about coach, platform, delay or emergency assistance."],
"hi":["आपका कोच {coach} है।","डेमो प्लेटफॉर्म {platform} है।","डेमो ट्रेन {delay} मिनट लेट है।","आपातकाल में 112 या रेलवे सहायता के लिए 139 पर कॉल करें। यह डेमो सहायता नहीं भेजता।","कोच, प्लेटफॉर्म, देरी या आपातकाल के बारे में पूछें।"],
"gu":["તમારો કોચ {coach} છે.","ડેમો પ્લેટફોર્મ {platform} છે.","ડેમો ટ્રેન {delay} મિનિટ મોડી છે.","કટોકટીમાં 112 અથવા રેલવે સહાય માટે 139 પર ફોન કરો. આ ડેમો મદદ મોકલતો નથી.","કોચ, પ્લેટફોર્મ, વિલંબ અથવા સહાય વિશે પૂછો."],
"mr":["तुमचा कोच {coach} आहे.","डेमो प्लॅटफॉर्म {platform} आहे.","डेमो ट्रेन {delay} मिनिटे उशिरा आहे.","आपत्कालीन मदतीसाठी 112 किंवा रेल्वे मदतीसाठी 139 वर फोन करा. हा डेमो मदत पाठवत नाही.","कोच, प्लॅटफॉर्म, विलंब किंवा मदतीबद्दल विचारा."],
"ta":["உங்கள் பெட்டி {coach}.","மாதிரி நடைமேடை {platform}.","மாதிரி ரயில் {delay} நிமிடங்கள் தாமதம்.","அவசர உதவிக்கு 112 அல்லது ரயில்வே உதவிக்கு 139 அழைக்கவும். இந்த மாதிரி உதவியை அனுப்பாது.","பெட்டி, நடைமேடை, தாமதம் அல்லது உதவி பற்றி கேளுங்கள்."],
"bn":["আপনার কোচ {coach}।","ডেমো প্ল্যাটফর্ম {platform}।","ডেমো ট্রেন {delay} মিনিট দেরি।","জরুরি সহায়তার জন্য 112 বা রেল সহায়তার জন্য 139 নম্বরে ফোন করুন। এই ডেমো সাহায্য পাঠায় না।","কোচ, প্ল্যাটফর্ম, দেরি বা সাহায্য সম্পর্কে জিজ্ঞাসা করুন।"]}
RULES=[(3,["emergency","medical","sos","ambulance","आपात","मदद","કટોકટી","મદદ","आपत्काल","உதவி","அவசர","জরুরি","সাহায্য"]),(0,["coach","seat","कोच","डिब्बा","કોચ","பெட்டி","কোচ"]),(2,["delay","late","fog","देरी","लेट","उशीर","મોડી","વિલંબ","தாமத","দেরি"]),(1,["platform","प्लेटफॉर्म","प्लॅटफॉर्म","પ્લેટફોર્મ","நடைமேடை","প্ল্যাটফর্ম"])]
def answer(message,language,coach,platform,delay):
 msg=unicodedata.normalize("NFKC",message).casefold()
 idx=next((i for i,words in RULES if any(w in msg for w in words)),4)
 return {"reply":LANGS.get(language,LANGS["en"])[idx].format(coach=coach,platform=platform,delay=delay),"intent":["coach","platform","delay","emergency","unknown"][idx],"mode":"rule_based","source":"demo"}
def extract(text):
 patterns={"number":r"(?:train\s*(?:no\.?|number)|train no\./name)\s*[:/-]?\s*(\d{5})","coach":r"(?:coach)\s*[:/-]?\s*([A-Z]{1,3}\d{0,2})\b","seat":r"(?:seat|berth)\s*(?:no\.?|number)?\s*[:/-]?\s*(\d{1,3})\b","from":r"(?:boarding station|from)\s*[:]\s*([^\n]{2,60})","to":r"(?:destination|to)\s*[:]\s*([^\n]{2,60})","date":r"(?:journey date|date of journey)\s*[:]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"}
 return {k:(m.group(1).strip() if (m:=re.search(p,text,re.I)) else "") for k,p in patterns.items()}
@router.post("/api/ticket/import")
async def ticket(file:UploadFile=File(...)):
 raw=await file.read(10*1024*1024+1)
 if len(raw)>10*1024*1024:raise HTTPException(413,"Maximum 10 MB")
 try:
  if raw.startswith(b"%PDF"):
   from pypdf import PdfReader
   text="\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(raw)).pages[:5])
   if not text.strip():raise HTTPException(422,"Scanned PDF: upload a photo instead.")
  else:
   from PIL import Image
   import pytesseract
   im=Image.open(io.BytesIO(raw))
   if im.format not in ("PNG","JPEG","WEBP") or im.width*im.height>20000000:raise HTTPException(400,"Use a JPEG, PNG or WebP under 20 megapixels.")
   text=pytesseract.image_to_string(im,timeout=20)
 except HTTPException:raise
 except Exception:raise HTTPException(422,"Unable to read ticket. For photos install Tesseract OCR on the server.")
 return {"fields":extract(text),"notice":"Review extracted fields before saving. Original file is not retained."}
class Connection(BaseModel):
 arrival:datetime
 departure:datetime
 delay_minutes:int=Field(ge=0,le=1440)
 transfer_minutes:int=Field(default=30,ge=0,le=240)
@router.post("/api/connection")
def connection(data:Connection):
 try: remaining=int((data.departure-data.arrival-timedelta(minutes=data.delay_minutes)).total_seconds()//60)
 except TypeError:raise HTTPException(400,"Use matching time zones")
 return {"remaining_minutes":remaining,"buffer_minutes":remaining-data.transfer_minutes,"risk":"missed" if remaining<0 else "tight" if remaining<data.transfer_minutes else "buffer available","source":"user-entered scenario, not live"}
