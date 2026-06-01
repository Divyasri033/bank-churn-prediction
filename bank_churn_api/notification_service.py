"""
Notification Service for Requirement Reminders
Phase 3: Sends deadline alerts and progress updates
"""

from datetime import datetime, timedelta
from typing import List, Dict
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class NotificationService:
    """Handles notifications for requirement deadlines and alerts"""
    
    def __init__(self):
        self.notification_history: List[Dict] = []
    
    def check_and_send_alerts(self, requirements: List[Dict]) -> List[Dict]:
        """Check all requirements and send alerts for at-risk items"""
        alerts = []
        
        for req in requirements:
            alert = self._check_requirement_alert(req)
            if alert:
                alerts.append(alert)
                self.notification_history.append(alert)
                logger.info(f"Alert sent for {req.get('requirement_id')}: {alert['message']}")
        
        return alerts
    
    def _check_requirement_alert(self, requirement: Dict) -> Dict | None:
        """Check if a requirement needs an alert"""
        days_left = requirement.get('days_left')
        status = requirement.get('status')
        progress = requirement.get('progress_percentage', 0)
        
        if status == 'at_risk':
            return {
                "type": "URGENT",
                "requirement_id": requirement['requirement_id'],
                "bank_name": requirement['bank_name'],
                "message": f"⚠️ URGENT: {requirement['description']} is at risk! Only {days_left} days left!",
                "action_required": "Take immediate action to complete this requirement",
                "timestamp": datetime.now().isoformat(),
                "priority": "high"
            }
        
        if days_left and days_left <= 3 and progress < 80:
            return {
                "type": "DEADLINE_WARNING",
                "requirement_id": requirement['requirement_id'],
                "bank_name": requirement['bank_name'],
                "message": f"⏰ Deadline approaching: {requirement['description']} due in {days_left} days",
                "action_required": f"Complete {100-progress:.0f}% more to meet requirement",
                "timestamp": datetime.now().isoformat(),
                "priority": "medium"
            }
        
        if progress >= 100 and status == 'completed':
            return {
                "type": "COMPLETION",
                "requirement_id": requirement['requirement_id'],
                "bank_name": requirement['bank_name'],
                "message": f"✅ Completed: {requirement['description']}",
                "action_required": "Continue with next requirements",
                "timestamp": datetime.now().isoformat(),
                "priority": "low"
            }
        
        return None
    
    def generate_daily_summary(self, user_id: str, requirements: List[Dict]) -> Dict:
        """Generate a daily summary of all active requirements"""
        active = [r for r in requirements if r.get('status') not in ['completed', 'failed']]
        completed_today = [r for r in requirements if r.get('completed_at') and datetime.fromisoformat(r['completed_at']).date() == datetime.now().date()]
        at_risk = [r for r in requirements if r.get('is_at_risk', False)]
        
        return {
            "user_id": user_id,
            "date": datetime.now().strftime("%Y-%m-%d"),
            "summary": {
                "total_active": len(active),
                "completed_today": len(completed_today),
                "at_risk_count": len(at_risk),
                "upcoming_deadlines": len([r for r in active if r.get('days_left', 99) <= 7])
            },
            "at_risk_items": [{"bank": r['bank_name'], "requirement": r['description'], "days_left": r.get('days_left')} for r in at_risk],
            "completed_items": [{"bank": r['bank_name'], "requirement": r['description']} for r in completed_today],
            "next_actions": self._get_next_actions(active[:5])
        }
    
    def _get_next_actions(self, requirements: List[Dict]) -> List[str]:
        """Get prioritized next actions"""
        actions = []
        for req in requirements:
            if req.get('status') == 'at_risk':
                actions.append(f"🚨 Complete {req['bank_name']} requirement: {req['description']}")
            elif req.get('days_left', 99) <= 7:
                actions.append(f"⏰ Finish {req['bank_name']} requirement: {req['description']} ({req.get('days_left')} days left)")
            else:
                actions.append(f"📝 Work on {req['bank_name']}: {req['description']} ({req.get('progress_percentage', 0)}% complete)")
        
        return actions[:5]  # Top 5 actions
    
    def get_reminder_push(self, requirements: List[Dict]) -> str:
        """Generate a push notification friendly reminder"""
        at_risk = [r for r in requirements if r.get('is_at_risk', False)]
        
        if at_risk:
            return f"🚨 {len(at_risk)} bonus requirements at risk! Check dashboard immediately!"
        
        upcoming = [r for r in requirements if r.get('days_left', 99) <= 7]
        if upcoming:
            return f"⏰ {len(upcoming)} deadlines approaching in next 7 days. Don't miss your bonuses!"
        
        return "✅ All requirements on track. Keep up the good work!"
    
    def get_notification_history(self, limit: int = 20) -> List[Dict]:
        """Get recent notification history"""
        return self.notification_history[-limit:]


# Initialize global notification service
notification_service = NotificationService()