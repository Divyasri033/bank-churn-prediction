from fastapi import FastAPI, HTTPException, Query, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List, Dict
import pandas as pd
import numpy as np
import joblib
import shap
import logging
from datetime import datetime, timedelta
import json
import os
from uuid import uuid4
# Add after your other imports
from plaid_client import plaid_client, SANDBOX_TEST_CREDENTIALS
# Import your new modules
from bonus_discovery import BonusDiscoveryEngine, UserProfile, bonus_engine
from financial_optimizer import FinancialOptimizer, financial_optimizer

# ============================================
# PHASE 2: NEW IMPORTS
# ============================================
from ai_churn_assistant import AIChurnAssistant, UserFinancialProfile, ai_assistant
from opportunity_sequencer import OpportunitySequencer, opportunity_sequencer

# ============================================
# PHASE 3: NEW IMPORTS
# ============================================
from requirement_tracker import (
    requirement_tracker, BonusRequirement, RequirementType, 
    RequirementStatus
)
from notification_service import notification_service, NotificationService

# ============================================
# PHASE 4: AUTHENTICATION IMPORTS
# ============================================
from supabase_client import db
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Financial Intelligence Platform",
    version="4.0.0",
    description="AI-Powered Bank Churn Prediction + Bonus Discovery + Financial Optimization + AI Churning Assistant + Automated Requirement Tracking + Authentication"
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load your existing pipeline
try:
    pipeline = joblib.load("bank_churn_pipeline.pkl")
    logger.info("✅ Pipeline loaded successfully")
except Exception as e:
    logger.error(f"❌ Error loading pipeline: {e}")
    pipeline = None

# -------------------------
# INPUT SCHEMAS
# -------------------------
class CustomerData(BaseModel):
    CreditScore: int
    Age: int
    Balance: float
    Tenure: int
    NumOfProducts: int
    HasCrCard: int
    IsActiveMember: int
    EstimatedSalary: float
    Gender: Optional[str] = "Unknown"
    Country: Optional[str] = "Unknown"
    
    class Config:
        populate_by_name = True
        extra = "ignore"

class BonusFilters(BaseModel):
    min_bonus: Optional[int] = None
    max_effort: Optional[str] = None
    bonus_type: Optional[str] = None
    max_risk: Optional[str] = None
    state: Optional[str] = None
    sort_by: Optional[str] = "highest_roi"

class UserProfileInput(BaseModel):
    credit_score: int
    annual_income: float
    state: str
    existing_banks: List[str] = []
    recent_inquiries: int = 0
    business_owner: bool = False
    monthly_dd_amount: float
    risk_tolerance: str = "Medium"

# -------------------------
# PHASE 2: INPUT SCHEMAS
# -------------------------
class ApprovalRequest(BaseModel):
    credit_score: int = Field(..., ge=300, le=850)
    monthly_dd: float = Field(...)
    bank_name: str = Field(...)
    bonus_amount: float = Field(...)
    recent_inquiries: int = Field(0, ge=0, le=10)
    existing_customer: bool = Field(False)

class OpportunityRequest(BaseModel):
    credit_score: int = Field(700, ge=300, le=850)
    existing_banks: str = Field("")

class StrategyRequest(BaseModel):
    credit_score: int = Field(700, ge=300, le=850)
    monthly_dd: float = Field(3000)
    risk_tolerance: str = Field("Medium", pattern="^(Low|Medium|High)$")
    annual_income: float = Field(75000)
    monthly_spending: float = Field(3000)

class SequenceRequest(BaseModel):
    time_horizon_days: int = Field(90, ge=30, le=365)
    risk_level: str = Field("Medium")

# -------------------------
# PHASE 3: INPUT SCHEMAS
# -------------------------
class AddRequirementRequest(BaseModel):
    bonus_id: int
    bank_name: str
    bonus_amount: float
    requirement_type: str
    description: str
    target_value: float
    deadline_days: int = 30

# ============================================
# PHASE 4: AUTHENTICATION SCHEMAS
# ============================================

class SignUpRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None

class SignInRequest(BaseModel):
    email: EmailStr
    password: str

