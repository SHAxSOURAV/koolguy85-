import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.services.notification_service import notification_service


# Default content matching screenshot
DEFAULT_TERMS = {
    "page_key": "terms_and_conditions",
    "title": "Terms & Conditions",
    "last_updated": "14 March 2026",
    "content": """By accessing or using Marine Social Navigation, you agree to comply with and be bound by these Terms & Conditions. These Terms govern your access to the mobile application, website, interactive fishing map, community features, and related services provided by Marine Social Navigation.

Acceptance of Terms
By creating an account, accessing the platform, or sharing content, or using any Marine Social Navigation services, you confirm that you have read, understood, and accepted these Terms. If you do not agree with any part of these Terms, please discontinue using the platform.

Purpose of the Platform
Marine Social Navigation is a social platform built for anglers to share fishing experiences, discover fishing locations, connect with other fishing enthusiasts, and explore community-generated content.

Marine Social Navigation does not guarantee the accuracy, safety, legality, or accessibility of any fishing locations or user-generated content shared on the platform.

User Accounts
Users are responsible for maintaining the confidentiality of their account credentials and ensuring all information provided is accurate and up to date.

Marine Social Navigation reserves the right to suspend or remove accounts that violate platform policies or community guidelines.

User Content
Users may upload fishing photos, videos, comments, fishing spot information, and other content.

By submitting content, you grant Marine Social Navigation permission to display and distribute your content within the platform while you retain ownership of your original content.

Fishing Spots
Fishing locations shared by users are community-generated and may change over time. Users are responsible for verifying local regulations, obtaining required permits, and following environmental guidelines before visiting any location.

Community Guidelines
Users agree not to:
- Post illegal or harmful content
- Harass or threaten other users
- Share misleading fishing information
- Upload copyrighted content without permission
- Attempt unauthorized access to the platform

Marine Social Navigation may remove content or suspend accounts that violate these guidelines.

Intellectual Property
All platform branding, interface designs, graphics, software, and related materials are owned by Marine Social Navigation or its licensors and may not be copied or redistributed without written permission.

Limitation of Liability
Marine Social Navigation is not responsible for user-generated content, personal injuries, environmental conditions, or damages resulting from visits to community-shared fishing locations.

Account Suspension
We reserve the right to suspend or terminate accounts that violate these Terms or engage in abusive or fraudulent behavior.

Changes to Terms
These Terms may be updated periodically. Continued use of the platform indicates acceptance of the revised Terms.""",
    "updated_at": datetime.now(timezone.utc),
}

DEFAULT_PRIVACY = {
    "page_key": "privacy_policy",
    "title": "Privacy Policy",
    "last_updated": "14 March 2026",
    "content": """Your privacy is important to us. This Privacy Policy explains how Marine Social Navigation collects, uses, stores, and protects your personal information.

Information We Collect
We may collect:
- Name, Email Address, Phone Number, Profile Information, Profile Photos
- Fishing interests, Fishing Spot Data
- Device Information, App Usage Data
- Location (with permission)

How We Use Your Information
We use your information to:
- Create and manage your account
- Display your profile
- Show nearby Fishing spots
- Personalize your experience
- Deliver notifications
- Improve platform performance
- Maintain security
- Location Data (with permission to help discover nearby fishing spots)

Data Security
We apply appropriate technical and organizational security measures to protect your information from unauthorized access or misuse.

Sharing Information
We do not sell your personal information. We only share data with trusted service providers when required by law.

User Content
Photos, fishing spots, comments, and other content you share may be visible to other users according to your privacy settings.

Data Retention
Your information is retained as long as necessary to provide platform services and meet legal obligations.

Your Rights
You may:
- Access your information
- Edit your profile
- Delete your account
- Request data removal

Children's Privacy
Marine Social Navigation is intended for users meeting the minimum legal age required by local laws.

Policy Updates
This Privacy Policy may be updated periodically. Continued use of the platform indicates acceptance of the revised policy.

Contact
For privacy-related questions, please contact the Marine Social Navigation support team at support@example.com.""",
    "updated_at": datetime.now(timezone.utc),
}

