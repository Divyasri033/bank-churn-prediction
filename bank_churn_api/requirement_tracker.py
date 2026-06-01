"""
Automated Requirement Tracking System
Phase 3: Tracks deposit deadlines, spending thresholds, direct deposit rules, etc.
"""

import json
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from enum import Enum
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RequirementStatus(Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    AT_RISK = "at_risk"


class RequirementType(Enum):
    DEPOSIT_DEADLINE = "deposit_deadline"
    SPENDING_THRESHOLD = "spending_threshold"
    DIRECT_DEPOSIT_RULE = "direct_deposit_rule"
    DEBIT_TRANSACTION_COUNT = "debit_transaction_count"
    BILL_PAY_REQUIREMENT = "bill_pay_requirement"
    MINIMUM_BALANCE = "minimum_balance"
    BONUS_PAYOUT_ETA = "bonus_payout_eta"
    ACCOUNT_CLOSURE_RESTRICTION = "account_closure_restriction"


@dataclass
class BonusRequirement:
    """Individual requirement for a bank bonus"""
    requirement_id: str
    bonus_id: int
    bank_name: str
    bonus_amount: float
    requirement_type: RequirementType
    description: str
    target_value: float
    current_value: float = 0
    deadline: Optional[datetime] = None
    status: RequirementStatus = RequirementStatus.PENDING
    progress_percentage: float = 0
    created_at: datetime = None
    completed_at: Optional[datetime] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()
        self.update_progress()
    
    def update_progress(self):
        """Update progress percentage based on current/target"""
        if self.target_value > 0:
            self.progress_percentage = min(100, (self.current_value / self.target_value) * 100)
            if self.progress_percentage >= 100:
                self.status = RequirementStatus.COMPLETED
                self.completed_at = datetime.now()
            elif self.progress_percentage >= 75:
                self.status = RequirementStatus.IN_PROGRESS
            elif self.progress_percentage >= 50:
                self.status = RequirementStatus.IN_PROGRESS
            else:
                self.status = RequirementStatus.PENDING
        
        # Check deadline risk
        if self.deadline and self.status != RequirementStatus.COMPLETED:
            days_left = (self.deadline - datetime.now()).days
            if days_left <= 3 and self.progress_percentage < 80:
                self.status = RequirementStatus.AT_RISK
    
    def to_dict(self):
        """Convert to dictionary for JSON response"""
        return {
            "requirement_id": self.requirement_id,
            "bonus_id": self.bonus_id,
            "bank_name": self.bank_name,
            "bonus_amount": self.bonus_amount,
            "requirement_type": self.requirement_type.value,
            "description": self.description,
            "target_value": self.target_value,
            "current_value": self.current_value,
            "progress_percentage": round(self.progress_percentage, 1),
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "days_left": (self.deadline - datetime.now()).days if self.deadline else None,
            "status": self.status.value,
            "is_at_risk": self.status == RequirementStatus.AT_RISK,
            "is_completed": self.status == RequirementStatus.COMPLETED
        }


class RequirementTracker:
    """Main tracker for all bonus requirements"""
    
    def __init__(self):
        self.active_requirements: Dict[str, BonusRequirement] = {}
        self.completed_requirements: List[BonusRequirement] = []
        self._load_sample_data()
    
    def _load_sample_data(self):
        """Load sample requirements for demonstration"""
        now = datetime.now()
        
        sample_requirements = [
            BonusRequirement(
                requirement_id="REQ001",
                bonus_id=1,
                bank_name="Chase",
                bonus_amount=300,
                requirement_type=RequirementType.DIRECT_DEPOSIT_RULE,
                description="Set up direct deposit of $500",
                target_value=500,
                current_value=0,
                deadline=now + timedelta(days=25),
                status=RequirementStatus.PENDING
            ),
            BonusRequirement(
                requirement_id="REQ002",
                bonus_id=1,
                bank_name="Chase",
                bonus_amount=300,
                requirement_type=RequirementType.DEPOSIT_DEADLINE,
                description="Initial deposit of $500 within 30 days",
                target_value=500,
                current_value=500,
                deadline=now + timedelta(days=5),
                status=RequirementStatus.COMPLETED
            ),
            BonusRequirement(
                requirement_id="REQ003",
                bonus_id=4,
                bank_name="Wells Fargo",
                bonus_amount=400,
                requirement_type=RequirementType.DEBIT_TRANSACTION_COUNT,
                description="Make 10 debit card purchases",
                target_value=10,
                current_value=4,
                deadline=now + timedelta(days=15),
                status=RequirementStatus.IN_PROGRESS
            ),
            BonusRequirement(
                requirement_id="REQ004",
                bonus_id=4,
                bank_name="Wells Fargo",
                bonus_amount=400,
                requirement_type=RequirementType.MINIMUM_BALANCE,
                description="Maintain $1,000 minimum balance",
                target_value=1000,
                current_value=1200,
                deadline=now + timedelta(days=45),
                status=RequirementStatus.IN_PROGRESS
            ),
            BonusRequirement(
                requirement_id="REQ005",
                bonus_id=2,
                bank_name="Citi",
                bonus_amount=500,
                requirement_type=RequirementType.DIRECT_DEPOSIT_RULE,
                description="$1,500 direct deposit for 2 months",
                target_value=1500,
                current_value=1500,
                deadline=now + timedelta(days=50),
                status=RequirementStatus.COMPLETED
            ),
            BonusRequirement(
                requirement_id="REQ006",
                bonus_id=3,
                bank_name="Capital One",
                bonus_amount=250,
                requirement_type=RequirementType.MINIMUM_BALANCE,
                description="Maintain $10,000 balance for 90 days",
                target_value=10000,
                current_value=7500,
                deadline=now + timedelta(days=60),
                status=RequirementStatus.IN_PROGRESS
            ),
            BonusRequirement(
                requirement_id="REQ007",
                bonus_id=5,
                bank_name="American Express",
                bonus_amount=800,
                requirement_type=RequirementType.BILL_PAY_REQUIREMENT,
                description="Set up 2 bill payments",
                target_value=2,
                current_value=0,
                deadline=now + timedelta(days=10),
                status=RequirementStatus.AT_RISK
            ),
            BonusRequirement(
                requirement_id="REQ008",
                bonus_id=7,
                bank_name="HSBC",
                bonus_amount=750,
                requirement_type=RequirementType.DIRECT_DEPOSIT_RULE,
                description="$5,000 direct deposit for 3 months",
                target_value=5000,
                current_value=2000,
                deadline=now + timedelta(days=20),
                status=RequirementStatus.AT_RISK
            )
        ]
        
        for req in sample_requirements:
            req.update_progress()
            self.active_requirements[req.requirement_id] = req
    
    def add_requirement(self, requirement: BonusRequirement) -> BonusRequirement:
        """Add a new requirement to track"""
        self.active_requirements[requirement.requirement_id] = requirement
        logger.info(f"Added requirement: {requirement.requirement_id} for {requirement.bank_name}")
        return requirement
    
    def update_progress(self, requirement_id: str, current_value: float) -> BonusRequirement:
        """Update progress for a requirement"""
        if requirement_id in self.active_requirements:
            req = self.active_requirements[requirement_id]
            req.current_value = current_value
            req.update_progress()
            
            # Move to completed if done
            if req.status == RequirementStatus.COMPLETED:
                self.completed_requirements.append(req)
                del self.active_requirements[requirement_id]
                logger.info(f"Requirement {requirement_id} completed!")
            
            return req
        raise ValueError(f"Requirement {requirement_id} not found")
    
    def get_all_active_requirements(self) -> List[Dict]:
        """Get all active requirements"""
        return [req.to_dict() for req in self.active_requirements.values()]
    
    def get_requirements_by_bank(self, bank_name: str) -> List[Dict]:
        """Get requirements for a specific bank"""
        return [
            req.to_dict() for req in self.active_requirements.values() 
            if req.bank_name.lower() == bank_name.lower()
        ]
    
    def get_at_risk_requirements(self) -> List[Dict]:
        """Get requirements that are at risk of missing deadline"""
        return [
            req.to_dict() for req in self.active_requirements.values() 
            if req.status == RequirementStatus.AT_RISK
        ]
    
    def get_upcoming_deadlines(self, days: int = 7) -> List[Dict]:
        """Get requirements with deadlines in next N days"""
        now = datetime.now()
        cutoff = now + timedelta(days=days)
        return [
            req.to_dict() for req in self.active_requirements.values()
            if req.deadline and now <= req.deadline <= cutoff
        ]
    
    def get_completed_requirements(self, limit: int = 10) -> List[Dict]:
        """Get recently completed requirements"""
        return [req.to_dict() for req in self.completed_requirements[-limit:]]
    
    def get_summary_stats(self) -> Dict:
        """Get summary statistics of all requirements"""
        active = len(self.active_requirements)
        completed = len(self.completed_requirements)
        at_risk = len(self.get_at_risk_requirements())
        upcoming = len(self.get_upcoming_deadlines(7))
        
        total_bonus_pending = sum(
            req.bonus_amount for req in self.active_requirements.values()
            if req.status != RequirementStatus.COMPLETED
        )
        
        total_bonus_earned = sum(
            req.bonus_amount for req in self.completed_requirements
        )
        
        avg_progress = 0
        if active > 0:
            avg_progress = sum(req.progress_percentage for req in self.active_requirements.values()) / active
        
        return {
            "active_requirements": active,
            "completed_requirements": completed,
            "at_risk_requirements": at_risk,
            "upcoming_deadlines_7days": upcoming,
            "total_bonus_pending": round(total_bonus_pending, 2),
            "total_bonus_earned": round(total_bonus_earned, 2),
            "average_progress_percentage": round(avg_progress, 1),
            "overall_success_rate": round((completed / (active + completed)) * 100, 1) if (active + completed) > 0 else 0
        }
    
    def calculate_bonus_payout_eta(self, bonus_id: int) -> Dict:
        """Calculate estimated payout date for a bonus"""
        requirements = [req for req in self.active_requirements.values() if req.bonus_id == bonus_id]
        
        if not requirements:
            return {"error": "Bonus not found"}
        
        # Find the furthest deadline
        max_deadline = max((req.deadline for req in requirements if req.deadline), default=None)
        
        if max_deadline:
            # Payout is typically 30-45 days after meeting requirements
            payout_date = max_deadline + timedelta(days=45)
            days_remaining = (payout_date - datetime.now()).days
            
            return {
                "bonus_id": bonus_id,
                "bank_name": requirements[0].bank_name,
                "bonus_amount": requirements[0].bonus_amount,
                "estimated_payout_date": payout_date.strftime("%Y-%m-%d"),
                "days_until_payout": days_remaining,
                "confidence": "Medium" if days_remaining > 0 else "Low",
                "requirements_met": all(req.status == RequirementStatus.COMPLETED for req in requirements),
                "next_milestone": self._get_next_milestone(requirements)
            }
        
        return {"error": "No deadline information available"}
    
    def _get_next_milestone(self, requirements: List[BonusRequirement]) -> str:
        """Get the next upcoming milestone"""
        upcoming = [req for req in requirements if req.status != RequirementStatus.COMPLETED]
        if not upcoming:
            return "All requirements completed - awaiting payout"
        
        next_req = min(upcoming, key=lambda x: x.deadline if x.deadline else datetime.max)
        return f"Complete {next_req.description} by {next_req.deadline.strftime('%Y-%m-%d') if next_req.deadline else 'deadline'}"
    
    def check_account_closure_restrictions(self, bank_name: str, account_age_days: int) -> Dict:
        """Check if account can be closed without penalty"""
        # Common bank closure rules
        closure_rules = {
            "Chase": {"min_days": 180, "penalty": "$25 fee if closed within 180 days"},
            "Citi": {"min_days": 180, "penalty": "Bonus forfeiture"},
            "Wells Fargo": {"min_days": 90, "penalty": "No penalty after 90 days"},
            "Capital One": {"min_days": 0, "penalty": "No penalty"},
            "Discover": {"min_days": 0, "penalty": "No penalty"},
            "HSBC": {"min_days": 180, "penalty": "$50 early closure fee"},
            "American Express": {"min_days": 365, "penalty": "Bonus clawback"}
        }
        
        rule = closure_rules.get(bank_name, {"min_days": 90, "penalty": "Check terms"})
        can_close = account_age_days >= rule["min_days"]
        
        return {
            "bank_name": bank_name,
            "account_age_days": account_age_days,
            "minimum_required_days": rule["min_days"],
            "can_close_safely": can_close,
            "penalty_if_closed_early": rule["penalty"],
            "recommendation": "Safe to close" if can_close else f"Wait {rule['min_days'] - account_age_days} more days",
            "days_remaining": max(0, rule["min_days"] - account_age_days)
        }


# Initialize global tracker
requirement_tracker = RequirementTracker()