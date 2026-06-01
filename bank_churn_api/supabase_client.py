import os
from dotenv import load_dotenv
from supabase import create_client, Client
import logging
from datetime import datetime, timedelta

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Get Supabase credentials
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_ANON_KEY")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    logger.warning("⚠️ Supabase credentials not found. Using local mode.")
    supabase = None
    supabase_admin = None
else:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
    supabase_admin: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY) if SUPABASE_SERVICE_KEY else None
    logger.info("✅ Supabase connected successfully")


class SupabaseDB:
    def __init__(self):
        self.client = supabase
        self.admin = supabase_admin
    
    # ==================== AUTHENTICATION ====================
    
    def sign_up(self, email: str, password: str, full_name: str = None):
        """Sign up a new user"""
        try:
            response = self.client.auth.sign_up({
                "email": email,
                "password": password,
                "options": {
                    "data": {"full_name": full_name}
                }
            })
            
            if response.user:
                # Create profile entry (use admin client to bypass RLS)
                if self.admin:
                    self.admin.table("user_profiles").insert({
                        "user_id": response.user.id,
                        "email": email,
                        "full_name": full_name
                    }).execute()
                else:
                    # Fallback: try with regular client (will fail if RLS is strict)
                    self.client.table("user_profiles").insert({
                        "user_id": response.user.id,
                        "email": email,
                        "full_name": full_name
                    }).execute()
                
                logger.info(f"✅ User signed up: {email}")
                return {"success": True, "user": response.user, "session": response.session}
            return {"success": False, "error": "Signup failed"}
        except Exception as e:
            logger.error(f"❌ Signup error: {e}")
            return {"success": False, "error": str(e)}
    
    def sign_in(self, email: str, password: str):
        """Sign in existing user and return access token"""
        try:
            response = self.client.auth.sign_in_with_password({
                "email": email,
                "password": password
            })
            
            logger.info(f"✅ User signed in: {email}")
            # Return the access token (JWT)
            return {
                "success": True,
                "user": response.user,
                "session": response.session  # contains access_token
            }
        except Exception as e:
            logger.error(f"❌ Login error: {e}")
            return {"success": False, "error": str(e)}
    
    def sign_out(self, session_token: str):
        """Sign out user (invalidate token)"""
        try:
            # Just a placeholder – Supabase doesn't have a server-side sign-out.
            # Client should just discard the token.
            return {"success": True}
        except:
            return {"success": False}
    
    def get_current_user(self, session_token: str):
        """Get current user from JWT access token (the correct way)"""
        try:
            # Use get_user(jwt) – this validates the token and returns the user
            user = self.client.auth.get_user(session_token)
            return {"success": True, "user": user.user}
        except Exception as e:
            print("🔥 Token validation error:", e)
            return {"success": False, "error": "Invalid or expired token"}
    
    # ==================== USER PROFILE ====================
    
    def get_profile(self, user_id: str):
        """Get user profile"""
        try:
            response = self.client.table("user_profiles").select("*").eq("user_id", user_id).execute()
            return response.data[0] if response.data else None
        except Exception as e:
            logger.error(f"Error getting profile: {e}")
            return None
    
    def update_profile(self, user_id: str, profile_data: dict):
        """Update user profile"""
        try:
            response = self.client.table("user_profiles").update(profile_data).eq("user_id", user_id).execute()
            return {"success": True, "data": response.data}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # ==================== SAVE PREDICTIONS ====================
    
    def save_prediction(self, user_id: str, prediction_data: dict):
        """Save user's churn prediction"""
        try:
            response = self.client.table("user_predictions").insert({
                "user_id": user_id,
                **prediction_data
            }).execute()
            return {"success": True}
        except Exception as e:
            logger.error(f"Error saving prediction: {e}")
            return {"success": False}
    
    def get_prediction_history(self, user_id: str, limit: int = 10):
        """Get user's prediction history"""
        try:
            response = self.client.table("user_predictions").select("*").eq("user_id", user_id).order("predicted_at", desc=True).limit(limit).execute()
            return response.data
        except:
            return []
    
    # ==================== REQUIREMENTS ====================
    
    def save_requirement(self, user_id: str, requirement: dict):
        """Save a requirement for user"""
        try:
            response = self.client.table("user_requirements").insert({
                "user_id": user_id,
                **requirement
            }).execute()
            return {"success": True, "data": response.data}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_requirements(self, user_id: str):
        """Get all requirements for user"""
        try:
            response = self.client.table("user_requirements").select("*").eq("user_id", user_id).execute()
            return response.data
        except:
            return []
    
    def update_requirement_progress(self, user_id: str, requirement_id: str, current_value: float, target_value: float = None):
        """Update progress for a requirement"""
        try:
            if target_value is None:
                req_response = self.client.table("user_requirements").select("target_value").eq("requirement_id", requirement_id).eq("user_id", user_id).execute()
                if req_response.data:
                    target_value = req_response.data[0]["target_value"]
                else:
                    return {"success": False, "error": "Requirement not found"}
            
            progress = (current_value / target_value) * 100 if target_value > 0 else 0
            response = self.client.table("user_requirements").update({
                "current_value": current_value,
                "progress_percentage": round(progress, 1),
                "updated_at": datetime.now().isoformat()
            }).eq("requirement_id", requirement_id).eq("user_id", user_id).execute()
            return {"success": True, "progress": progress}
        except Exception as e:
            logger.error(f"Error updating requirement: {e}")
            return {"success": False, "error": str(e)}
    
    # ==================== NOTIFICATIONS ====================
    
    def add_notification(self, user_id: str, title: str, message: str, notif_type: str = "info"):
        """Add notification for user"""
        try:
            self.client.table("notifications").insert({
                "user_id": user_id,
                "title": title,
                "message": message,
                "type": notif_type,
                "created_at": datetime.now().isoformat()
            }).execute()
            logger.info(f"📢 Notification added for user {user_id}: {title}")
        except Exception as e:
            logger.error(f"Error adding notification: {e}")
    
    def get_notifications(self, user_id: str, limit: int = 20):
        """Get user's notifications"""
        try:
            response = self.client.table("notifications").select("*").eq("user_id", user_id).order("created_at", desc=True).limit(limit).execute()
            return response.data
        except:
            return []
    
    def mark_notification_read(self, notification_id: int):
        """Mark a notification as read"""
        try:
            self.client.table("notifications").update({"is_read": True}).eq("id", notification_id).execute()
            return {"success": True}
        except:
            return {"success": False}
    
    # ==================== PLAID INTEGRATION ====================
    
    def save_plaid_item(self, user_id: str, access_token: str, item_id: str, institution_name: str = None):
        """Save connected Plaid item for user"""
        try:
            existing = self.client.table("user_plaid_items").select("*").eq("item_id", item_id).execute()
            
            if existing.data:
                response = self.client.table("user_plaid_items").update({
                    "access_token": access_token,
                    "status": "active",
                    "last_sync": datetime.now().isoformat()
                }).eq("item_id", item_id).execute()
                logger.info(f"✅ Updated Plaid item: {item_id}")
            else:
                response = self.client.table("user_plaid_items").insert({
                    "user_id": user_id,
                    "access_token": access_token,
                    "item_id": item_id,
                    "institution_name": institution_name,
                    "status": "active",
                    "last_sync": datetime.now().isoformat(),
                    "created_at": datetime.now().isoformat()
                }).execute()
                logger.info(f"✅ Saved new Plaid item: {item_id}")
            
            return {"success": True, "data": response.data}
        except Exception as e:
            logger.error(f"Error saving Plaid item: {e}")
            return {"success": False, "error": str(e)}
    
    def get_plaid_items(self, user_id: str):
        """Get all Plaid items for a user"""
        try:
            response = self.client.table("user_plaid_items").select("*").eq("user_id", user_id).execute()
            return response.data if response.data else []
        except Exception as e:
            logger.error(f"Error getting Plaid items: {e}")
            return []
    
    def delete_plaid_item(self, user_id: str, item_id: str):
        """Remove a Plaid connection"""
        try:
            response = self.client.table("user_plaid_items").delete().eq("item_id", item_id).eq("user_id", user_id).execute()
            logger.info(f"✅ Deleted Plaid item: {item_id}")
            return {"success": True}
        except Exception as e:
            logger.error(f"Error deleting Plaid item: {e}")
            return {"success": False, "error": str(e)}
    
    # ==================== PLAID SYNC STATE ====================
    
    def save_transaction_sync_cursor(self, item_id: str, cursor: str):
        """Save transaction sync cursor for incremental updates"""
        try:
            existing = self.client.table("plaid_sync_state").select("*").eq("item_id", item_id).execute()
            
            if existing.data:
                response = self.client.table("plaid_sync_state").update({
                    "transaction_cursor": cursor,
                    "updated_at": datetime.now().isoformat()
                }).eq("item_id", item_id).execute()
            else:
                response = self.client.table("plaid_sync_state").insert({
                    "item_id": item_id,
                    "transaction_cursor": cursor,
                    "updated_at": datetime.now().isoformat()
                }).execute()
            
            return {"success": True}
        except Exception as e:
            logger.error(f"Error saving cursor: {e}")
            return {"success": False}
    
    def get_transaction_cursor(self, item_id: str):
        """Get saved transaction cursor"""
        try:
            response = self.client.table("plaid_sync_state").select("transaction_cursor").eq("item_id", item_id).execute()
            if response.data:
                return response.data[0].get("transaction_cursor")
            return None
        except:
            return None
    
    # ==================== USER BANK ACCOUNTS ====================
    
    def save_bank_accounts(self, user_id: str, plaid_item_id: int, accounts: list):
        """Save bank accounts from Plaid"""
        try:
            for account in accounts:
                existing = self.client.table("user_bank_accounts").select("*").eq("account_id", account["account_id"]).execute()
                
                if not existing.data:
                    self.client.table("user_bank_accounts").insert({
                        "user_id": user_id,
                        "plaid_item_id": plaid_item_id,
                        "account_id": account["account_id"],
                        "account_name": account["name"],
                        "account_type": account["type"],
                        "account_subtype": account.get("subtype"),
                        "mask": account.get("mask"),
                        "current_balance": account.get("balances", {}).get("current"),
                        "available_balance": account.get("balances", {}).get("available"),
                        "last_updated": datetime.now().isoformat()
                    }).execute()
            
            return {"success": True}
        except Exception as e:
            logger.error(f"Error saving bank accounts: {e}")
            return {"success": False}
    
    def get_user_bank_accounts(self, user_id: str):
        """Get all bank accounts for a user"""
        try:
            response = self.client.table("user_bank_accounts").select("*").eq("user_id", user_id).execute()
            return response.data if response.data else []
        except:
            return []
    
    # ==================== TRANSACTIONS ====================
    
    def save_transactions(self, user_id: str, transactions: list):
        """Save transactions from Plaid sync"""
        try:
            saved_count = 0
            for tx in transactions:
                existing = self.client.table("user_transactions").select("*").eq("transaction_id", tx["transaction_id"]).execute()
                
                if not existing.data:
                    self.client.table("user_transactions").insert({
                        "user_id": user_id,
                        "account_id": tx.get("account_id"),
                        "transaction_id": tx["transaction_id"],
                        "amount": tx["amount"],
                        "date": tx["date"],
                        "name": tx["name"],
                        "merchant_name": tx.get("merchant_name"),
                        "category": str(tx.get("category", [])),
                        "pending": tx.get("pending", False),
                        "synced_at": datetime.now().isoformat()
                    }).execute()
                    saved_count += 1
            
            logger.info(f"✅ Saved {saved_count} new transactions for user {user_id}")
            return {"success": True, "saved_count": saved_count}
        except Exception as e:
            logger.error(f"Error saving transactions: {e}")
            return {"success": False, "error": str(e)}
    
    def get_user_transactions(self, user_id: str, limit: int = 100):
        """Get user's recent transactions"""
        try:
            response = self.client.table("user_transactions").select("*").eq("user_id", user_id).order("date", desc=True).limit(limit).execute()
            return response.data if response.data else []
        except:
            return []
    
    def get_direct_deposits(self, user_id: str, days: int = 30):
        """Get recent direct deposit transactions"""
        try:
            cutoff = (datetime.now() - timedelta(days=days)).isoformat()
            response = self.client.table("user_transactions").select("*").eq("user_id", user_id).gte("date", cutoff).execute()
            
            deposits = []
            for tx in response.data if response.data else []:
                if tx.get("amount", 0) > 0 and any(keyword in tx.get("name", "").upper() for keyword in ["DEPOSIT", "DIRECT", "PAYROLL"]):
                    deposits.append(tx)
            
            return deposits
        except:
            return []


# Initialize database
db = SupabaseDB()