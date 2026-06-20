"""
Setup Admin Account in MongoDB Atlas
Run this script once to create your admin account
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import db
from auth import get_password_hash
def setup_admin():
    """Create admin account"""

    admin_email = "alpheus.mailula@umuzi.org"
    admin_username = "AllyHope"
    admin_password = "M@ilulaally01"  # Change this to a strong password!

    print("=" * 60)
    print("SAS Code Analyzer - Admin Account Setup")
    print("=" * 60)
    print()

    existing_user = db.get_user_by_email(admin_email)

    if existing_user:
        print(f"⚠️  Admin account already exists: {admin_email}")
        print(f"   User ID: {existing_user.get('_id')}")
        print(f"   Username: {existing_user.get('username')}")
        print(f"   Is Approved: {existing_user.get('is_approved', False)}")
        print()

        if not existing_user.get("is_approved", False):
            print("✅ Approving admin account...")
            db.approve_user(str(existing_user["_id"]))
            print("✅ Admin account approved!")
        else:
            print("✅ Admin account is already approved")

        db.db.users.update_one(
            {"_id": existing_user["_id"]},
            {
                "$set": {
                    "role": "admin",
                    "status": "approved",
                    "is_approved": True,
                    "is_active": True,
                }
            },
        )

        return

    print(f"📝 Creating admin account: {admin_email}")
    print(f"   Username: {admin_username}")
    print()

    password_hash = get_password_hash(admin_password)
    insert_id = db.create_user(
        email=admin_email,
        password_hash=password_hash,
        username=admin_username,
        role="admin",
    )

    print("✅ Admin account created successfully!")
    print(f"   User ID: {insert_id}")
    print(f"   Email: {admin_email}")
    print(f"   Username: {admin_username}")
    print(f"   Status: approved (role=admin)")
    print()
    print("=" * 60)
    print("🎉 Admin setup complete!")
    print("=" * 60)
    print()


if __name__ == "__main__":
    try:
        setup_admin()
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback

        traceback.print_exc()
