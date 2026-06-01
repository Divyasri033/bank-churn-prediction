"""
Financial Optimization Engine
Uses your churn prediction model to provide personalized financial advice
"""

import pandas as pd
import numpy as np
from typing import Dict, List
from datetime import datetime, timedelta

class FinancialOptimizer:
    def __init__(self, churn_model=None, scaler=None):
        """Initialize with your existing churn model"""
        self.churn_model = churn_model
        self.scaler = scaler
    
    def calculate_optimization_score(self, user_data: Dict) -> Dict:
        """Calculate overall financial optimization score (0-100)"""
        score = 0
        max_score = 100
        
        # Credit utilization (if available)
        if 'credit_score' in user_data:
            credit_score_component = min(user_data['credit_score'] / 850 * 25, 25)
            score += credit_score_component
        
        # Active member status (using your churn feature)
        if user_data.get('active_member', 0) == 1:
            score += 15
        
        # Products owned
        products = user_data.get('products_number', 1)
        if products >= 2:
            score += 10
        elif products == 1:
            score += 5
        
        # Balance optimization
        balance = user_data.get('balance', 0)
        if balance > 50000:
            score += 20
        elif balance > 25000:
            score += 15
        elif balance > 10000:
            score += 10
        else:
            score += 5
        
        # Tenure (loyalty)
        tenure = user_data.get('tenure', 0)
        if tenure >= 5:
            score += 15
        elif tenure >= 3:
            score += 10
        else:
            score += 5
        
        # Credit card holder
        if user_data.get('credit_card', 0) == 1:
            score += 10
        
        return {
            "optimization_score": round(score, 1),
            "score_components": {
                "credit_health": round(credit_score_component if 'credit_score' in user_data else 0, 1),
                "account_activity": 15 if user_data.get('active_member', 0) == 1 else 0,
                "product_diversification": 10 if products >= 2 else (5 if products == 1 else 0),
                "balance_optimization": min(balance / 50000 * 20, 20) if balance > 0 else 0,
                "customer_loyalty": 15 if tenure >= 5 else (10 if tenure >= 3 else 5),
                "credit_card_holder": 10 if user_data.get('credit_card', 0) == 1 else 0
            },
            "rating": self._get_rating(score),
            "recommendations": self._generate_recommendations(user_data, score)
        }
    
    def _get_rating(self, score: float) -> str:
        """Get rating based on score"""
        if score >= 80:
            return "Excellent"
        elif score >= 60:
            return "Good"
        elif score >= 40:
            return "Fair"
        else:
            return "Needs Improvement"
    
    def _generate_recommendations(self, user_data: Dict, score: float) -> List[str]:
        """Generate personalized recommendations"""
        recommendations = []
        
        # Credit score recommendations
        if 'credit_score' in user_data and user_data['credit_score'] < 700:
            recommendations.append("📈 Improve credit score by paying bills on time and reducing utilization")
        
        # Product recommendations
        if user_data.get('products_number', 1) == 1:
            recommendations.append("💳 Consider adding a credit card to diversify products and earn rewards")
        
        # Balance recommendations
        if user_data.get('balance', 0) < 10000:
            recommendations.append("💰 Build emergency fund of 3-6 months expenses")
        
        # Activity recommendations
        if user_data.get('active_member', 0) == 0:
            recommendations.append("🏦 Become an active member to unlock premium benefits")
        
        # Credit card recommendations
        if user_data.get('credit_card', 0) == 0:
            recommendations.append("💳 Apply for a no-fee credit card to build credit history")
        
        # If no specific recommendations, give general ones
        if not recommendations:
            recommendations = [
                "✅ Maintain current positive habits",
                "🎯 Explore bank bonuses to earn extra income",
                "📊 Track spending to identify optimization opportunities"
            ]
        
        return recommendations[:5]  # Max 5 recommendations
    
    def predict_earning_potential(self, user_data: Dict) -> Dict:
        """Predict potential earnings from bank bonuses"""
        # Use churn probability as inverse of bonus potential
        churn_prob = 0.22  # Example - would come from your model
        
        # Calculate earning potential
        if user_data.get('credit_score', 0) >= 750:
            base_potential = 2000
        elif user_data.get('credit_score', 0) >= 700:
            base_potential = 1500
        else:
            base_potential = 800
        
        # Adjust based on active status
        if user_data.get('active_member', 0) == 1:
            base_potential *= 1.3
        
        # Adjust based on tenure
        tenure = user_data.get('tenure', 0)
        if tenure >= 5:
            base_potential *= 0.8  # Loyal customers less likely to churn for bonuses
        
        return {
            "annual_earning_potential": round(base_potential),
            "quarterly_target": round(base_potential / 4),
            "monthly_target": round(base_potential / 12),
            "top_opportunities": [
                {"bank": "Chase", "bonus": 300, "effort": "Low"},
                {"bank": "Capital One", "bonus": 250, "effort": "Low"},
                {"bank": "Discover", "bonus": 200, "effort": "Very Low"}
            ],
            "estimated_effort_hours": 15
        }

# Global optimizer instance
financial_optimizer = FinancialOptimizer()