# -------------------------
# PREPROCESS FUNCTION
# -------------------------
def preprocess_input(data_dict):
    """Convert input dict to DataFrame with proper preprocessing"""
    df = pd.DataFrame([data_dict])
    
    column_mapping = {
        "CreditScore": "credit_score",
        "Age": "age",
        "Balance": "balance",
        "Tenure": "tenure",
        "NumOfProducts": "products_number",
        "HasCrCard": "credit_card",
        "IsActiveMember": "active_member",
        "EstimatedSalary": "estimated_salary",
        "Gender": "gender",
        "Country": "country"
    }
    
    df = df.rename(columns=column_mapping)
    
    numeric_cols = ["credit_score", "age", "balance", "tenure", "products_number", "credit_card", "active_member", "estimated_salary"]
    
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    
    if "gender" not in df.columns:
        df["gender"] = "Unknown"
    if "country" not in df.columns:
        df["country"] = "Unknown"
    
    return df

# -------------------------
# HOME & HEALTH
# -------------------------
@app.get("/")
def home():
    return {
        "message": "Financial Intelligence Platform",
        "version": "4.0.0",
        "features": [
            "churn_prediction", 
            "bonus_discovery", 
            "financial_optimization", 
            "shap_explainability",
            "ai_churning_assistant",
            "opportunity_sequencing",
            "automated_requirement_tracking",
            "notification_service",
            "authentication"
        ],
        "status": "operational"
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "model_loaded": pipeline is not None,
        "bonus_engine_loaded": True,
        "ai_assistant_loaded": True,
        "tracker_loaded": True,
        "version": "4.0.0",
        "timestamp": datetime.now().isoformat()
    }

# ============================================
# PHASE 4: AUTHENTICATION ENDPOINTS
# ============================================

@app.post("/auth/signup")
async def signup(request: SignUpRequest):
    """Register a new user"""
    result = db.sign_up(request.email, request.password, request.full_name)
    
    if result.get("success"):
        return {
            "success": True,
            "message": "Account created successfully! Please check your email for verification.",
            "user": {
                "id": result["user"].id,
                "email": result["user"].email
            },
            "session": result["session"].access_token if result.get("session") else None
        }
    else:
        raise HTTPException(status_code=400, detail=result.get("error", "Signup failed"))

@app.post("/auth/signin")
async def signin(request: SignInRequest):
    """Login to existing account"""
    result = db.sign_in(request.email, request.password)
    
    if result.get("success"):
        return {
            "success": True,
            "message": "Login successful",
            "user": {
                "id": result["user"].id,
                "email": result["user"].email
            },
            "session": result["session"].access_token
        }
    else:
        raise HTTPException(status_code=401, detail=result.get("error", "Invalid credentials"))

@app.post("/auth/signout")
async def signout(authorization: str = Header(None)):
    """Logout current user"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    token = authorization.replace("Bearer ", "")
    result = db.sign_out(token)
    return {"success": True, "message": "Logged out successfully"}

@app.get("/auth/me")
async def get_current_user(authorization: str = Header(None)):
    """Get current logged-in user info"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    token = authorization.replace("Bearer ", "")
    result = db.get_current_user(token)
    
    if result.get("success"):
        user = result["user"]
        profile = db.get_profile(user.id)
        return {
            "success": True,
            "user": {
                "id": user.id,
                "email": user.email,
                "created_at": user.created_at
            },
            "profile": profile
        }
    else:
        raise HTTPException(status_code=401, detail="Invalid session")

# ============================================
# PROTECTED PREDICTION ENDPOINT
# ============================================

@app.post("/predict-protected")
async def predict_protected(data: CustomerData, authorization: str = Header(None)):
    """Churn prediction with authentication - saves to user history"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Please login first")
    
    token = authorization.replace("Bearer ", "")
    auth_result = db.get_current_user(token)
    
    if not auth_result.get("success"):
        raise HTTPException(status_code=401, detail="Invalid session")
    
    user = auth_result["user"]
    
    # Make prediction
    if pipeline is None:
        raise HTTPException(status_code=500, detail="Model not loaded")
    
    data_dict = data.dict()
    df = preprocess_input(data_dict)
    prob = pipeline.predict_proba(df)[0][1]
    prediction_text = "Will Churn" if prob > 0.5 else "Will Not Churn"
    
    # Save to database
    db.save_prediction(user.id, {
        "credit_score": data.CreditScore,
        "age": data.Age,
        "balance": data.Balance,
        "tenure": data.Tenure,
        "num_products": data.NumOfProducts,
        "has_credit_card": data.HasCrCard,
        "is_active_member": data.IsActiveMember,
        "estimated_salary": data.EstimatedSalary,
        "gender": data.Gender,
        "country": data.Country,
        "churn_probability": round(float(prob), 4),
        "prediction": prediction_text
    })
    
    # Also get optimization score
    opt_score = financial_optimizer.calculate_optimization_score(data_dict)
    
    return {
        "success": True,
        "churn_probability": round(float(prob), 4),
        "prediction": prediction_text,
        "financial_health_score": opt_score["optimization_score"],
        "financial_rating": opt_score["rating"]
    }

@app.get("/user/history")
async def get_prediction_history(authorization: str = Header(None)):
    """Get user's prediction history"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Please login first")
    
    token = authorization.replace("Bearer ", "")
    auth_result = db.get_current_user(token)
    
    if not auth_result.get("success"):
        raise HTTPException(status_code=401, detail="Invalid session")
    
    history = db.get_prediction_history(auth_result["user"].id)
    return {"success": True, "history": history}

