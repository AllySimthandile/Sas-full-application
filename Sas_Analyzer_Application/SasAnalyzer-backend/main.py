"""
Clean, production-ready FastAPI backend for SAS Code Analyzer
Using MongoDB Atlas for persistent storage
"""
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel, EmailStr
from llm_analyzer import analyze_code
from database import db
from auth import (
    get_password_hash, 
    verify_password, 
    create_access_token, 
    get_current_user,
    is_admin_email,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    ADMIN_EMAIL
)
from email_service import email_service
from fastapi.middleware.cors import CORSMiddleware
from datetime import timedelta, datetime
from typing import Optional
import os
import re
from dotenv import load_dotenv
import logging

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(title="SAS Code Analyzer API", version="2.0.0")

# CORS Configuration
allowed_origins = [origin.strip() for origin in os.getenv("ALLOWED_ORIGINS", "*").split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins if "*" not in allowed_origins else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def _monitoring_users_mongo_filter() -> dict:
    """Exclude bootstrap admin accounts from monitoring tables and stats."""
    nor_clauses: list = [{"role": "admin"}]
    admin_mail = (ADMIN_EMAIL or "").strip().lower()
    if admin_mail:
        nor_clauses.append({"email": re.compile("^" + re.escape(admin_mail) + "$", re.IGNORECASE)})
    return {"$nor": nor_clauses}


def send_registration_notifications_task(
    is_admin_flag: bool,
    user_email: str,
    username_val: str,
):
    """After response: notify admin inbox only (NOTIFICATION_EMAIL) via Resend."""
    if is_admin_flag:
        return

    try:
        ok = email_service.send_registration_notification_email(user_email, username_val)
        if not ok:
            logger.error(
                "Registration notification NOT sent (NOTIFICATION_EMAIL). "
                "Check Resend logs and NOTIFICATION_EMAIL / RESEND_*."
            )
    except Exception as e:
        logger.exception("Registration notification email failed: %s", e)


def _user_may_login(user: dict) -> bool:
    """Require approved account; tolerate legacy docs with no status via is_approved."""
    status = user.get("status")
    if status == "approved":
        return True
    if status == "pending":
        return False
    return bool(user.get("is_approved", False))


@app.on_event("startup")
async def bootstrap_admin_user():
    """Ensure admin user exists and is approved in production."""
    try:
        admin_email = os.getenv("ADMIN_EMAIL", "").strip().lower()
        admin_password = os.getenv("ADMIN_PASSWORD", "")

        if not admin_email:
            logger.warning("ADMIN_EMAIL not set; skipping admin bootstrap")
            return
        if not admin_password:
            logger.warning("ADMIN_PASSWORD not set; skipping admin bootstrap")
            return

        existing_admin = db.get_user_by_email(admin_email)
        if not existing_admin:
            admin_id = db.create_user(
                email=admin_email,
                password_hash=get_password_hash(admin_password),
                username="admin",
                role="admin"
            )
            db.db.users.update_one(
                {"_id": admin_id},
                {"$set": {"is_approved": True, "status": "approved", "is_active": True, "role": "admin"}}
            )
            logger.info(f"✅ Bootstrapped admin user: {admin_email}")
            return

        db.db.users.update_one(
            {"_id": existing_admin["_id"]},
            {"$set": {
                "role": "admin",
                "is_approved": True,
                "status": "approved",
                "is_active": True,
                "password_hash": get_password_hash(admin_password),
                "updated_at": datetime.utcnow()
            }}
        )
        logger.info(f"✅ Synced admin approval state for: {admin_email}")
    except Exception as e:
        logger.error(f"❌ Admin bootstrap failed: {e}")

# === Models ===
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    username: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class CodeAnalysisRequest(BaseModel):
    sas_code: str
    user_id: Optional[str] = None

class SASConfig(BaseModel):
    sas_user: str = ""
    sas_password: str = ""
    sas_server: str = ""

class AdminActionRequest(BaseModel):
    email: EmailStr

# === Health Check ===
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Test MongoDB connection
        db_stats = db.db.command("dbstats")
        return {
            "status": "healthy",
            "database": "MongoDB Atlas",
            "database_size_mb": round(db_stats.get("dataSize", 0) / 1024 / 1024, 2),
            "version": "2.0.0"
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "database": "MongoDB Atlas",
            "error": str(e),
            "version": "2.0.0"
        }

# === Authentication Endpoints ===
@app.post("/auth/register")
async def register(user_data: UserCreate, background_tasks: BackgroundTasks):
    """Register new user (auto-approve admin). Emails are sent asynchronously."""
    try:
        clean_email = str(user_data.email).strip().lower()
        existing = db.get_user_by_email(clean_email)
        if existing:
            raise HTTPException(status_code=400, detail="Email already registered")
        
        # Check if username taken
        existing_user = db.db.users.find_one({"username": user_data.username})
        if existing_user:
            raise HTTPException(status_code=400, detail="Username already taken")
        
        # Create user
        password_hash = get_password_hash(user_data.password)
        is_admin = is_admin_email(clean_email)
        user_id = db.create_user(
            email=clean_email,
            password_hash=password_hash,
            username=user_data.username,
            role="admin" if is_admin else "user"
        )
        if user_id is None:
            logger.error("MongoDB insert_user returned None — registration aborted")
            raise HTTPException(status_code=500, detail="Database error while creating user")

        persisted = db.get_user_by_id(str(user_id))
        if not persisted:
            logger.error("MongoDB user missing immediately after insert: %s", user_id)
            raise HTTPException(status_code=500, detail="Could not persist user record")
        logger.info("MongoDB user persisted id=%s email=%s", str(user_id), clean_email)

        # Auto-approve admin email at DB level already (create_user sets role/admin state)
        if is_admin:
            db.db.users.update_one(
                {"_id": user_id},
                {"$set": {"is_approved": True, "status": "approved", "role": "admin"}}
            )
            logger.info(f"✅ Admin account ensured approved: {clean_email}")
            approval_status = "approved"
        else:
            approval_status = "pending"

        background_tasks.add_task(
            send_registration_notifications_task,
            is_admin,
            clean_email,
            user_data.username,
        )

        return {
            "message": (
                "Registration successful. You can log in after an admin approves your account."
                if not is_admin
                else f"Registration successful! Status: {approval_status}"
            ),
            "user_id": str(user_id),
            "is_admin": is_admin,
            "status": approval_status,
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration error: {e}")
        raise HTTPException(status_code=500, detail=f"Registration failed: {str(e)}")

@app.post("/auth/login")
async def login(user_data: UserLogin):
    """Login user"""
    try:
        clean_login_email = str(user_data.email).strip().lower()
        user = db.get_user_by_email(clean_login_email)
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        # Verify password
        if not verify_password(user_data.password, user['password_hash']):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        # Check if user is active
        if not user.get('is_active', True):
            raise HTTPException(status_code=403, detail="Account is deactivated")
        
        if not _user_may_login(user):
            raise HTTPException(
                status_code=403,
                detail="Your account is pending admin approval",
            )
        
        # Create access token
        access_token = create_access_token(
            data={"sub": str(user['_id'])},
            expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        
        is_admin = is_admin_email(clean_login_email)
        logger.info(f"User logged in: {clean_login_email} (Admin: {is_admin})")
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user_id": str(user['_id']),
            "username": user.get('username'),
            "email": user['email'],
            "is_admin": is_admin
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail=f"Login failed: {str(e)}")

# === Analysis Endpoint ===
@app.post("/analyze")
async def analyze_sas_code(request: CodeAnalysisRequest, current_user_id: str = Depends(get_current_user)):
    """Analyze SAS code"""
    try:
        sas_code = request.sas_code.strip()
        if not sas_code:
            raise HTTPException(status_code=400, detail="No SAS code provided")
        
        logger.info(f"Analyzing code for user: {current_user_id}")
        
        # Analyze with Gemini
        result = analyze_code(sas_code)
        
        # Save to MongoDB
        analysis_id = db.save_analysis(
            user_id=current_user_id,
            code=sas_code,
            analysis=str(result),
            metadata={"result": result}
        )
        
        return {
            "analysis_id": str(analysis_id),
            "result": result,
            "timestamp": "2024-01-01T00:00:00Z"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/latest")
async def get_latest_analysis(current_user_id: str = Depends(get_current_user)):
    """Get latest analysis for current user"""
    try:
        latest = db.get_latest_analysis(current_user_id)
        if not latest:
            return {"code": "", "analysis": ""}
        return {
            "code": latest.get("code", ""),
            "analysis": latest.get("analysis", ""),
            "created_at": latest.get("created_at")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/analyses")
async def get_analyses(current_user_id: str = Depends(get_current_user), limit: int = 10):
    """Get user's analysis history"""
    try:
        analyses = db.get_user_analyses(current_user_id, limit)
        
        return {
            "analyses": [{
                "id": str(a['_id']),
                "created_at": a['created_at'],
                "summary": a.get('result', {}).get('summary', '')[:100]
            } for a in analyses]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# === User Profile ===
@app.get("/user/profile")
async def get_profile(current_user_id: str = Depends(get_current_user)):
    """Get user profile"""
    try:
        user = db.get_user_by_id(current_user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {
            "id": str(user['_id']),
            "email": user['email'],
            "username": user.get('username'),
            "is_admin": is_admin_email(user['email']),
            "created_at": user.get('created_at'),
            "sas_config": user.get('sas_config', {})
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/user/sas-config")
async def update_sas_config(config: SASConfig, current_user_id: str = Depends(get_current_user)):
    """Update user's SAS configuration"""
    try:
        db.update_sas_config(current_user_id, config.dict())
        return {"message": "SAS configuration updated"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/sas-config")
async def get_sas_config(current_user_id: str = Depends(get_current_user)):
    """Compatibility endpoint for frontend config fetch"""
    try:
        user = db.get_user_by_id(current_user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return {
            "configured": bool(user.get("sas_config")),
            "config": user.get("sas_config", {}),
            "email": user.get("sas_config", {}).get("sas_user", ""),
            "region": user.get("sas_config", {}).get("sas_server", "")
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/sas-config")
async def set_sas_config(payload: dict, current_user_id: str = Depends(get_current_user)):
    """Compatibility endpoint for frontend config save"""
    try:
        mapped = {
            "sas_user": payload.get("email", ""),
            "sas_password": payload.get("password", ""),
            "sas_server": payload.get("region", "")
        }
        db.update_sas_config(current_user_id, mapped)
        return {"message": "SAS configuration saved"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# === Admin Endpoints ===
@app.get("/admin/users")
async def get_all_users(current_user_id: str = Depends(get_current_user)):
    """Get all users (admin only)"""
    try:
        user = db.get_user_by_id(current_user_id)
        if not user or not is_admin_email(user['email']):
            raise HTTPException(status_code=403, detail="Admin access required")
        
        monitoring = _monitoring_users_mongo_filter()
        users = list(db.db.users.find(monitoring, {
            "_id": 1, "email": 1, "username": 1, "created_at": 1,
            "is_active": 1, "is_approved": 1, "status": 1, "role": 1
        }).sort("created_at", -1))
        
        return {
            "users": [{
                "id": str(u['_id']),
                "email": u['email'],
                "username": u.get('username'),
                "created_at": u.get('created_at'),
                "is_active": u.get('is_active', True),
                "is_approved": u.get('is_approved', False),
                "status": u.get("status", "pending" if not u.get("is_approved") else "approved"),
                "role": u.get("role", "user"),
                "analyses_count": db.db.analyses.count_documents({"user_id": u["_id"]})
            } for u in users]
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/admin/stats")
async def get_admin_stats(current_user_id: str = Depends(get_current_user)):
    """Get system statistics (admin only)"""
    try:
        user = db.get_user_by_id(current_user_id)
        if not user or not is_admin_email(user['email']):
            raise HTTPException(status_code=403, detail="Admin access required")
        
        monitoring = _monitoring_users_mongo_filter()
        total_users = db.db.users.count_documents(monitoring)
        active_users = db.db.users.count_documents({"$and": [monitoring, {"is_active": True}]})
        pending_users = db.db.users.count_documents({"$and": [monitoring, {"is_approved": False}]})
        total_analyses = db.db.analyses.count_documents({})
        
        return {
            "total_users": total_users,
            "active_users": active_users,
            "pending_users": pending_users,
            "total_analyses": total_analyses,
            "db_size": "MongoDB Atlas"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/admin/users/{user_email}/approve")
async def approve_user(user_email: str, current_user_id: str = Depends(get_current_user)):
    """Approve user (admin only)"""
    try:
        admin = db.get_user_by_id(current_user_id)
        if not admin or not is_admin_email(admin['email']):
            raise HTTPException(status_code=403, detail="Admin access required")
        
        success = db.approve_user_by_email(user_email)
        if not success:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {"message": f"User {user_email} approved"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/admin/users/{user_email}/approve")
async def approve_user_post(user_email: str, current_user_id: str = Depends(get_current_user)):
    return await approve_user(user_email, current_user_id)

@app.post("/admin/users/{user_email}/disapprove")
async def disapprove_user(user_email: str, current_user_id: str = Depends(get_current_user)):
    """Disapprove user (admin only)"""
    try:
        admin = db.get_user_by_id(current_user_id)
        if not admin or not is_admin_email(admin['email']):
            raise HTTPException(status_code=403, detail="Admin access required")

        success = db.set_user_approval_status(user_email, False)
        if not success:
            raise HTTPException(status_code=404, detail="User not found")

        return {"message": f"User {user_email} disapproved"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/admin/users/{user_email}")
async def delete_user(user_email: str, current_user_id: str = Depends(get_current_user)):
    """Delete user (admin only)"""
    try:
        admin = db.get_user_by_id(current_user_id)
        if not admin or not is_admin_email(admin['email']):
            raise HTTPException(status_code=403, detail="Admin access required")
        
        if user_email == admin['email']:
            raise HTTPException(status_code=400, detail="Cannot delete yourself")
        
        success = db.delete_user(user_email)
        if not success:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {"message": f"User {user_email} deleted"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/admin/users/{user_email}/toggle-active")
async def toggle_user_active(user_email: str, current_user_id: str = Depends(get_current_user)):
    """Toggle user active status (admin only)"""
    try:
        admin = db.get_user_by_id(current_user_id)
        if not admin or not is_admin_email(admin['email']):
            raise HTTPException(status_code=403, detail="Admin access required")
        
        user = db.get_user_by_email(user_email)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        new_status = not user.get('is_active', True)
        db.db.users.update_one(
            {"_id": user['_id']},
            {"$set": {"is_active": new_status}}
        )
        
        return {"message": f"User {user_email} {'activated' if new_status else 'deactivated'}"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/admin/users/{user_email}/toggle")
async def toggle_user_active_post(user_email: str, current_user_id: str = Depends(get_current_user)):
    return await toggle_user_active(user_email, current_user_id)

@app.get("/admin/users/{user_email}")
async def get_user_details(user_email: str, current_user_id: str = Depends(get_current_user)):
    """Get one user details (admin only)"""
    try:
        admin = db.get_user_by_id(current_user_id)
        if not admin or not is_admin_email(admin['email']):
            raise HTTPException(status_code=403, detail="Admin access required")
        user = db.get_user_by_email(user_email)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return {
            "_id": str(user["_id"]),
            "email": user.get("email"),
            "username": user.get("username"),
            "created_at": user.get("created_at"),
            "is_active": user.get("is_active", True),
            "is_approved": user.get("is_approved", False),
            "status": user.get("status", "pending" if not user.get("is_approved") else "approved"),
            "role": user.get("role", "user"),
            "sas_config": user.get("sas_config", {}),
            "analyses_count": db.db.analyses.count_documents({"user_id": user["_id"]})
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/admin/notifications")
async def get_admin_notifications(current_user_id: str = Depends(get_current_user)):
    """Pending users for admin bell"""
    try:
        admin = db.get_user_by_id(current_user_id)
        if not admin or not is_admin_email(admin['email']):
            raise HTTPException(status_code=403, detail="Admin access required")
        monitoring = _monitoring_users_mongo_filter()
        pending = list(db.db.users.find(
            {"$and": [monitoring, {"is_approved": False}]},
            {"email": 1, "username": 1, "created_at": 1, "is_approved": 1, "status": 1}
        ).sort("created_at", -1).limit(50))
        return {
            "pending_users": len(pending),
            "recent_registrations": [{
                "email": u.get("email"),
                "username": u.get("username"),
                "created_at": u.get("created_at"),
                "is_approved": u.get("is_approved", False),
                "status": u.get("status", "pending"),
            } for u in pending]
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/admin/pending-users")
async def pending_users(current_user_id: str = Depends(get_current_user)):
    """Required endpoint: list pending users"""
    data = await get_admin_notifications(current_user_id)
    return {"users": data["recent_registrations"]}

@app.post("/admin/approve-user")
async def approve_user_by_body(payload: AdminActionRequest, current_user_id: str = Depends(get_current_user)):
    """Required endpoint: approve user by email body"""
    return await approve_user_post(payload.email, current_user_id)

@app.post("/admin/reject-user")
async def reject_user_by_body(payload: AdminActionRequest, current_user_id: str = Depends(get_current_user)):
    """Required endpoint: reject user by email body"""
    try:
        admin = db.get_user_by_id(current_user_id)
        if not admin or not is_admin_email(admin['email']):
            raise HTTPException(status_code=403, detail="Admin access required")
        success = db.reject_user_by_email(payload.email)
        if not success:
            raise HTTPException(status_code=404, detail="User not found")
        return {"message": f"User {payload.email} rejected"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/admin/login")
async def admin_login(user_data: UserLogin):
    """Admin login compatibility endpoint"""
    login_result = await login(user_data)
    if not login_result.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin access required")
    return login_result

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "7860")))
