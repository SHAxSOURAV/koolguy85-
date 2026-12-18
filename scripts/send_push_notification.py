"""Send Push Notification CLI Script for Marine Social Navigation.

Usage Examples:
    # 1. Send push notification to ALL users & all devices:
    python send_push_notification.py

    # 2. Or using the PowerShell shortcut:
    .\\send_push

    # 3. Send with custom title & message:
    .\\send_push --title "Special Update" --message "A new fishing tournament has started!"

    # 4. Target only a specific user by email:
    .\\send_push --email "mrdnaprinting@gmail.com"

    # 5. Broadcast to all active devices in OneSignal only:
    .\\send_push --mode broadcast

    # 6. Check subscriber & user status without sending:
    .\\send_push --status
"""

import argparse
import asyncio
from datetime import datetime, timezone
import os
import subprocess
import sys
from typing import Any, Dict, List, Optional

# Ensure UTF-8 output on Windows console
if sys.platform == "win32":
    try:
        if sys.stdout and hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        if sys.stderr and hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Ensure project root is in sys.path
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Auto-detect and switch to .venv python if running from global python
try:
    from motor.motor_asyncio import AsyncIOMotorClient
    import httpx
except ImportError:
    venv_candidates = [
        os.path.join(project_root, ".venv", "Scripts", "python.exe"),
        os.path.join(project_root, ".venv", "bin", "python"),
        os.path.join(os.getcwd(), ".venv", "Scripts", "python.exe"),
    ]
    venv_python = next((p for p in venv_candidates if os.path.exists(p)), None)
    if venv_python and sys.executable != venv_python:
        result = subprocess.run([venv_python] + sys.argv)
        sys.exit(result.returncode)
    else:
        print("Error: Virtual environment not found or required packages ('motor', 'httpx') are missing.")
        sys.exit(1)

from app.core.config import settings
from app.models.user_notification import UserNotificationModel
from app.services.onesignal_service import onesignal_service


# Terminal colors for clean UI output
class Colors:
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    BOLD = "\033[1m"
    RESET = "\033[0m"


def print_banner():
    print(f"\n{Colors.CYAN}{Colors.BOLD}{'=' * 65}")
    print(f"       🎣 MARINE SOCIAL NAVIGATION PUSH NOTIFICATION SENDER")
    print(f"{'=' * 65}{Colors.RESET}\n")


async def get_onesignal_app_stats() -> Dict[str, Any]:
    """Fetch live app subscriber count from OneSignal."""
    if not settings.ONESIGNAL_APP_ID or not settings.ONESIGNAL_REST_API_KEY:
        return {"error": "OneSignal credentials missing in .env"}

    url = f"https://onesignal.com/api/v1/apps/{settings.ONESIGNAL_APP_ID}"
    headers = {"Authorization": f"Basic {settings.ONESIGNAL_REST_API_KEY}"}

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            res = await client.get(url, headers=headers)
            if res.status_code == 200:
                data = res.json()
                return {
                    "name": data.get("name", "Unknown"),
                    "players": data.get("players", 0),
                    "messageable_players": data.get("messageable_players", 0),
                }
            return {"error": f"OneSignal API error: {res.status_code} - {res.text}"}
    except Exception as e:
        return {"error": str(e)}


