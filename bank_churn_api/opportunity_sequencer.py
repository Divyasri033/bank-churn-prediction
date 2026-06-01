"""
Opportunity Sequencer - Creates 30/60/90 day optimization plans
Phase 2: Sequences bank bonuses for maximum ROI
"""

from datetime import datetime, timedelta
from typing import Dict, List
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class OpportunitySequencer:
    """Creates personalized opportunity sequences"""
    
    def __init__(self):
        self.bonus_database = self._load_bonus_database()
    
    def _load_bonus_database(self):
        """Load available bonuses"""
        return [
            {"bank": "Chase", "bonus": 300, "difficulty": 3, "time_days": 90, "type": "checking"},
            {"bank": "Capital One", "bonus": 250, "difficulty": 2, "time_days": 120, "type": "savings"},
            {"bank": "Wells Fargo", "bonus": 400, "difficulty": 5, "time_days": 45, "type": "checking"},
            {"bank": "Discover", "bonus": 200, "difficulty": 1, "time_days": 30, "type": "savings"},
            {"bank": "Citi", "bonus": 500, "difficulty": 6, "time_days": 60, "type": "checking"},
            {"bank": "PNC", "bonus": 350, "difficulty": 4, "time_days": 60, "type": "checking"},
            {"bank": "HSBC", "bonus": 750, "difficulty": 7, "time_days": 120, "type": "checking"},
            {"bank": "American Express", "bonus": 800, "difficulty": 8, "time_days": 90, "type": "business"}
        ]
    
    def create_30_day_plan(self, user_profile: Dict) -> Dict:
        """Create 30-day optimization plan"""
        plan = {
            "timeframe": "30 Days",
            "start_date": datetime.now().strftime("%Y-%m-%d"),
            "end_date": (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d"),
            "actions": [],
            "total_expected_roi": 0,
            "effort_level": "Low",
            "success_tips": [
                "Set up calendar reminders",
                "Track requirements weekly",
                "Keep minimum balances"
            ]
        }
        
        # Easy bonuses for 30-day plan
        easy_bonuses = [b for b in self.bonus_database if b["difficulty"] <= 3]
        
        for bonus in easy_bonuses[:2]:
            plan["actions"].append({
                "week": f"Week {len(plan['actions']) * 2 + 1}-{len(plan['actions']) * 2 + 2}",
                "action": f"Apply for {bonus['bank']} ${bonus['bonus']} bonus",
                "steps": [
                    f"Open {bonus['bank']} account online",
                    f"Meet the {bonus['type']} account requirements",
                    "Track progress in dashboard"
                ],
                "expected_return": bonus["bonus"]
            })
            plan["total_expected_roi"] += bonus["bonus"]
        
        return plan
    
    def create_90_day_plan(self, user_profile: Dict) -> Dict:
        """Create 90-day optimization plan"""
        plan = {
            "timeframe": "90 Days",
            "start_date": datetime.now().strftime("%Y-%m-%d"),
            "end_date": (datetime.now() + timedelta(days=90)).strftime("%Y-%m-%d"),
            "phases": [],
            "total_expected_roi": 0,
            "strategy": "Balanced approach - mix of easy and medium bonuses"
        }
        
        # Phase 1: Days 1-30
        phase1 = {
            "name": "Foundation Phase",
            "days": "1-30",
            "actions": [
                {"bank": "Discover", "bonus": 200, "effort": "Low"},
                {"bank": "Capital One", "bonus": 250, "effort": "Low"}
            ],
            "expected_roi": 450
        }
        
        # Phase 2: Days 31-60
        phase2 = {
            "name": "Growth Phase",
            "days": "31-60",
            "actions": [
                {"bank": "Chase", "bonus": 300, "effort": "Medium"},
                {"bank": "PNC", "bonus": 350, "effort": "Medium"}
            ],
            "expected_roi": 650
        }
        
        # Phase 3: Days 61-90
        phase3 = {
            "name": "Optimization Phase",
            "days": "61-90",
            "actions": [
                {"bank": "Wells Fargo", "bonus": 400, "effort": "Medium"},
                {"bank": "Citi", "bonus": 500, "effort": "Medium-High"}
            ],
            "expected_roi": 900
        }
        
        plan["phases"] = [phase1, phase2, phase3]
        plan["total_expected_roi"] = 450 + 650 + 900
        
        return plan
    
    def create_1_year_plan(self, user_profile: Dict) -> Dict:
        """Create 1-year optimization plan including brokerages"""
        plan = {
            "timeframe": "1 Year",
            "start_date": datetime.now().strftime("%Y-%m-%d"),
            "end_date": (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d"),
            "quarters": [],
            "total_expected_roi": 0,
            "includes_brokerage": True
        }
        
        # Q1: Checking bonuses
        q1 = {
            "quarter": "Q1 (Months 1-3)",
            "focus": "Low-effort checking bonuses",
            "bonuses": [
                {"bank": "Discover", "bonus": 200},
                {"bank": "Capital One", "bonus": 250},
                {"bank": "Chase", "bonus": 300}
            ],
            "expected_roi": 750
        }
        
        # Q2: Savings bonuses
        q2 = {
            "quarter": "Q2 (Months 4-6)",
            "focus": "High-yield savings accounts",
            "bonuses": [
                {"bank": "Marcus", "bonus": 100},
                {"bank": "Ally", "bonus": 150},
                {"bank": "SoFi", "bonus": 250}
            ],
            "expected_roi": 500
        }
        
        # Q3: Brokerage bonuses
        q3 = {
            "quarter": "Q3 (Months 7-9)",
            "focus": "Brokerage account bonuses",
            "bonuses": [
                {"platform": "Webull", "bonus": "Free stocks", "value": 100},
                {"platform": "Moomoo", "bonus": "5 free stocks", "value": 200},
                {"platform": "Robinhood", "bonus": "1% match", "value": 150}
            ],
            "expected_roi": 450
        }
        
        # Q4: Premium bonuses
        q4 = {
            "quarter": "Q4 (Months 10-12)",
            "focus": "Premium bank bonuses",
            "bonuses": [
                {"bank": "Citi", "bonus": 500},
                {"bank": "HSBC", "bonus": 750},
                {"bank": "American Express", "bonus": 800}
            ],
            "expected_roi": 2050
        }
        
        plan["quarters"] = [q1, q2, q3, q4]
        plan["total_expected_roi"] = 750 + 500 + 450 + 2050
        
        return plan
    
    def sequence_opportunities(self, user_profile: Dict, time_horizon_days: int = 90) -> List[Dict]:
        """Main sequencing function"""
        if time_horizon_days <= 30:
            plan = self.create_30_day_plan(user_profile)
            return plan.get("actions", [])
        elif time_horizon_days <= 90:
            plan = self.create_90_day_plan(user_profile)
            return plan.get("phases", [])
        else:
            plan = self.create_1_year_plan(user_profile)
            return plan.get("quarters", [])
    
    def calculate_roi_projection(self, plan: Dict) -> Dict:
        """Calculate projected ROI for the plan"""
        return {
            "total_investment": 5000,
            "expected_return": plan.get("total_expected_roi", 0),
            "roi_percentage": (plan.get("total_expected_roi", 0) / 5000) * 100 if plan.get("total_expected_roi") else 0,
            "time_horizon": plan.get("timeframe", "90 Days"),
            "risk_adjusted_return": "Medium"
        }


# Initialize sequencer
opportunity_sequencer = OpportunitySequencer()