# -------------------------
# EXISTING ENDPOINTS (Phase 1-3)
# -------------------------
@app.post("/predict")
def predict(data: CustomerData):
    """Public churn prediction endpoint (guest mode - no save)"""
    try:
        if pipeline is None:
            raise HTTPException(status_code=500, detail="Model not loaded")
        
        data_dict = data.dict()
        df = preprocess_input(data_dict)
        prob = pipeline.predict_proba(df)[0][1]
        
        opt_score = financial_optimizer.calculate_optimization_score(data_dict)
        
        return {
            "churn_probability": round(float(prob), 4),
            "prediction": "Will Churn" if prob > 0.5 else "Will Not Churn",
            "financial_health_score": opt_score["optimization_score"],
            "financial_rating": opt_score["rating"]
        }
    except Exception as e:
        logger.error(f"Prediction error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/explain")
def explain(data: CustomerData):
    """SHAP explainability endpoint"""
    try:
        if pipeline is None:
            raise HTTPException(status_code=500, detail="Model not loaded")
        
        data_dict = data.dict()
        df = preprocess_input(data_dict)
        prob = pipeline.predict_proba(df)[0][1]
        
        preprocessor = pipeline.named_steps["preprocessor"]
        model = pipeline.named_steps["model"]
        
        X_processed = preprocessor.transform(df)
        
        if hasattr(X_processed, "toarray"):
            X_processed = X_processed.toarray()
        
        if X_processed.ndim == 1:
            X_processed = X_processed.reshape(1, -1)
        
        try:
            feature_names = preprocessor.get_feature_names_out()
        except:
            feature_names = [f"feature_{i}" for i in range(X_processed.shape[1])]
        
        clean_names = []
        for name in feature_names:
            name = name.replace("num__", "").replace("cat__", "")
            name = name.replace("_", " ").title()
            clean_names.append(name)
        
        model_type = type(model).__name__
        
        if "RandomForest" in model_type or "XGB" in model_type or "LGBM" in model_type:
            explainer = shap.TreeExplainer(model)
            shap_values = explainer.shap_values(X_processed)
            
            if isinstance(shap_values, list):
                shap_values_for_pred = shap_values[1] if len(shap_values) > 1 else shap_values[0]
            else:
                shap_values_for_pred = shap_values
            
            if shap_values_for_pred.ndim == 3:
                shap_vals = shap_values_for_pred[0, :, 1] if shap_values_for_pred.shape[2] == 2 else shap_values_for_pred[0, :, 0]
            elif shap_values_for_pred.ndim == 2:
                shap_vals = shap_values_for_pred[0] if shap_values_for_pred.shape[0] == 1 else shap_values_for_pred[:, 0]
            else:
                shap_vals = shap_values_for_pred
        else:
            background = X_processed
            explainer = shap.KernelExplainer(model.predict_proba, background)
            shap_values = explainer.shap_values(X_processed, nsamples=100)
            
            if isinstance(shap_values, list):
                shap_vals = shap_values[1][0] if len(shap_values) > 1 else shap_values[0][0]
            else:
                shap_vals = shap_values[0]
        
        if isinstance(shap_vals, np.ndarray):
            if shap_vals.ndim > 1:
                shap_vals = shap_vals.flatten()
        else:
            shap_vals = np.array([shap_vals]) if isinstance(shap_vals, (int, float)) else shap_vals
        
        explanation = []
        for i in range(min(len(clean_names), len(shap_vals))):
            try:
                impact = float(shap_vals[i]) if isinstance(shap_vals[i], (int, float, np.number)) else 0.0
                explanation.append({
                    "feature": clean_names[i],
                    "shap_value": round(impact, 4),
                    "impact_direction": "Increases churn risk" if impact > 0 else "Decreases churn risk" if impact < 0 else "Neutral impact",
                    "impact_magnitude": "High" if abs(impact) > 0.1 else "Medium" if abs(impact) > 0.01 else "Low"
                })
            except Exception as e:
                logger.warning(f"Error processing feature {i}: {e}")
                continue
        
        explanation = sorted(explanation, key=lambda x: abs(x["shap_value"]), reverse=True)[:5]
        
        if prob > 0.7:
            risk_level = "High"
            recommendation = "🚨 Immediate intervention recommended - consider retention offer"
        elif prob > 0.3:
            risk_level = "Medium"
            recommendation = "⚠️ Monitor closely and engage with personalized offers"
        else:
            risk_level = "Low"
            recommendation = "✅ Continue regular engagement and loyalty programs"
        
        return {
            "churn_probability": round(float(prob), 4),
            "risk_level": risk_level,
            "prediction": "Will Churn" if prob > 0.5 else "Will Not Churn",
            "top_factors": explanation,
            "recommendation": recommendation,
            "summary": f"Customer has {risk_level.lower()} risk of churn with {round(prob*100, 1)}% probability."
        }
    
    except Exception as e:
        logger.error(f"Explanation error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=400, detail=str(e))

# -------------------------
# BONUS DISCOVERY ENDPOINTS (Phase 1)
# -------------------------
@app.get("/bonuses")
def get_all_bonuses():
    return {
        "total_bonuses": len(bonus_engine.bonuses),
        "bonuses": bonus_engine.bonuses,
        "total_value": sum(b['bonus_amount'] for b in bonus_engine.bonuses)
    }

@app.post("/bonuses/filter")
def filter_bonuses(filters: BonusFilters):
    filter_dict = filters.dict(exclude_none=True)
    filtered = bonus_engine.filter_bonuses(filter_dict)
    sorted_bonuses = bonus_engine.sort_bonuses(filtered, filters.sort_by)
    
    return {
        "total_matches": len(sorted_bonuses),
        "bonuses": sorted_bonuses[:20],
        "applied_filters": filter_dict,
        "sort_by": filters.sort_by
    }

@app.post("/bonuses/match-user")
def match_user_to_bonuses(user_profile: UserProfileInput):
    profile = UserProfile(
        credit_score=user_profile.credit_score,
        annual_income=user_profile.annual_income,
        state=user_profile.state,
        existing_banks=user_profile.existing_banks,
        recent_inquiries=user_profile.recent_inquiries,
        business_owner=user_profile.business_owner,
        monthly_dd_amount=user_profile.monthly_dd_amount,
        risk_tolerance=user_profile.risk_tolerance
    )
    
    matches = bonus_engine.match_user_to_bonuses(profile)
    return matches

@app.post("/bonuses/roi-sequence")
def calculate_roi_sequence(available_capital: float = Query(..., description="Available capital to invest")):
    sequence = bonus_engine.calculate_roi_sequence(bonus_engine.bonuses, available_capital)
    return sequence

# -------------------------
# FINANCIAL OPTIMIZATION ENDPOINTS (Phase 1)
# -------------------------
@app.post("/financial-score")
def get_financial_score(data: CustomerData):
    data_dict = data.dict()
    score = financial_optimizer.calculate_optimization_score(data_dict)
    return score

@app.post("/earning-potential")
def get_earning_potential(data: CustomerData):
    data_dict = data.dict()
    potential = financial_optimizer.predict_earning_potential(data_dict)
    return potential

@app.post("/optimization-plan")
def get_optimization_plan(data: CustomerData):
    data_dict = data.dict()
    
    df = preprocess_input(data_dict)
    churn_prob = pipeline.predict_proba(df)[0][1] if pipeline else 0.5
    financial_score = financial_optimizer.calculate_optimization_score(data_dict)
    earning_potential = financial_optimizer.predict_earning_potential(data_dict)
    
    return {
        "current_state": {
            "churn_risk": "High" if churn_prob > 0.7 else "Medium" if churn_prob > 0.3 else "Low",
            "financial_health": financial_score["rating"],
            "optimization_score": financial_score["optimization_score"]
        },
        "recommendations": financial_score["recommendations"],
        "earning_opportunities": earning_potential,
        "next_steps": [
            "Complete profile for personalized bonus matches",
            "Start with low-effort bank bonuses",
            "Track your progress in dashboard",
            "Set up direct deposit for bonus qualification",
            "Monitor credit score for better offers"
        ]
    }

# -------------------------
# INSIGHTS & ANALYTICS (Phase 1)
# -------------------------
@app.get("/insights/top-banks")
def get_top_banks():
    bank_stats = {}
    for bonus in bonus_engine.bonuses:
        bank = bonus['bank_name']
        if bank not in bank_stats:
            bank_stats[bank] = []
        bank_stats[bank].append(bonus)
    
    top_banks = []
    for bank, bonuses in bank_stats.items():
        top_banks.append({
            "bank_name": bank,
            "total_bonus_value": sum(b['bonus_amount'] for b in bonuses),
            "number_of_offers": len(bonuses),
            "avg_effort": sum(b['difficulty_score'] for b in bonuses) / len(bonuses)
        })
    
    return sorted(top_banks, key=lambda x: x['total_bonus_value'], reverse=True)

@app.get("/insights/best-timing")
def get_best_timing():
    return {
        "best_months": ["January", "October", "November"],
        "reason": "Banks launch Q4 and Q1 promotions",
        "average_payout_time": "75 days",
        "recommendation": "Apply 2-3 months before planned expenses",
        "seasonal_trends": {
            "Q1": "New year resolutions - high bonuses",
            "Q2": "Tax season - savings focused",
            "Q3": "Summer slowdown - fewer offers",
            "Q4": "Holiday spending - best bonuses"
        }
    }

@app.get("/stats")
def get_platform_stats():
    return {
        "total_bank_offers": len(bonus_engine.bonuses),
        "total_potential_earnings": sum(b['bonus_amount'] for b in bonus_engine.bonuses),
        "average_roi": round(sum(b['roi_percent'] for b in bonus_engine.bonuses) / len(bonus_engine.bonuses), 2),
        "active_users": 1250,
        "total_earnings_platform": 875000,
        "success_rate": "94%",
        "average_user_savings": 700
    }

# -------------------------
# AI CHURNING ASSISTANT ENDPOINTS (Phase 2)
# -------------------------
@app.post("/ai/approval-chance")
async def predict_approval_chance(request: ApprovalRequest):
    user_profile = UserFinancialProfile(
        user_id="temp",
        credit_score=request.credit_score,
        annual_income=75000,
        monthly_spending=3000,
        top_categories=["Groceries", "Dining"],
        existing_banks=["Chase"] if request.existing_customer else [],
        recent_inquiries=request.recent_inquiries,
        direct_deposit_amount=request.monthly_dd,
        avg_balance=10000,
        risk_tolerance="Medium",
        churn_risk_score=0.2
    )
    
    bank_offer = {
        "bank_name": request.bank_name,
        "bonus_amount": request.bonus_amount,
        "direct_deposit_amount": 500 if request.bonus_amount < 500 else 1500,
        "hard_pull": request.bonus_amount > 400,
        "requirements": f"Deposit ${request.bonus_amount/2} within 60 days"
    }
    
    result = ai_assistant.predict_approval_chance(user_profile, bank_offer)
    return result

@app.post("/ai/spending-analysis")
async def analyze_spending():
    result = ai_assistant.analyze_spending_patterns("user123", [])
    return result

@app.post("/ai/missed-opportunities")
async def missed_opportunities(request: OpportunityRequest):
    existing_list = [b.strip() for b in request.existing_banks.split(",")] if request.existing_banks else []
    
    user_profile = UserFinancialProfile(
        user_id="temp",
        credit_score=request.credit_score,
        annual_income=75000,
        monthly_spending=3000,
        top_categories=["Groceries"],
        existing_banks=existing_list,
        recent_inquiries=2,
        direct_deposit_amount=3000,
        avg_balance=10000,
        risk_tolerance="Medium",
        churn_risk_score=0.2
    )
    
    opportunities = ai_assistant.detect_missed_opportunities(user_profile)
    return {
        "opportunities": opportunities, 
        "total_opportunities": len(opportunities),
        "estimated_value": sum(500 for _ in opportunities)
    }

@app.get("/ai/optimal-timing")
async def optimal_timing():
    return ai_assistant.suggest_optimal_timing(None)

@app.post("/ai/warning")
async def check_over_churning(recent_inquiries: int = Query(..., ge=0, le=10)):
    user_profile = UserFinancialProfile(
        user_id="temp", 
        credit_score=700, 
        annual_income=75000,
        monthly_spending=3000, 
        top_categories=[], 
        existing_banks=[],
        recent_inquiries=recent_inquiries, 
        direct_deposit_amount=3000,
        avg_balance=10000, 
        risk_tolerance="Medium", 
        churn_risk_score=0.2
    )
    return ai_assistant.warn_over_churning(user_profile)

@app.post("/ai/simplify-requirements")
async def simplify_requirements(
    bank_name: str = Query(...),
    bonus_amount: float = Query(...),
    requirement_text: str = Query("")
):
    bank_offer = {
        "bank_name": bank_name,
        "bonus_amount": bonus_amount,
        "direct_deposit_required": "direct deposit" in requirement_text.lower(),
        "direct_deposit_amount": 500,
        "min_deposit": 500,
        "time_to_payout_days": 90,
        "requirements": requirement_text
    }
    return ai_assistant.explain_requirements_simply(bank_offer)

@app.post("/ai/personalized-strategy")
async def personalized_strategy(request: StrategyRequest):
    user_profile = UserFinancialProfile(
        user_id="temp", 
        credit_score=request.credit_score, 
        annual_income=request.annual_income,
        monthly_spending=request.monthly_spending, 
        top_categories=[], 
        existing_banks=[],
        recent_inquiries=1, 
        direct_deposit_amount=request.monthly_dd,
        avg_balance=10000, 
        risk_tolerance=request.risk_tolerance, 
        churn_risk_score=0.2
    )
    return ai_assistant.build_personalized_strategy(user_profile)

# -------------------------
# OPPORTUNITY SEQUENCING ENDPOINTS (Phase 2)
# -------------------------
@app.get("/plan/30-day")
async def plan_30_day():
    user_profile = {"credit_score": 720, "income": 75000}
    return opportunity_sequencer.create_30_day_plan(user_profile)

@app.get("/plan/90-day")
async def plan_90_day():
    user_profile = {"credit_score": 720, "income": 75000}
    return opportunity_sequencer.create_90_day_plan(user_profile)

@app.get("/plan/1-year")
async def plan_1_year():
    user_profile = {"credit_score": 720, "income": 75000}
    return opportunity_sequencer.create_1_year_plan(user_profile)

@app.post("/plan/sequence")
async def sequence_opportunities(request: SequenceRequest):
    user_profile = {"credit_score": 720, "income": 75000, "risk_level": request.risk_level}
    sequence = opportunity_sequencer.sequence_opportunities(user_profile, request.time_horizon_days)
    
    total_roi = 0
    if isinstance(sequence, list):
        for item in sequence:
            if isinstance(item, dict):
                total_roi += item.get("expected_roi", 0)
    
    roi_projection = opportunity_sequencer.calculate_roi_projection({
        "total_expected_roi": total_roi, 
        "timeframe": f"{request.time_horizon_days} days"
    })
    
    return {
        "time_horizon_days": request.time_horizon_days,
        "sequence": sequence,
        "roi_projection": roi_projection,
        "total_opportunities": len(sequence) if isinstance(sequence, list) else 0
    }

# -------------------------
# REQUIREMENT TRACKING ENDPOINTS (Phase 3)
# -------------------------
@app.get("/tracker/all")
async def get_all_requirements():
    return {
        "requirements": requirement_tracker.get_all_active_requirements(),
        "summary": requirement_tracker.get_summary_stats()
    }

@app.get("/tracker/bank/{bank_name}")
async def get_requirements_by_bank(bank_name: str):
    return {
        "bank_name": bank_name,
        "requirements": requirement_tracker.get_requirements_by_bank(bank_name)
    }

@app.get("/tracker/at-risk")
async def get_at_risk_requirements():
    return {
        "at_risk_count": len(requirement_tracker.get_at_risk_requirements()),
        "requirements": requirement_tracker.get_at_risk_requirements()
    }

@app.get("/tracker/deadlines")
async def get_upcoming_deadlines(days: int = 7):
    return {
        "days_lookahead": days,
        "deadlines": requirement_tracker.get_upcoming_deadlines(days)
    }

@app.get("/tracker/completed")
async def get_completed_requirements(limit: int = 10):
    return {
        "completed_count": len(requirement_tracker.completed_requirements),
        "requirements": requirement_tracker.get_completed_requirements(limit)
    }

@app.get("/tracker/summary")
async def get_tracker_summary():
    return requirement_tracker.get_summary_stats()

@app.post("/tracker/update/{requirement_id}")
async def update_requirement_progress(requirement_id: str, current_value: float):
    try:
        updated = requirement_tracker.update_progress(requirement_id, current_value)
        return {
            "success": True,
            "requirement": updated.to_dict(),
            "message": "Progress updated successfully"
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.get("/tracker/payout-eta/{bonus_id}")
async def get_payout_eta(bonus_id: int):
    return requirement_tracker.calculate_bonus_payout_eta(bonus_id)

@app.post("/tracker/check-closure")
async def check_account_closure(bank_name: str, account_age_days: int):
    return requirement_tracker.check_account_closure_restrictions(bank_name, account_age_days)

@app.post("/tracker/add-requirement")
async def add_requirement(request: AddRequirementRequest):
    new_req = BonusRequirement(
        requirement_id=str(uuid4())[:8],
        bonus_id=request.bonus_id,
        bank_name=request.bank_name,
        bonus_amount=request.bonus_amount,
        requirement_type=RequirementType(request.requirement_type),
        description=request.description,
        target_value=request.target_value,
        current_value=0,
        deadline=datetime.now() + timedelta(days=request.deadline_days),
        status=RequirementStatus.PENDING
    )
    
    added = requirement_tracker.add_requirement(new_req)
    return {
        "success": True,
        "requirement": added.to_dict(),
        "message": "Requirement added successfully"
    }

# -------------------------
# NOTIFICATION ENDPOINTS (Phase 3)
# -------------------------
@app.post("/notifications/check-alerts")
async def check_alerts():
    requirements = requirement_tracker.get_all_active_requirements()
    alerts = notification_service.check_and_send_alerts(requirements)
    return {
        "alerts_sent": len(alerts),
        "alerts": alerts
    }

@app.get("/notifications/daily-summary")
async def get_daily_summary(user_id: str = "default_user"):
    requirements = requirement_tracker.get_all_active_requirements()
    return notification_service.generate_daily_summary(user_id, requirements)

@app.get("/notifications/push-reminder")
async def get_push_reminder():
    requirements = requirement_tracker.get_all_active_requirements()
    return {
        "reminder": notification_service.get_reminder_push(requirements)
    }

@app.get("/notifications/history")
async def get_notification_history(limit: int = 20):
    return {
        "history": notification_service.get_notification_history(limit)
    }

# -------------------------
# UTILITY ENDPOINTS
# -------------------------
@app.get("/model-info")
def model_info():
    if pipeline is None:
        return {"error": "Model not loaded"}
    
    model = pipeline.named_steps["model"]
    preprocessor = pipeline.named_steps["preprocessor"]
    
    return {
        "model_type": type(model).__name__,
        "is_loaded": True,
        "pipeline_steps": [step[0] for step in pipeline.steps],
        "features_count": preprocessor.get_feature_names_out().shape[0] if hasattr(preprocessor, "get_feature_names_out") else "Unknown"
    }

@app.get("/version")
def get_version():
    return {
        "version": "4.0.0",
        "release_date": "2026-05-17",
        "features": [
            "churn_prediction", 
            "bonus_discovery", 
            "financial_optimization", 
            "shap_explainability",
            "ai_churning_assistant",
            "opportunity_sequencing",
            "automated_requirement_tracking",
            "notification_service",
            "authentication"
        ],
        "status": "stable"
    }
# ============================================
# PHASE 5: PLAID INTEGRATION ENDPOINTS
# ============================================

@app.post("/plaid/create-link-token")
async def create_link_token(authorization: str = Header(None)):
    """Create a link token for Plaid Link integration"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Please login first")
    
    token = authorization.replace("Bearer ", "")
    auth_result = db.get_current_user(token)
    
    if not auth_result.get("success"):
        raise HTTPException(status_code=401, detail="Invalid session")
    
    result = plaid_client.create_link_token(auth_result["user"].id)
    
    if result.get("success"):
        return {"success": True, "link_token": result["link_token"]}
    else:
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to create link token"))


@app.post("/plaid/exchange-token")
async def exchange_public_token(
    public_token: str,
    institution_name: str = None,
    authorization: str = Header(None)
):
    """Exchange public token for access token after bank connection"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Please login first")
    
    token = authorization.replace("Bearer ", "")
    auth_result = db.get_current_user(token)
    
    if not auth_result.get("success"):
        raise HTTPException(status_code=401, detail="Invalid session")
    
    # Exchange token
    result = plaid_client.exchange_public_token(public_token)
    
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    
    # Save to database
    db.save_plaid_item(
        auth_result["user"].id,
        result["access_token"],
        result["item_id"],
        institution_name
    )
    
    # Get initial accounts
    accounts_result = plaid_client.get_accounts(result["access_token"])
    
    return {
        "success": True,
        "item_id": result["item_id"],
        "accounts": accounts_result.get("accounts", []) if accounts_result.get("success") else [],
        "message": "Bank account connected successfully!"
    }


@app.get("/plaid/accounts")
async def get_linked_accounts(authorization: str = Header(None)):
    """Get all linked bank accounts"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Please login first")
    
    token = authorization.replace("Bearer ", "")
    auth_result = db.get_current_user(token)
    
    if not auth_result.get("success"):
        raise HTTPException(status_code=401, detail="Invalid session")
    
    plaid_items = db.get_plaid_items(auth_result["user"].id)
    all_accounts = []
    
    for item in plaid_items:
        accounts_result = plaid_client.get_accounts(item["access_token"])
        if accounts_result.get("success"):
            for account in accounts_result["accounts"]:
                account["institution_name"] = item.get("institution_name")
            all_accounts.extend(accounts_result["accounts"])
    
    return {"success": True, "accounts": all_accounts}


@app.post("/plaid/sync-transactions")
async def sync_transactions(authorization: str = Header(None)):
    """Sync transactions from linked banks and update requirement progress"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Please login first")
    
    token = authorization.replace("Bearer ", "")
    auth_result = db.get_current_user(token)
    
    if not auth_result.get("success"):
        raise HTTPException(status_code=401, detail="Invalid session")
    
    plaid_items = db.get_plaid_items(auth_result["user"].id)
    all_transactions = []
    sync_results = []
    
    for item in plaid_items:
        # Get saved cursor
        cursor = db.get_transaction_cursor(item["item_id"])
        
        sync_result = plaid_client.sync_transactions(item["access_token"], cursor)
        
        if sync_result.get("success"):
            all_transactions.extend(sync_result["transactions"])
            
            # Save new cursor
            if sync_result.get("next_cursor"):
                db.save_transaction_sync_cursor(item["item_id"], sync_result["next_cursor"])
            
            sync_results.append({
                "item_id": item["item_id"],
                "institution": item.get("institution_name"),
                "new_transactions": len(sync_result["transactions"])
            })
    
    return {
        "success": True,
        "total_transactions_synced": len(all_transactions),
        "sync_results": sync_results,
        "message": f"Synced {len(all_transactions)} new transactions"
    }


