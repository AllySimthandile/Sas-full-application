"""
Discord Notification Service for Admin Alerts
Sends Discord notifications when users register
"""
import requests
import json
from datetime import datetime
import os
from dotenv import load_dotenv
import logging

load_dotenv()

logger = logging.getLogger(__name__)

class DiscordNotifier:
    def __init__(self):
        """Initialize Discord notification service"""
        self.webhook_url = os.getenv("DISCORD_WEBHOOK_URL", "")
        self.use_discord_notifications = os.getenv("USE_DISCORD_NOTIFICATIONS", "false").lower() == "true"
        
        if self.use_discord_notifications:
            if not self.webhook_url:
                logger.warning("⚠️ Discord notifications enabled but webhook URL not configured")
            else:
                logger.info("✅ Discord notification service initialized")
        else:
            logger.info("ℹ️ Discord notifications disabled (set USE_DISCORD_NOTIFICATIONS=true to enable)")
    
    def send_new_user_notification(self, username, user_email, user_id):
        """Send Discord notification when a new user registers"""
        if not self.use_discord_notifications:
            logger.info(f"📱 Discord notification skipped (disabled): New user {user_email}")
            return False
        
        if not self.webhook_url:
            logger.warning("⚠️ Discord webhook URL not configured")
            return False
        
        try:
            # Create embed message
            embed = {
                "title": "🆕 NEW USER REGISTRATION",
                "description": "A new user has registered and is awaiting approval",
                "color": 16753920,  # Orange color
                "fields": [
                    {
                        "name": "👤 Username",
                        "value": username,
                        "inline": True
                    },
                    {
                        "name": "📧 Email",
                        "value": user_email,
                        "inline": True
                    },
                    {
                        "name": "🆔 User ID",
                        "value": f"`{user_id}`",
                        "inline": False
                    },
                    {
                        "name": "📅 Registered",
                        "value": datetime.utcnow().strftime("%B %d, %Y %I:%M %p UTC"),
                        "inline": True
                    },
                    {
                        "name": "⏳ Status",
                        "value": "⚠️ **Pending Approval**",
                        "inline": True
                    }
                ],
                "footer": {
                    "text": "SAS Code Analyzer - Admin Dashboard"
                },
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # Create message payload
            payload = {
                "content": None,
                "embeds": [embed]
            }
            
            # Send to Discord
            response = requests.post(
                self.webhook_url,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 204:
                logger.info(f"✅ Discord notification sent for new user: {user_email}")
                return True
            else:
                logger.error(f"❌ Discord API returned status {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Failed to send Discord notification: {e}")
            return False
    
    def send_test_notification(self):
        """Send a test notification to verify webhook works"""
        return self.send_new_user_notification(
            username="TestUser",
            user_email="test@example.com",
            user_id="test-123-456"
        )

# Global instance
discord_notifier = DiscordNotifier()
