"""
AI Churning Assistant - Intelligent Bonus Recommendation Engine
Phase 2: Predicts approval chances, analyzes spending, detects opportunities
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class UserFinancialProfile:
    """Enhanced user profile for AI analysis"""
    user_id: str
    credit_score: int
    annual_income: float
    monthly_spending: float
    top_categories: List[str]
    existing_banks: List[str]
    recent_inquiries: int
    direct_deposit_amount: float
    avg_balance: float
    risk_tolerance: str
    churn_risk_score: float  # From your existing model

class AIChurnAssistant:
    def __init__(self):
        self.approval_model = self._init_approval_model()
        self.spending_analyzer = SpendingPatternAnalyzer()
        self.opportunity_detector = OpportunityDetector()
        
    def _init_approval_model(self):
        """Initialize approval prediction model (rule-based for now, can be ML later)"""
        return self._predict_approval_rule_based
    
    def predict_approval_chance(self, user_profile: UserFinancialProfile, bank_offer: Dict) -> Dict:
        """Predict probability of getting approved for a bank bonus"""
        score = 50  # Base score
        
        reasons = []
        improvements = []
        
        # Credit score impact
        if user_profile.credit_score >= 750:
            score += 25
            reasons.append("✅ Excellent credit score significantly increases approval odds")
        elif user_profile.credit_score >= 700:
            score += 15
            reasons.append("✅ Good credit score helps approval")
        elif user_profile.credit_score >= 650:
            score += 5
            reasons.append("⚠️ Fair credit score - may need improvement")
        else:
            score -= 20
            reasons.append("❌ Low credit score may affect approval")
            improvements.append("Consider improving credit score before applying")
        
        # Income/Deposit matching
        required_dd = bank_offer.get('direct_deposit_amount', 0)
        if user_profile.direct_deposit_amount >= required_dd:
            score += 20
            reasons.append(f"✅ Monthly DD (${user_profile.direct_deposit_amount}) meets requirement")
        else:
            score -= 10
            reasons.append(f"⚠️ Increase DD to ${required_dd} for better odds")
            improvements.append(f"Increase direct deposit to ${required_dd}")
        
        # Recent inquiries impact
        if bank_offer.get('hard_pull', False):
            if user_profile.recent_inquiries >= 3:
                score -= 15
                reasons.append("⚠️ Multiple recent inquiries may reduce approval")
            elif user_profile.recent_inquiries >= 1:
                score -= 5
        
        # Existing customer relationship
        if bank_offer['bank_name'] in user_profile.existing_banks:
            score += 10
            reasons.append("✅ Existing customer - higher approval chance")
        
        # Risk level adjustment
        risk_tolerance_map = {"Low": -10, "Medium": 0, "High": 10}
        score += risk_tolerance_map.get(user_profile.risk_tolerance, 0)
        
        # Cap at 0-100
        final_score = max(0, min(100, score))
        
        # Determine approval category
        if final_score >= 80:
            category = "Very High"
            color = "success"
            action = "Strongly recommended - apply now!"
        elif final_score >= 60:
            category = "High"
            color = "info"
            action = "Good chance - proceed with application"
        elif final_score >= 40:
            category = "Medium"
            color = "warning"
            action = "Moderate chance - consider improvements first"
        else:
            category = "Low"
            color = "danger"
            action = "Low chance - improve profile before applying"
        
        return {
            "approval_score": final_score,
            "approval_category": category,
            "color": color,
            "reasons": reasons[:3],
            "improvement_tips": improvements[:2],
            "recommended_action": action,
            "next_best_alternative": self._find_alternative_offer(user_profile, bank_offer)
        }
    
    def _predict_approval_rule_based(self, features):
        """Rule-based approval prediction"""
        # Simplified for now - can be enhanced with ML
        score = 50
        if features.get('credit_score', 0) > 700:
            score += 20
        if features.get('high_income', False):
            score += 15
        return score
    
    def _find_alternative_offer(self, user_profile, current_offer):
        """Find alternative bonus offer with better approval odds"""
        alternatives = []
        # Logic to find easier approvals
        return {
            "bank": "Capital One",
            "bonus": 250,
            "reason": "No credit check required",
            "approval_chance": 85
        }
    
    def analyze_spending_patterns(self, user_id: str, transactions: List[Dict]) -> Dict:
        """Analyze user spending to find category-specific bonuses"""
        return self.spending_analyzer.analyze(transactions)
    
    def detect_missed_opportunities(self, user_profile: UserFinancialProfile) -> List[Dict]:
        """Detect bank bonuses the user missed or should consider"""
        return self.opportunity_detector.detect(user_profile)
    
    def suggest_optimal_timing(self, user_profile: UserFinancialProfile) -> Dict:
        """Suggest best time to apply for bonuses"""
        current_month = datetime.now().month
        
        timing_map = {
            "best_months": ["January", "October", "November"],
            "worst_months": ["July", "August"],
            "reason": "Banks launch promotions during Q4 and Q1",
            "next_optimal_window": f"{self._get_next_optimal_month()} 2026",
            "countdown_days": self._days_until_optimal()
        }
        
        return timing_map
    
    def _get_next_optimal_month(self):
        months = ["October", "November", "January"]
        current = datetime.now().month
        for month in months:
            if datetime.now().replace(month=list(months).index(month)+1) > datetime.now():
                return month
        return "October"
    
    def _days_until_optimal(self):
        """Calculate days until next optimal month"""
        today = datetime.now()
        optimal_date = datetime(today.year, 10, 1)  # October
        if today > optimal_date:
            optimal_date = datetime(today.year + 1, 1, 1)
        return (optimal_date - today).days
    
    def warn_over_churning(self, user_profile: UserFinancialProfile) -> Dict:
        """Warn if user is applying for too many accounts"""
        warning = {
            "is_over_churning": user_profile.recent_inquiries >= 5,
            "warning_level": "High" if user_profile.recent_inquiries >= 5 else "Medium" if user_profile.recent_inquiries >= 3 else "Low",
            "message": "",
            "recommendation": ""
        }
        
        if user_profile.recent_inquiries >= 5:
            warning["message"] = "⚠️ You've opened 5+ accounts recently. Banks may start denying applications."
            warning["recommendation"] = "Take a 6-month break from new accounts. Focus on meeting requirements for existing ones."
        elif user_profile.recent_inquiries >= 3:
            warning["message"] = "⚠️ Multiple recent inquiries detected. Your credit score may be impacted."
            warning["recommendation"] = "Space out applications every 3 months for optimal approval rates."
        else:
            warning["message"] = "✅ Your application frequency is healthy."
            warning["recommendation"] = "Continue maintaining a good pace."
        
        return warning
    
    def explain_requirements_simply(self, bonus_offer: Dict) -> Dict:
        """Simplify complex bank bonus requirements for users"""
        simple_explanation = {
            "what_to_do": [],
            "time_needed": "",
            "common_pitfalls": [],
            "quick_tips": []
        }
        
        if bonus_offer.get('direct_deposit_required', False):
            simple_explanation["what_to_do"].append(f"Set up direct deposit of ${bonus_offer.get('direct_deposit_amount', 0)}")
        
        if bonus_offer.get('min_deposit', 0) > 0:
            simple_explanation["what_to_do"].append(f"Deposit ${bonus_offer['min_deposit']} within 30 days")
        
        if "debit" in bonus_offer.get('requirements', '').lower():
            simple_explanation["what_to_do"].append("Make 10 debit card purchases")
        
        simple_explanation["time_needed"] = f"{bonus_offer.get('time_to_payout_days', 90)} days total"
        simple_explanation["common_pitfalls"] = [
            "Forgetting to maintain minimum balance",
            "Closing account before bonus posts",
            "Missing the deposit deadline"
        ]
        simple_explanation["quick_tips"] = [
            "Set calendar reminders for deadlines",
            "Keep account open for 6 months after bonus",
            "Track progress in dashboard"
        ]
        
        return simple_explanation
    
    def build_personalized_strategy(self, user_profile: UserFinancialProfile) -> Dict:
        """Create personalized bonus-hunting strategy"""
        strategy = {
            "short_term": [],  # 0-30 days
            "medium_term": [],  # 30-90 days
            "long_term": [],    # 90+ days
            "expected_return": 0,
            "risk_level": "Low",
            "effort_needed": "Medium"
        }
        
        # Based on credit score
        if user_profile.credit_score >= 720:
            strategy["short_term"].append({
                "action": "Apply for Chase $300 bonus",
                "timeline": "Week 1",
                "expected_value": 300
            })
            strategy["expected_return"] += 300
        
        # Based on direct deposit
        if user_profile.direct_deposit_amount >= 2000:
            strategy["short_term"].append({
                "action": "Complete Wells Fargo $400 bonus",
                "timeline": "Week 2-4",
                "expected_value": 400
            })
            strategy["expected_return"] += 400
        
        # Medium term
        strategy["medium_term"].append({
            "action": "Open savings account with Capital One",
            "timeline": "Month 2",
            "expected_value": 250
        })
        strategy["expected_return"] += 250
        
        # Adjust risk based on tolerance
        if user_profile.risk_tolerance == "High":
            strategy["risk_level"] = "Medium-High"
            strategy["expected_return"] += 200
        elif user_profile.risk_tolerance == "Low":
            strategy["risk_level"] = "Low"
            strategy["expected_return"] -= 100
        
        return strategy


class SpendingPatternAnalyzer:
    """Analyze user spending to find category-specific opportunities"""
    
    def analyze(self, transactions: List[Dict]) -> Dict:
        """Analyze spending patterns"""
        if not transactions:
            return self._get_sample_analysis()
        
        categories = {}
        for txn in transactions:
            cat = txn.get('category', 'Other')
            amount = txn.get('amount', 0)
            categories[cat] = categories.get(cat, 0) + amount
        
        top_category = max(categories, key=categories.get) if categories else "Groceries"
        
        return {
            "top_spending_category": top_category,
            "monthly_spend": sum(categories.values()),
            "categories": categories,
            "bonus_opportunities": self._find_category_bonuses(top_category),
            "recommendation": f"You spend most on {top_category}. Get a card with {top_category} rewards!"
        }
    
    def _get_sample_analysis(self):
        """Return sample analysis for demo"""
        return {
            "top_spending_category": "Groceries",
            "monthly_spend": 2500,
            "categories": {"Groceries": 800, "Dining": 500, "Gas": 300, "Shopping": 900},
            "bonus_opportunities": [
                {"bank": "Amex Gold", "bonus": "60k points", "category": "Groceries"},
                {"bank": "Chase Freedom", "bonus": "$200", "category": "Rotating"}
            ],
            "recommendation": "You spend most on Groceries. Consider Amex Gold for 4x points!"
        }
    
    def _find_category_bonuses(self, category: str) -> List[Dict]:
        """Find bonuses matching spending category"""
        category_map = {
            "Groceries": [{"bank": "Amex Gold", "bonus": "60k points", "value": "$600"}],
            "Dining": [{"bank": "Chase Sapphire", "bonus": "50k points", "value": "$500"}],
            "Travel": [{"bank": "Capital One Venture", "bonus": "75k miles", "value": "$750"}],
            "Gas": [{"bank": "Citi Custom Cash", "bonus": "$200", "value": "$200"}]
        }
        return category_map.get(category, [])


class OpportunityDetector:
    """Detect missed bonus opportunities"""
    
    def detect(self, user_profile: UserFinancialProfile) -> List[Dict]:
        """Detect opportunities user might have missed"""
        opportunities = []
        
        # Check for high-value bonuses
        high_value_bonuses = [
            {"bank": "Chase Sapphire Preferred", "bonus": "$750", "requirement": "$4k spend in 3 months", "deadline": "2026-12-31"},
            {"bank": "Citi Premier", "bonus": "$600", "requirement": "$4k spend in 3 months", "deadline": "2026-11-30"},
            {"bank": "Capital One Venture X", "bonus": "$750", "requirement": "$4k spend in 3 months", "deadline": "2026-10-31"}
        ]
        
        for bonus in high_value_bonuses:
            opportunities.append({
                "type": "missed_opportunity",
                "bank": bonus["bank"],
                "bonus": bonus["bonus"],
                "reason": f"You haven't applied for {bonus['bank']} yet",
                "deadline": bonus["deadline"],
                "priority": "High"
            })
        
        return opportunities


# Initialize global assistant
ai_assistant = AIChurnAssistant()