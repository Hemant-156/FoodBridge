from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr
from sqlalchemy import create_engine, Column, Integer, String, Text, ForeignKey, Boolean
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from passlib.context import CryptContext
from itsdangerous import URLSafeSerializer, BadSignature
import os

BASE_DIR=os.path.dirname(os.path.abspath(__file__))
DATABASE_URL=os.getenv("DATABASE_URL")
if not DATABASE_URL:
 DATABASE_URL="sqlite:////tmp/foodbridge.db" if os.getenv("VERCEL") else "sqlite:///./foodbridge.db"
engine=create_engine(DATABASE_URL,connect_args={"check_same_thread":False} if DATABASE_URL.startswith("sqlite") else {})
SessionLocal=sessionmaker(bind=engine,autoflush=False,autocommit=False)
Base=declarative_base()
# PBKDF2 is broadly compatible across Windows/Python environments.
# Keep bcrypt listed so previously-created bcrypt hashes can still be verified.
pwd=CryptContext(schemes=["pbkdf2_sha256","bcrypt"],deprecated="auto",default="pbkdf2_sha256")
signer=URLSafeSerializer(os.getenv("SESSION_SECRET","replace-this-secret-before-deployment"))

class User(Base):
 __tablename__="users"
 id=Column(Integer,primary_key=True)
 email=Column(String(255),unique=True,index=True,nullable=False)
 password_hash=Column(String(255),nullable=False)
 name=Column(String(120),default="")
 phone=Column(String(40),default="")
 role=Column(String(20),default="donor")
 category=Column(String(80),default="")
 address=Column(String(255),default="")
 city=Column(String(120),default="")
 pin=Column(String(20),default="")
 distance=Column(Integer,default=10)
 profile_complete=Column(Boolean,default=False)
class Food(Base):
 __tablename__="foods"
 id=Column(Integer,primary_key=True)
 owner_id=Column(Integer,ForeignKey("users.id"),nullable=False)
 name=Column(String(200),nullable=False);qty=Column(String(100),nullable=False);serves=Column(String(100),default="")
 quality=Column(String(100),nullable=False);prep=Column(String(50),default="");expiry=Column(String(50),default="")
 address=Column(String(255),nullable=False);city=Column(String(120),nullable=False);pin=Column(String(20),default="")
 notes=Column(Text,default="");wait=Column(String(80),nullable=False);photo=Column(Text,default="")
 status=Column(String(30),default="available");accepted_request_id=Column(Integer,nullable=True)
class DonationRequest(Base):
 __tablename__="requests"
 id=Column(Integer,primary_key=True)
 food_id=Column(Integer,ForeignKey("foods.id"),nullable=False)
 requester_id=Column(Integer,ForeignKey("users.id"),nullable=False)
 status=Column(String(30),default="requested")
class ProfileIn(BaseModel):
 name:str;phone:str;role:str;category:str;address:str;city:str;pin:str;distance:int=10
class FoodIn(BaseModel):
 name:str;qty:str;serves:str="";quality:str;prep:str="";expiry:str="";address:str;city:str;pin:str="";notes:str="";wait:str;photo:str|None=None
class ConfirmIn(BaseModel): received:bool
class AuthIn(BaseModel):
 email:EmailStr
 password:str
class SignupIn(BaseModel):
 email:EmailStr
 password:str
 name:str
 phone:str
 role:str

Base.metadata.create_all(bind=engine)
app=FastAPI(title="FoodBridge API",version="1.0")
app.mount("/static",StaticFiles(directory=os.path.join(BASE_DIR,"static")),name="static")
@app.get("/",response_class=HTMLResponse)
def home(): return open(os.path.join(BASE_DIR,"templates","index.html"),encoding="utf-8").read()
def current_user(request,db):
 token=request.cookies.get("fb_session")
 if not token: raise HTTPException(401,"Please login")
 try: uid=signer.loads(token)
 except BadSignature: raise HTTPException(401,"Session expired; login again")
 u=db.get(User,int(uid))
 if not u: raise HTTPException(401,"Account not found")
 return u
def user_dict(u):
 return dict(id=u.id,email=u.email,name=u.name,phone=u.phone,role=u.role,category=u.category,address=u.address,city=u.city,pin=u.pin,distance=u.distance,profile_complete=u.profile_complete)
def auth_response(u,new_user=False):
 out=JSONResponse({"user":user_dict(u),"new_user":new_user})
 out.set_cookie("fb_session",signer.dumps(u.id),httponly=True,samesite="lax",secure=False,max_age=60*60*24*7)
 return out

@app.post("/api/signup")
def signup(data:SignupIn):
 if len(data.password)<8: raise HTTPException(400,"Password must be at least 8 characters")
 if data.role not in ("donor","recipient"): raise HTTPException(400,"Choose donor or recipient")
 if not data.name.strip() or not data.phone.strip(): raise HTTPException(400,"Name and mobile number are required")
 db=SessionLocal()
 try:
  email=data.email.lower()
  if db.query(User).filter_by(email=email).first(): raise HTTPException(409,"An account with this email already exists. Please login.")
  u=User(email=email,password_hash=pwd.hash(data.password),name=data.name.strip(),phone=data.phone.strip(),role=data.role,profile_complete=False)
  db.add(u);db.commit();db.refresh(u)
  return auth_response(u,True)
 finally: db.close()

@app.post("/api/auth")
def auth(data:AuthIn):
 if len(data.password)<8: raise HTTPException(400,"Password must be at least 8 characters")
 db=SessionLocal()
 try:
  u=db.query(User).filter_by(email=data.email.lower()).first()
  if not u: raise HTTPException(404,"No account found with this email. Click Create New Account.")
  if not pwd.verify(data.password,u.password_hash): raise HTTPException(401,"Incorrect email or password")
  return auth_response(u,False)
 finally: db.close()