DEFAULT_LEGAL_INFO = {
    "page_key": "legal_company_info",
    "company_name": "Marine Social Navigation",
    "business_type": "Fishing Community & Social Networking Platform",
    "registered_address": "To Be Confirmed",
    "jurisdiction": "To Be Confirmed",
    "contact_email": "support@example.com",
    "official_website": "https://www.example.com",
    "updated_at": datetime.now(timezone.utc),
}

DEFAULT_FAQS = [
    {
        "question": "How does Marine Social Navigation work?",
        "answer": "Marine Social Navigation helps anglers share fishing experiences, discover fishing spots, and connect with a community of fishing enthusiasts.",
        "order": 1,
    },
    {
        "question": "Can I save my favorite fishing locations?",
        "answer": "Yes! You can bookmark and save fishing spots and community posts directly to your profile.",
        "order": 2,
    },
    {
        "question": "Can I upload photos of my catches?",
        "answer": "Yes, you can create community posts with up to 5 photos detailing your catches, gear, and location.",
        "order": 3,
    },
    {
        "question": "Can I follow other anglers?",
        "answer": "Absolutely. You can follow other anglers to see their latest catches and updates in your Following feed.",
        "order": 4,
    },
    {
        "question": "Is Marine Social Navigation free to use?",
        "answer": "Yes, Marine Social Navigation is completely free to join and use for all fishing enthusiasts.",
        "order": 5,
    },
    {
        "question": "How do I report inappropriate content?",
        "answer": "You can report inappropriate content or block users using the options menu on any post or user profile.",
        "order": 6,
    },
]


