"""
Plaid Integration - Real-time Bank Transaction Tracking
Sandbox Mode - Free for development
"""

import os
from dotenv import load_dotenv
import plaid
from plaid.api import plaid_api
from plaid.model.link_token_create_request import LinkTokenCreateRequest
from plaid.model.item_public_token_exchange_request import ItemPublicTokenExchangeRequest
from plaid.model.accounts_get_request import AccountsGetRequest
from plaid.model.transactions_sync_request import TransactionsSyncRequest
import logging
from datetime import datetime, timedelta

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PlaidClient:
    def __init__(self):
        """Initialize Plaid client with credentials from .env"""
        self.client_id = os.getenv("PLAID_CLIENT_ID")
        self.secret = os.getenv("PLAID_SECRET")
        self.environment = os.getenv("PLAID_ENVIRONMENT", "sandbox")
        
        if not self.client_id or not self.secret:
            logger.warning("⚠️ Plaid credentials not found. Plaid features disabled.")
            self.client = None
            return
        
        # Configure Plaid client
        configuration = plaid.Configuration()
        configuration.host = "https://sandbox.plaid.com"
        configuration.api_key = {
            'clientId': self.client_id,
            'secret': self.secret,
        }
        
        api_client = plaid.ApiClient(configuration)
        self.client = plaid_api.PlaidApi(api_client)
        logger.info(f"✅ Plaid client initialized in {self.environment} mode")
    
    def create_link_token(self, user_id: str) -> dict:
        """Create a link token for Plaid Link integration"""
        if not self.client:
            return {"success": False, "error": "Plaid not configured"}
        
        try:
            request = LinkTokenCreateRequest(
                user={"client_user_id": user_id},
                client_name="Financial Intelligence Platform",
                products=["auth", "transactions", "balance"],
                country_codes=["US"],
                language="en"
            )
            
            response = self.client.link_token_create(request)
            
            return {
                "success": True,
                "link_token": response["link_token"],
                "expiration": response.get("expiration")
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to create link token: {e}")
            return {"success": False, "error": str(e)}
    
    def exchange_public_token(self, public_token: str) -> dict:
        """Exchange public token for access token"""
        if not self.client:
            return {"success": False, "error": "Plaid not configured"}
        
        try:
            request = ItemPublicTokenExchangeRequest(public_token=public_token)
            response = self.client.item_public_token_exchange(request)
            
            return {
                "success": True,
                "access_token": response["access_token"],
                "item_id": response["item_id"]
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to exchange token: {e}")
            return {"success": False, "error": str(e)}
    
    def get_accounts(self, access_token: str) -> dict:
        """Get all bank accounts for a connected item"""
        if not self.client:
            return {"success": False, "error": "Plaid not configured"}
        
        try:
            request = AccountsGetRequest(access_token=access_token)
            response = self.client.accounts_get(request)
            
            accounts = []
            for account in response["accounts"]:
                accounts.append({
                    "account_id": account["account_id"],
                    "name": account["name"],
                    "official_name": account.get("official_name"),
                    "type": account["type"],
                    "subtype": account.get("subtype"),
                    "mask": account.get("mask"),
                    "balances": {
                        "available": account["balances"].get("available"),
                        "current": account["balances"].get("current"),
                        "limit": account["balances"].get("limit"),
                        "iso_currency_code": account["balances"].get("iso_currency_code")
                    }
                })
            
            return {
                "success": True,
                "accounts": accounts,
                "item_id": response["item"]["item_id"]
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to get accounts: {e}")
            return {"success": False, "error": str(e)}
    
    def sync_transactions(self, access_token: str, cursor: str = None) -> dict:
        """Get transactions with cursor-based incremental sync"""
        if not self.client:
            return {"success": False, "error": "Plaid not configured"}
        
        try:
            request = TransactionsSyncRequest(
                access_token=access_token,
                cursor=cursor
            )
            response = self.client.transactions_sync(request)
            
            transactions = []
            for tx in response["added"]:
                transactions.append({
                    "transaction_id": tx["transaction_id"],
                    "account_id": tx["account_id"],
                    "amount": tx["amount"],
                    "date": tx["date"],
                    "name": tx["name"],
                    "merchant_name": tx.get("merchant_name"),
                    "pending": tx.get("pending", False),
                    "category": tx.get("category", []),
                    "category_id": tx.get("category_id")
                })
            
            return {
                "success": True,
                "transactions": transactions,
                "has_more": response.get("has_more", False),
                "next_cursor": response.get("next_cursor"),
                "removed": [tx["transaction_id"] for tx in response.get("removed", [])]
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to sync transactions: {e}")
            return {"success": False, "error": str(e)}
    
    def get_real_time_balance(self, access_token: str, account_id: str = None) -> dict:
        """Get real-time balance from bank"""
        if not self.client:
            return {"success": False, "error": "Plaid not configured"}
        
        try:
            request = AccountsGetRequest(access_token=access_token)
            response = self.client.accounts_get(request)
            
            if account_id:
                account = next((a for a in response["accounts"] if a["account_id"] == account_id), None)
                if account:
                    return {
                        "success": True,
                        "balance": account["balances"].get("current"),
                        "available": account["balances"].get("available"),
                        "currency": account["balances"].get("iso_currency_code")
                    }
                else:
                    return {"success": False, "error": "Account not found"}
            
            # Return all balances
            balances = {}
            for account in response["accounts"]:
                balances[account["account_id"]] = {
                    "name": account["name"],
                    "balance": account["balances"].get("current"),
                    "available": account["balances"].get("available")
                }
            
            return {"success": True, "balances": balances}
            
        except Exception as e:
            logger.error(f"❌ Failed to get balance: {e}")
            return {"success": False, "error": str(e)}
    
    def detect_direct_deposit(self, transactions: list) -> dict:
        """Detect direct deposit transactions"""
        dd_candidates = []
        
        for tx in transactions:
            # Common direct deposit patterns
            if ("DEPOSIT" in tx.get("name", "").upper() or 
                "DIRECT DEPOSIT" in tx.get("name", "").upper() or
                "PAYROLL" in tx.get("name", "").upper() or
                "ACH CREDIT" in tx.get("name", "").upper()):
                
                # Check if it's a credit (positive amount)
                if tx.get("amount", 0) > 0:
                    dd_candidates.append({
                        "amount": tx["amount"],
                        "date": tx["date"],
                        "source": tx.get("merchant_name") or tx["name"],
                        "transaction_id": tx["transaction_id"]
                    })
        
        return {
            "is_direct_deposit": len(dd_candidates) > 0,
            "deposits": dd_candidates,
            "total_amount": sum(d["amount"] for d in dd_candidates)
        }
    
    def count_debit_transactions(self, transactions: list, days: int = 30) -> int:
        """Count debit card purchases for requirement tracking"""
        cutoff_date = datetime.now() - timedelta(days=days)
        
        debit_count = 0
        for tx in transactions:
            try:
                tx_date = datetime.strptime(tx["date"], "%Y-%m-%d")
                
                # Count debit/withdrawal transactions (negative amount)
                if tx_date >= cutoff_date and tx.get("amount", 0) < 0:
                    debit_count += 1
            except:
                continue
        
        return debit_count


# Initialize global Plaid client
plaid_client = PlaidClient()

# Sandbox test credentials (for documentation)
SANDBOX_TEST_CREDENTIALS = {
    "institution": "ins_109508",  # Chase Bank
    "username": "user_good",
    "password": "pass_good",
    "mfa": None,
    "note": "Use these credentials in Plaid Link modal"
}