@app.get("/plaid/balance")
async def get_balance(authorization: str = Header(None)):
    """Get real-time balance from linked banks"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Please login first")
    
    token = authorization.replace("Bearer ", "")
    auth_result = db.get_current_user(token)
    
    if not auth_result.get("success"):
        raise HTTPException(status_code=401, detail="Invalid session")
    
    plaid_items = db.get_plaid_items(auth_result["user"].id)
    all_balances = []
    
    for item in plaid_items:
        balance_result = plaid_client.get_real_time_balance(item["access_token"])
        if balance_result.get("success"):
            all_balances.append({
                "institution": item.get("institution_name"),
                "balances": balance_result.get("balances", {})
            })
    
    return {"success": True, "balances": all_balances}


@app.delete("/plaid/disconnect/{item_id}")
async def disconnect_bank(item_id: str, authorization: str = Header(None)):
    """Disconnect a linked bank account"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Please login first")
    
    token = authorization.replace("Bearer ", "")
    auth_result = db.get_current_user(token)
    
    if not auth_result.get("success"):
        raise HTTPException(status_code=401, detail="Invalid session")
    
    result = db.delete_plaid_item(auth_result["user"].id, item_id)
    
    if result.get("success"):
        return {"success": True, "message": "Bank account disconnected successfully"}
    else:
        raise HTTPException(status_code=400, detail="Failed to disconnect")


@app.get("/plaid/sandbox-info")
async def get_sandbox_info():
    """Get Sandbox test credentials info (for development)"""
    return {
        "mode": "sandbox",
        "test_credentials": SANDBOX_TEST_CREDENTIALS,
        "instructions": "Use these credentials in the Plaid Link modal to test without real bank accounts"
    }
# -------------------------
# RUNNER
# -------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=True)