class CMSService:
    _seeded: bool = False
    _cache: Dict[str, Any] = {}
    _cache_time: Dict[str, datetime] = {}
    CACHE_TTL_SECONDS: int = 300

    def _get_from_cache(self, key: str) -> Optional[Any]:
        if key in self._cache and key in self._cache_time:
            age = (datetime.now(timezone.utc) - self._cache_time[key]).total_seconds()
            if age < self.CACHE_TTL_SECONDS:
                return self._cache[key]
        return None

    def _set_cache(self, key: str, data: Any) -> None:
        self._cache[key] = data
        self._cache_time[key] = datetime.now(timezone.utc)

    def _invalidate_cache(self, key: Optional[str] = None) -> None:
        if key:
            self._cache.pop(key, None)
            self._cache_time.pop(key, None)
        else:
            self._cache.clear()
            self._cache_time.clear()

    async def _ensure_seeded(self, db: AsyncIOMotorDatabase):
        if self._seeded:
            return
        content_col = db["cms_content"]
        faqs_col = db["cms_faqs"]

        if not await content_col.find_one({"page_key": "terms_and_conditions"}):
            await content_col.insert_one(dict(DEFAULT_TERMS))
        if not await content_col.find_one({"page_key": "privacy_policy"}):
            await content_col.insert_one(dict(DEFAULT_PRIVACY))
        if not await content_col.find_one({"page_key": "legal_company_info"}):
            await content_col.insert_one(dict(DEFAULT_LEGAL_INFO))

        if await faqs_col.count_documents({}) == 0:
            for faq in DEFAULT_FAQS:
                now = datetime.now(timezone.utc)
                faq_doc = dict(faq)
                faq_doc["created_at"] = now
                faq_doc["updated_at"] = now
                await faqs_col.insert_one(faq_doc)
        self._seeded = True

    # --- Terms & Conditions ---
    async def get_terms_and_conditions(self, db: AsyncIOMotorDatabase) -> Dict[str, Any]:
        cached = self._get_from_cache("terms_and_conditions")
        if cached:
            return cached
        await self._ensure_seeded(db)
        doc = await db["cms_content"].find_one({"page_key": "terms_and_conditions"})
        res = {
            "title": doc.get("title", "Terms & Conditions"),
            "last_updated": doc.get("last_updated", "14 March 2026"),
            "content": doc.get("content", ""),
        }
        self._set_cache("terms_and_conditions", res)
        return res

    async def update_terms_and_conditions(self, db: AsyncIOMotorDatabase, payload: Any) -> Dict[str, Any]:
        await self._ensure_seeded(db)
        content_col = db["cms_content"]

        now_dt = datetime.now(timezone.utc)
        auto_date = now_dt.strftime("%d %B %Y").lstrip("0")
        update_fields: Dict[str, Any] = {
            "updated_at": now_dt,
            "last_updated": payload.last_updated if payload.last_updated is not None else auto_date,
        }
        if payload.title is not None:
            update_fields["title"] = payload.title
        if payload.content is not None:
            update_fields["content"] = payload.content

        await content_col.update_one({"page_key": "terms_and_conditions"}, {"$set": update_fields})
        self._invalidate_cache("terms_and_conditions")
        return await self.get_terms_and_conditions(db)

    # --- Privacy Policy ---
    async def get_privacy_policy(self, db: AsyncIOMotorDatabase) -> Dict[str, Any]:
        cached = self._get_from_cache("privacy_policy")
        if cached:
            return cached
        await self._ensure_seeded(db)
        doc = await db["cms_content"].find_one({"page_key": "privacy_policy"})
        res = {
            "title": doc.get("title", "Privacy Policy"),
            "last_updated": doc.get("last_updated", "14 March 2026"),
            "content": doc.get("content", ""),
        }
        self._set_cache("privacy_policy", res)
        return res

    async def update_privacy_policy(self, db: AsyncIOMotorDatabase, payload: Any) -> Dict[str, Any]:
        await self._ensure_seeded(db)
        content_col = db["cms_content"]

        now_dt = datetime.now(timezone.utc)
        auto_date = now_dt.strftime("%d %B %Y").lstrip("0")
        update_fields: Dict[str, Any] = {
            "updated_at": now_dt,
            "last_updated": payload.last_updated if payload.last_updated is not None else auto_date,
        }
        if payload.title is not None:
            update_fields["title"] = payload.title
        if payload.content is not None:
            update_fields["content"] = payload.content

        await content_col.update_one({"page_key": "privacy_policy"}, {"$set": update_fields})
        self._invalidate_cache("privacy_policy")
        return await self.get_privacy_policy(db)

    # --- Legal & Company Info ---
    async def get_legal_company_info(self, db: AsyncIOMotorDatabase) -> Dict[str, Any]:
        cached = self._get_from_cache("legal_company_info")
        if cached:
            return cached
        await self._ensure_seeded(db)
        doc = await db["cms_content"].find_one({"page_key": "legal_company_info"})
        res = {
            "company_name": doc.get("company_name", "Marine Social Navigation"),
            "business_type": doc.get("business_type", "Fishing Community & Social Networking Platform"),
            "registered_address": doc.get("registered_address", "To Be Confirmed"),
            "jurisdiction": doc.get("jurisdiction", "To Be Confirmed"),
            "contact_email": doc.get("contact_email", "support@example.com"),
            "official_website": doc.get("official_website", "https://www.example.com"),
        }
        self._set_cache("legal_company_info", res)
        return res

    async def update_legal_company_info(self, db: AsyncIOMotorDatabase, payload: Any) -> Dict[str, Any]:
        await self._ensure_seeded(db)
        content_col = db["cms_content"]

        update_fields: Dict[str, Any] = {"updated_at": datetime.now(timezone.utc)}
        if payload.company_name is not None:
            update_fields["company_name"] = payload.company_name
        if payload.business_type is not None:
            update_fields["business_type"] = payload.business_type
        if payload.registered_address is not None:
            update_fields["registered_address"] = payload.registered_address
        if payload.jurisdiction is not None:
            update_fields["jurisdiction"] = payload.jurisdiction
        if payload.contact_email is not None:
            update_fields["contact_email"] = payload.contact_email
        if payload.official_website is not None:
            update_fields["official_website"] = payload.official_website

        await content_col.update_one({"page_key": "legal_company_info"}, {"$set": update_fields})
        self._invalidate_cache("legal_company_info")
        self._invalidate_cache("help_and_support")
        return await self.get_legal_company_info(db)

    # --- Help & Support FAQs ---
    async def get_help_and_support(self, db: AsyncIOMotorDatabase) -> Dict[str, Any]:
        cached = self._get_from_cache("help_and_support")
        if cached:
            return cached
        await self._ensure_seeded(db)
        faqs_col = db["cms_faqs"]
        legal_info = await self.get_legal_company_info(db)

        cursor = faqs_col.find({}).sort("order", 1).limit(200)
        faqs = []
        async for doc in cursor:
            faqs.append({
                "id": str(doc["_id"]),
                "question": doc.get("question", ""),
                "answer": doc.get("answer", ""),
                "order": doc.get("order", 0),
                "created_at": doc.get("created_at"),
                "updated_at": doc.get("updated_at"),
            })

        res = {
            "faqs": faqs,
            "contact_email": legal_info["contact_email"],
            "official_website": legal_info["official_website"],
        }
        self._set_cache("help_and_support", res)
        return res

    async def get_all_faqs(self, db: AsyncIOMotorDatabase) -> List[Dict[str, Any]]:
        await self._ensure_seeded(db)
        faqs_col = db["cms_faqs"]
        cursor = faqs_col.find({}).sort("order", 1).limit(200)
        items = []
        async for doc in cursor:
            items.append({
                "id": str(doc["_id"]),
                "question": doc.get("question", ""),
                "answer": doc.get("answer", ""),
                "order": doc.get("order", 0),
                "created_at": doc.get("created_at"),
                "updated_at": doc.get("updated_at"),
            })
        return items

    async def create_faq(self, db: AsyncIOMotorDatabase, payload: Any) -> Dict[str, Any]:
        faqs_col = db["cms_faqs"]
        now = datetime.now(timezone.utc)
        doc = {
            "question": payload.question,
            "answer": payload.answer,
            "order": payload.order,
            "created_at": now,
            "updated_at": now,
        }
        result = await faqs_col.insert_one(doc)
        doc["id"] = str(result.inserted_id)
        return doc

    async def update_faq(self, db: AsyncIOMotorDatabase, faq_id: str, payload: Any) -> Dict[str, Any]:
        faqs_col = db["cms_faqs"]
        try:
            obj_id = ObjectId(faq_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid FAQ ID format.")

        existing = await faqs_col.find_one({"_id": obj_id})
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="FAQ item not found.")

        update_fields: Dict[str, Any] = {"updated_at": datetime.now(timezone.utc)}
        if payload.question is not None:
            update_fields["question"] = payload.question
        if payload.answer is not None:
            update_fields["answer"] = payload.answer
        if payload.order is not None:
            update_fields["order"] = payload.order

        await faqs_col.update_one({"_id": obj_id}, {"$set": update_fields})
        updated = await faqs_col.find_one({"_id": obj_id})
        updated["id"] = str(updated["_id"])
        return updated

    async def delete_faq(self, db: AsyncIOMotorDatabase, faq_id: str) -> Dict[str, str]:
        faqs_col = db["cms_faqs"]
        try:
            obj_id = ObjectId(faq_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid FAQ ID format.")

        existing = await faqs_col.find_one({"_id": obj_id})
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="FAQ item not found.")

        await faqs_col.delete_one({"_id": obj_id})
        return {"message": "FAQ item deleted successfully."}

    # --- User Support Contact Messages ---
    async def create_support_ticket(self, db: AsyncIOMotorDatabase, user: Optional[dict], payload: Any) -> Dict[str, str]:
        tickets_col = db["support_tickets"]
        now = datetime.now(timezone.utc)
        user_id_str = str(user["_id"]) if user else None

        doc = {
            "user_id": user_id_str,
            "reason_for_contact": payload.reason_for_contact.strip(),
            "description": payload.description.strip(),
            "status": "open",
            "created_at": now,
        }
        await tickets_col.insert_one(doc)
        return {"message": "Your support message has been submitted successfully. Our team will review it shortly."}

    async def get_support_tickets(
        self,
        db: AsyncIOMotorDatabase,
        page: int = 1,
        size: int = 20,
        offset: Optional[int] = None,
    ) -> Dict[str, Any]:
        tickets_col = db["support_tickets"]
        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        total_task = tickets_col.count_documents({})
        docs_task = tickets_col.find({}).sort("created_at", -1).skip(skip).limit(size).to_list(length=size)
        total, raw_docs = await asyncio.gather(total_task, docs_task)

        items = []
        for doc in raw_docs:
            items.append({
                "id": str(doc["_id"]),
                "user_id": doc.get("user_id"),
                "reason_for_contact": doc.get("reason_for_contact", ""),
                "description": doc.get("description", ""),
                "status": doc.get("status", "open"),
                "admin_reply": doc.get("admin_reply"),
                "replied_at": doc.get("replied_at"),
                "created_at": doc.get("created_at"),
            })

        has_more = (skip + len(items)) < total
        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
        }

    async def reply_support_ticket(self, db: AsyncIOMotorDatabase, ticket_id: str, payload: Any) -> Dict[str, Any]:
        tickets_col = db["support_tickets"]
        try:
            obj_id = ObjectId(ticket_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid ticket ID format.")

        existing = await tickets_col.find_one({"_id": obj_id})
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Support ticket not found.")

        now = datetime.now(timezone.utc)
        update_data = {
            "admin_reply": payload.admin_reply.strip(),
            "replied_at": now,
            "status": payload.status or "resolved",
            "updated_at": now,
        }
        await tickets_col.update_one({"_id": obj_id}, {"$set": update_data})
        updated = await tickets_col.find_one({"_id": obj_id})

        # Trigger SUPPORT_TICKET notification to user
        ticket_user_id = updated.get("user_id")
        if ticket_user_id:
            reply_snippet = payload.admin_reply.strip()
            if len(reply_snippet) > 60:
                reply_snippet = reply_snippet[:57] + "..."

            await notification_service.create_and_send_notification(
                db=db,
                recipient_user_id=ticket_user_id,
                notification_type="SUPPORT_TICKET",
                title="Support Ticket Reply",
                message=f"Admin replied to your support ticket: \"{reply_snippet}\"",
                target_id=ticket_id,
                sender_id="admin",
                sender_name="Support Team",
                sender_avatar=None,
            )

        return {
            "id": str(updated["_id"]),
            "user_id": updated.get("user_id"),
            "reason_for_contact": updated.get("reason_for_contact", ""),
            "description": updated.get("description", ""),
            "status": updated.get("status", "resolved"),
            "admin_reply": updated.get("admin_reply"),
            "replied_at": updated.get("replied_at"),
            "created_at": updated.get("created_at"),
        }

    async def get_user_support_tickets(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        page: int = 1,
        size: int = 20,
        offset: Optional[int] = None,
    ) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        tickets_col = db["support_tickets"]
        query = {"user_id": user_id_str}
        total = await tickets_col.count_documents(query)

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        cursor = tickets_col.find(query).sort("created_at", -1).skip(skip).limit(size)
        items = []
        async for doc in cursor:
            items.append({
                "id": str(doc["_id"]),
                "user_id": doc.get("user_id"),
                "reason_for_contact": doc.get("reason_for_contact", ""),
                "description": doc.get("description", ""),
                "status": doc.get("status", "open"),
                "admin_reply": doc.get("admin_reply"),
                "replied_at": doc.get("replied_at"),
                "created_at": doc.get("created_at"),
            })

        has_more = (skip + len(items)) < total
        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
        }


cms_service = CMSService()
