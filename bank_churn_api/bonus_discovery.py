"""
Bank Bonus Discovery Engine
Integrates with your existing churn prediction system
"""

import json
import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime
from dataclasses import dataclass
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class UserProfile:
    """User financial profile for bonus matching"""
    credit_score: int
    annual_income: float
    state: str
    existing_banks: List[str]
    recent_inquiries: int
    business_owner: bool
    monthly_dd_amount: float
    risk_tolerance: str  # Low, Medium, High
    
class BonusDiscoveryEngine:
    def __init__(self, bonus_db_path: str = "sample_bonuses.json"):
        """Initialize with bonus database"""
        with open(bonus_db_path, 'r') as f:
            data = json.load(f)
            self.bonuses = data['bank_bonuses']
        
        logger.info(f"Loaded {len(self.bonuses)} bank bonuses")
    
    def filter_bonuses(self, filters: Dict) -> List[Dict]:
        """Filter bonuses based on criteria"""
        filtered = self.bonuses.copy()
        
        # Apply filters
        if filters.get('min_bonus'):
            filtered = [b for b in filtered if b['bonus_amount'] >= filters['min_bonus']]
        
        if filters.get('max_effort'):
            effort_map = {"Low": 3, "Medium": 6, "High": 9}
            filtered = [b for b in filtered if b['difficulty_score'] <= effort_map[filters['max_effort']]]
        
        if filters.get('bonus_type'):
            filtered = [b for b in filtered if b['bonus_type'] == filters['bonus_type']]
        
        if filters.get('max_risk'):
            risk_order = {"Low": 1, "Medium": 2, "High": 3}
            filtered = [b for b in filtered if risk_order[b['risk_level']] <= risk_order[filters['max_risk']]]
        
        if filters.get('state'):
            filtered = [b for b in filtered if filters['state'] in b['state_eligibility'] or "All" in b['state_eligibility']]
        
        return filtered
    
    def sort_bonuses(self, bonuses: List[Dict], sort_by: str) -> List[Dict]:
        """Sort bonuses by different criteria"""
        if sort_by == "highest_roi":
            return sorted(bonuses, key=lambda x: x['roi_percent'], reverse=True)
        elif sort_by == "fastest_payout":
            return sorted(bonuses, key=lambda x: x['time_to_payout_days'])
        elif sort_by == "lowest_effort":
            return sorted(bonuses, key=lambda x: x['difficulty_score'])
        elif sort_by == "beginner_friendly":
            return sorted(bonuses, key=lambda x: (x['risk_level'] == "Low", x['difficulty_score']))
        elif sort_by == "best_value":
            return sorted(bonuses, key=lambda x: x['bonus_amount'] / x['min_deposit'] if x['min_deposit'] > 0 else x['bonus_amount'], reverse=True)
        else:
            return bonuses
    
    def match_user_to_bonuses(self, user_profile: UserProfile) -> Dict:
        """Match user with best bonuses based on their profile"""
        matched = []
        
        for bonus in self.bonuses:
            score = 0
            reasons = []
            
            # Credit score check
            if user_profile.credit_score >= 700:
                if not bonus['hard_pull']:
                    score += 20
                    reasons.append("Excellent credit - qualifies for soft pull offers")
            elif user_profile.credit_score >= 650:
                if bonus['risk_level'] != "High":
                    score += 10
                    reasons.append("Good credit - eligible for most offers")
            
            # Income/Deposit matching
            if user_profile.monthly_dd_amount >= bonus['direct_deposit_amount']:
                score += 25
                reasons.append(f"Monthly DD matches ${bonus['direct_deposit_amount']} requirement")
            
            # Risk matching
            if user_profile.risk_tolerance == "High" and bonus['risk_level'] == "High":
                score += 15
                reasons.append("High risk tolerance - can pursue premium offers")
            elif user_profile.risk_tolerance == "Low" and bonus['risk_level'] == "Low":
                score += 20
                reasons.append("Low risk offer matches your preference")
            
            # Business owner matching
            if user_profile.business_owner and bonus['business_personal'] == "business":
                score += 30
                reasons.append("Business owner - eligible for business bonuses")
            elif not user_profile.business_owner and bonus['business_personal'] == "personal":
                score += 10
            
            # State eligibility
            if user_profile.state in bonus['state_eligibility'] or "All" in bonus['state_eligibility']:
                score += 15
                reasons.append("Available in your state")
            
            # Recent inquiries penalty
            if user_profile.recent_inquiries >= 3 and bonus['hard_pull']:
                score -= 20
                reasons.append("Warning: Hard pull may affect credit score")
            
            matched.append({
                "bonus": bonus,
                "match_score": score,
                "reasons": reasons,
                "is_recommended": score >= 50
            })
        
        # Sort by match score
        matched = sorted(matched, key=lambda x: x['match_score'], reverse=True)
        
        return {
            "top_recommendations": matched[:5],
            "all_matches": matched,
            "user_profile_summary": {
                "credit_tier": "Excellent" if user_profile.credit_score >= 700 else "Good" if user_profile.credit_score >= 650 else "Fair",
                "estimated_earning_potential": sum([m['bonus']['bonus_amount'] for m in matched[:3]]),
                "recommended_strategy": self._generate_strategy(matched[:3])
            }
        }
    
    def _generate_strategy(self, top_bonuses: List) -> str:
        """Generate personalized strategy based on top bonuses"""
        if not top_bonuses:
            return "Focus on improving credit score and increasing direct deposit"
        
        strategy = "Priority Order:\n"
        for i, match in enumerate(top_bonuses, 1):
            bonus = match['bonus']
            strategy += f"{i}. {bonus['bank_name']} - ${bonus['bonus_amount']} (Effort: {bonus['effort_level']})\n"
        
        strategy += f"\nExpected Return: ${sum(m['bonus']['bonus_amount'] for m in top_bonuses)}"
        strategy += f"\nTotal Time Investment: {sum(m['bonus']['time_to_payout_days'] for m in top_bonuses)} days"
        
        return strategy
    
    def calculate_roi_sequence(self, bonuses: List[Dict], available_capital: float) -> Dict:
        """Calculate optimal sequence of bonuses based on available capital"""
        # Sort by ROI
        sorted_by_roi = sorted(bonuses, key=lambda x: x['roi_percent'], reverse=True)
        
        sequence = []
        remaining_capital = available_capital
        total_profit = 0
        
        for bonus in sorted_by_roi:
            if bonus['min_deposit'] <= remaining_capital:
                sequence.append(bonus)
                remaining_capital -= bonus['min_deposit']
                total_profit += bonus['bonus_amount']
        
        return {
            "recommended_sequence": sequence,
            "total_capital_needed": sum(b['min_deposit'] for b in sequence),
            "total_profit": total_profit,
            "roi_percentage": (total_profit / sum(b['min_deposit'] for b in sequence)) * 100 if sequence else 0,
            "time_to_complete_days": sum(b['time_to_payout_days'] for b in sequence)
        }

# Initialize global engine
bonus_engine = BonusDiscoveryEngine()