async def create_in_app_notification(
    db,
    user_id: str,
    title: str,
    message: str,
    notification_type: str = "SYSTEM_ANNOUNCEMENT",
) -> Optional[dict]:
    """Insert in-app bell notification into MongoDB user_notifications collection."""
    try:
        notif = UserNotificationModel(
            user_id=str(user_id),
            type=notification_type,
            title=title,
            message=message,
            target_id="system_announcement",
            sender_id=None,
            sender_name="Marine Social Navigation",
            sender_avatar=None,
            is_read=False,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        doc = notif.model_dump(exclude={"id"})
        result = await db["user_notifications"].insert_one(doc)
        doc["_id"] = result.inserted_id
        doc["id"] = str(result.inserted_id)
        return doc
    except Exception as e:
        print(f"  {Colors.RED}[!] Failed to create in-app notification for user {user_id}: {e}{Colors.RESET}")
        return None


async def send_push_to_users(
    db,
    title: str,
    message: str,
    target_email: Optional[str] = None,
    save_in_app: bool = True,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Find eligible users in MongoDB and send them push notifications."""
    query = {}
    if target_email:
        query["email"] = target_email.strip().lower()

    users_col = db["users"]
    cursor = users_col.find(query)
    all_matched = await cursor.to_list(length=1000)

    users_with_os = [u for u in all_matched if u.get("onesignal_id")]

    print(f"\n{Colors.BOLD}🔍 MongoDB User Inspection:{Colors.RESET}")
    print(f"  • Matched users in DB: {Colors.CYAN}{len(all_matched)}{Colors.RESET}")
    print(f"  • Users with registered OneSignal ID: {Colors.GREEN}{len(users_with_os)}{Colors.RESET}")

    if dry_run:
        print(f"\n{Colors.YELLOW}[DRY RUN MODE] - No notifications will be sent.{Colors.RESET}")
        for u in users_with_os:
            print(f"  - {u.get('email', 'No email')} -> OneSignal ID: {u.get('onesignal_id')}")
        return {"matched": len(all_matched), "with_os": len(users_with_os), "sent": 0, "failed": 0}

    sent_count = 0
    failed_count = 0
    in_app_count = 0

    print(f"\n{Colors.BOLD}🚀 Sending User Push Notifications:{Colors.RESET}")

    for idx, u in enumerate(users_with_os, 1):
        email = u.get("email", "Unknown")
        user_id = str(u.get("_id"))
        os_id = str(u.get("onesignal_id")).strip()

        notif_id = "test"
        if save_in_app:
            doc = await create_in_app_notification(db, user_id=user_id, title=title, message=message)
            if doc:
                notif_id = doc.get("id", "test")
                in_app_count += 1

        push_data = {
            "type": "SYSTEM_ANNOUNCEMENT",
            "target_id": "system_announcement",
            "notification_id": notif_id,
            "title": title,
            "message": message,
        }

        success = await onesignal_service.send_notification(
            player_ids=[os_id],
            title=title,
            message=message,
            data=push_data,
        )

        if success:
            sent_count += 1
            print(f"  [{idx}/{len(users_with_os)}] {Colors.GREEN}✓ SENT{Colors.RESET} to {Colors.BOLD}{email}{Colors.RESET} ({os_id})")
        else:
            failed_count += 1
            print(f"  [{idx}/{len(users_with_os)}] {Colors.RED}✗ FAILED{Colors.RESET} for {Colors.BOLD}{email}{Colors.RESET} ({os_id})")

    return {
        "matched": len(all_matched),
        "with_os": len(users_with_os),
        "sent": sent_count,
        "failed": failed_count,
        "in_app_created": in_app_count,
    }


async def main_async(args):
    print_banner()

    # 1. Connect to MongoDB
    client = AsyncIOMotorClient(settings.MONGO_URL)
    db = client[settings.MONGO_DB_NAME]

    # 2. Get OneSignal statistics
    stats = await get_onesignal_app_stats()
    print(f"{Colors.BOLD}📱 OneSignal Status:{Colors.RESET}")
    if "error" in stats:
        print(f"  {Colors.RED}✗ Error: {stats['error']}{Colors.RESET}")
    else:
        print(f"  • App Name: {Colors.CYAN}{stats.get('name')}{Colors.RESET}")
        print(f"  • Total Devices Registered: {Colors.CYAN}{stats.get('players')}{Colors.RESET}")
        print(f"  • Messageable Devices: {Colors.GREEN}{stats.get('messageable_players')}{Colors.RESET}")

    total_db_users = await db["users"].count_documents({})
    users_with_os = await db["users"].count_documents({"onesignal_id": {"$exists": True, "$ne": None, "$nin": ["", None]}})
    print(f"\n{Colors.BOLD}🗄️ MongoDB Status:{Colors.RESET}")
    print(f"  • Total Registered Users: {Colors.CYAN}{total_db_users}{Colors.RESET}")
    print(f"  • Users with OneSignal Push Token: {Colors.GREEN}{users_with_os}{Colors.RESET}")

    if args.status:
        client.close()
        return

    title = args.title or "🎣 Marine Social Navigation Test Push"
    message = args.message or "Hello! Push notifications are working perfectly on Marine Social Navigation 🚀"

    print(f"\n{Colors.BOLD}📝 Notification Payload:{Colors.RESET}")
    print(f"  • Title:   {Colors.CYAN}{title}{Colors.RESET}")
    print(f"  • Message: {Colors.CYAN}{message}{Colors.RESET}")
    print(f"  • Mode:    {Colors.YELLOW}{args.mode.upper()}{Colors.RESET}")

    # Confirm if not interactive / not skipped with -y
    if not args.yes and not args.dry_run:
        prompt = input(f"\n{Colors.BOLD}Ready to send? [Y/n]: {Colors.RESET}").strip().lower()
        if prompt not in ("", "y", "yes"):
            print(f"{Colors.YELLOW}Operation cancelled by user.{Colors.RESET}")
            client.close()
            return

    # Mode: single player_id direct test
    if args.player_id:
        print(f"\n{Colors.BOLD}🎯 Sending to direct Player ID: {args.player_id}{Colors.RESET}")
        res = await onesignal_service.send_notification(
            player_ids=[args.player_id],
            title=title,
            message=message,
            data={"type": "TEST_NOTIFICATION"},
        )
        if res:
            print(f"{Colors.GREEN}✓ Direct push notification sent successfully!{Colors.RESET}")
        else:
            print(f"{Colors.RED}✗ Direct push notification failed.{Colors.RESET}")
        client.close()
        return

    # Mode: Email target
    if args.email:
        results = await send_push_to_users(
            db=db,
            title=title,
            message=message,
            target_email=args.email,
            save_in_app=not args.no_in_app,
            dry_run=args.dry_run,
        )
        client.close()
        return

    # Mode: Broadcast only
    if args.mode == "broadcast":
        print(f"\n{Colors.BOLD}📡 Broadcasting to ALL subscribed devices via OneSignal...{Colors.RESET}")
        if not args.dry_run:
            success = await onesignal_service.send_broadcast(
                title=title,
                message=message,
                data={"type": "SYSTEM_ANNOUNCEMENT", "title": title, "message": message},
            )
            if success:
                print(f"{Colors.GREEN}✓ Broadcast push notification successfully sent to all {stats.get('messageable_players', 'active')} devices!{Colors.RESET}")
            else:
                print(f"{Colors.RED}✗ Broadcast push failed.{Colors.RESET}")
        client.close()
        return

    # Mode: Users only
    if args.mode == "users":
        await send_push_to_users(
            db=db,
            title=title,
            message=message,
            save_in_app=not args.no_in_app,
            dry_run=args.dry_run,
        )
        client.close()
        return

    # Mode: ALL (Default) -> Send to DB users AND broadcast to all app devices!
    # This guarantees that even if a device hasn't linked its onesignal_id in MongoDB yet, it still receives the push!
    print(f"\n{Colors.BOLD}⚡ Executing Full Push Dispatch (Database Users + App Broadcast):{Colors.RESET}")

    # 1. DB Users
    user_results = await send_push_to_users(
        db=db,
        title=title,
        message=message,
        save_in_app=not args.no_in_app,
        dry_run=args.dry_run,
    )

    # 2. Broadcast to all devices
    print(f"\n{Colors.BOLD}📡 Broadcasting to all OneSignal registered app installations...{Colors.RESET}")
    if not args.dry_run:
        b_success = await onesignal_service.send_broadcast(
            title=title,
            message=message,
            data={"type": "SYSTEM_ANNOUNCEMENT", "title": title, "message": message},
        )
        if b_success:
            print(f"{Colors.GREEN}✓ OneSignal broadcast sent to all {stats.get('messageable_players', 'active')} active app devices!{Colors.RESET}")
        else:
            print(f"{Colors.RED}✗ OneSignal broadcast failed.{Colors.RESET}")

    print(f"\n{Colors.CYAN}{Colors.BOLD}{'=' * 65}")
    print(f"       🎉 PUSH NOTIFICATION SUMMARY")
    print(f"{'=' * 65}{Colors.RESET}")
    print(f"  • DB Users Targeted:       {Colors.BOLD}{user_results.get('with_os', 0)}{Colors.RESET}")
    print(f"  • In-App Bell Created:     {Colors.BOLD}{user_results.get('in_app_created', 0)}{Colors.RESET}")
    print(f"  • User Pushes Dispatched:  {Colors.GREEN if user_results.get('sent', 0) > 0 else Colors.YELLOW}{user_results.get('sent', 0)}{Colors.RESET}")
    print(f"  • All-Devices Broadcast:   {Colors.GREEN}Dispatched{Colors.RESET}")
    print(f"{Colors.CYAN}{'=' * 65}{Colors.RESET}\n")

    client.close()


def main():
    parser = argparse.ArgumentParser(description="Send Push Notification to Marine Social Navigation users.")
    parser.add_argument(
        "--mode",
        choices=["all", "users", "broadcast"],
        default="all",
        help="Target mode: 'all' (DB users + device broadcast), 'users' (only DB users with onesignal_id), 'broadcast' (only OneSignal devices). Default: all",
    )
    parser.add_argument("--title", type=str, default=None, help="Push notification title")
    parser.add_argument("--message", type=str, default=None, help="Push notification message body")
    parser.add_argument("--email", type=str, default=None, help="Send only to a specific user by email")
    parser.add_argument("--player-id", type=str, default=None, help="Send directly to a OneSignal player ID / subscription ID")
    parser.add_argument("--no-in-app", action="store_true", help="Skip creating in-app bell notification in MongoDB")
    parser.add_argument("-y", "--yes", action="store_true", help="Skip confirmation prompt and send immediately")
    parser.add_argument("--status", action="store_true", help="Only check status and counts, do not send")
    parser.add_argument("--dry-run", action="store_true", help="Preview recipients without sending")

    args = parser.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