@app.post("/api/logout")
def logout():
 out=JSONResponse({"ok":True});out.delete_cookie("fb_session");return out
@app.put("/api/profile")
def profile(data:ProfileIn,request:Request):
 if data.role not in ("donor","recipient"): raise HTTPException(400,"Invalid role")
 if not all(x.strip() for x in [data.name,data.phone,data.category,data.address,data.city,data.pin]): raise HTTPException(400,"Please fill all required profile fields")
 db=SessionLocal()
 try:
  u=current_user(request,db);u.name=data.name.strip();u.phone=data.phone.strip();u.role=data.role;u.category=data.category;u.address=data.address.strip();u.city=data.city.strip();u.pin=data.pin.strip();u.distance=data.distance if data.role=="recipient" else 10;u.profile_complete=True;db.commit();db.refresh(u);return user_dict(u)
 finally:db.close()
def food_dict(f,db):
 owner=db.get(User,f.owner_id)
 return dict(id=f.id,owner_id=f.owner_id,donor_name=owner.name,name=f.name,qty=f.qty,serves=f.serves,quality=f.quality,prep=f.prep,expiry=f.expiry,address=f.address,city=f.city,pin=f.pin,notes=f.notes,wait=f.wait,photo=f.photo,status=f.status)
def req_dict(r,db):
 u=db.get(User,r.requester_id);f=db.get(Food,r.food_id)
 return dict(id=r.id,food_id=r.food_id,requester_id=r.requester_id,name=u.name,phone=u.phone,category=u.category,address=u.address,city=u.city,status=r.status,food_name=f.name if f else "")
@app.get("/api/dashboard")
def dashboard(request:Request):
 db=SessionLocal()
 try:
  u=current_user(request,db)
  fs=db.query(Food).all();rs=db.query(DonationRequest).all()
  donated=sum(1 for f in fs if f.status=="completed" and db.get(User,f.owner_id).role=="donor")
  return {"user":user_dict(u),"foods":[food_dict(f,db) for f in fs],"requests":[req_dict(r,db) for r in rs],"donated":donated}
 finally:db.close()
@app.post("/api/foods")
def add_food(data:FoodIn,request:Request):
 db=SessionLocal()
 try:
  u=current_user(request,db)
  if not u.profile_complete or u.role!="donor":raise HTTPException(403,"Complete donor profile first")
  if data.photo and (not data.photo.startswith("data:image/") or len(data.photo)>2_800_000):raise HTTPException(400,"Invalid image or image too large (max 2MB)")
  f=Food(owner_id=u.id,**data.model_dump());db.add(f);db.commit();return {"ok":True,"id":f.id}
 finally:db.close()
@app.post("/api/foods/{fid}/request")
def request_food(fid:int,request:Request):
 db=SessionLocal()
 try:
  u=current_user(request,db);f=db.get(Food,fid)
  if not u.profile_complete or u.role!="recipient":raise HTTPException(403,"Recipient profile required")
  if not f or f.status!="available":raise HTTPException(409,"Food is no longer available")
  if u.city.lower()!=f.city.lower():raise HTTPException(400,"This listing is outside your city in this version")
  prior=db.query(DonationRequest).filter_by(food_id=fid,requester_id=u.id).first()
  if prior and prior.status not in ("declined","cancelled"):raise HTTPException(409,"You already requested this listing")
  r=DonationRequest(food_id=fid,requester_id=u.id);db.add(r);db.commit();return {"ok":True}
 finally:db.close()
@app.post("/api/requests/{rid}/{verb}")
def request_action(rid:int,verb:str,request:Request):
 db=SessionLocal()
 try:
  u=current_user(request,db);r=db.get(DonationRequest,rid)
  if not r:raise HTTPException(404,"Request not found")
  f=db.get(Food,r.food_id)
  if f.owner_id!=u.id:raise HTTPException(403,"Only the donor can manage this request")
  if verb=="share":
   if r.status!="requested":raise HTTPException(409,"Request cannot be shared now")
   r.status="shared"
  elif verb=="decline":
   if r.status not in ("requested","shared"):raise HTTPException(409,"Cannot decline now")
   r.status="declined"
  elif verb=="accept":
   if r.status!="shared" or f.status!="available":raise HTTPException(409,"Share contact first and ensure listing is available")
   r.status="accepted";f.status="accepted";f.accepted_request_id=r.id
   for other in db.query(DonationRequest).filter_by(food_id=f.id).all():
    if other.id!=r.id and other.status in ("requested","shared"):other.status="closed"
  else:raise HTTPException(404,"Unknown action")
  db.commit();return {"ok":True}
 finally:db.close()
@app.post("/api/requests/{fid}/handover-food")
def handover(fid:int,request:Request):
 db=SessionLocal()
 try:
  u=current_user(request,db);f=db.get(Food,fid)
  if not f or f.owner_id!=u.id or f.status!="accepted":raise HTTPException(409,"Food must have an accepted request")
  f.status="handover";r=db.get(DonationRequest,f.accepted_request_id);r.status="handover";db.commit();return {"ok":True}
 finally:db.close()
@app.post("/api/requests/{rid}/confirm")
def confirm(rid:int,data:ConfirmIn,request:Request):
 db=SessionLocal()
 try:
  u=current_user(request,db);r=db.get(DonationRequest,rid)
  if not r or r.requester_id!=u.id:raise HTTPException(403,"Only the requesting recipient can confirm")
  f=db.get(Food,r.food_id)
  if r.status!="handover":raise HTTPException(409,"Donor must mark handover first")
  if data.received:r.status="confirmed";f.status="completed"
  else:r.status="accepted";f.status="accepted"
  db.commit();return {"ok":True}
 finally:db.close()
