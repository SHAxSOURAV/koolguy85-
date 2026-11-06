import type { AdminNotification } from "@/types/notification";

export interface NotificationDeepLink {
  url: string;
  label: string;
}

export interface NotificationActor {
  name: string;
  username?: string | null;
  profilePicture?: string | null;
  initials: string;
  userId?: string | null;
}

export interface NotificationBadgeInfo {
  label: string;
  bgClass: string;
  textClass: string;
  borderClass: string;
}

/**
 * Extracts actor details (name, username, avatar photo, initials, and userId)
 * from either embedded user_details or the message text as a fallback.
 */
export function getNotificationActor(notification: AdminNotification): NotificationActor {
  const details = notification.user_details;
  let name = details?.full_name?.trim() || "";
  let username = details?.username?.trim() || "";

  // Fallback regex parsing for standard onboarding & report notifications:
  // e.g. "User 'Hosain Developer' (@developer1) has successfully completed onboarding."
  if (!name || !username) {
    const nameMatch = notification.message.match(/User\s+'([^']+)'/i);
    const userMatch = notification.message.match(/\(@([^)]+)\)/);
    if (!name && nameMatch) name = nameMatch[1].trim();
    if (!username && userMatch) username = `@${userMatch[1].trim()}`;
  }

  if (!name) {
    name = notification.title.replace(/New\s+/i, "").trim() || "Angler";
  }

  // Derive two-letter uppercase initials
  const parts = name.split(/\s+/).filter(Boolean);
  let initials = "RC";
  if (parts.length >= 2) {
    initials = `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  } else if (name.length > 0) {
    initials = name.slice(0, 2).toUpperCase();
  }

  const profilePicture = details?.profile_picture?.trim() || null;
  const userId = notification.user_id || details?.user_id || null;

  return {
    name,
    username: username || null,
    profilePicture,
    initials,
    userId,
  };
}

/**
 * Resolves the in-app deep link destination URL and label for any admin notification.
 */
export function resolveNotificationDeepLink(
  notification: AdminNotification
): NotificationDeepLink | null {
  const explicitLink = notification.deep_link?.trim();
  const nType = (notification.type || "").toUpperCase();
  const userId = notification.user_id || notification.user_details?.user_id;
  const data = notification.data || {};

  // 1. Explicit deep link provided by API
  if (explicitLink && explicitLink !== "#") {
    if (explicitLink.startsWith("/users/")) {
      return { url: explicitLink, label: "View User Profile" };
    }
    if (explicitLink.startsWith("/verification")) {
      return { url: explicitLink, label: "Review Verification" };
    }
    if (explicitLink.startsWith("/reported-posts")) {
      return { url: explicitLink, label: "View Reported Post" };
    }
    return { url: explicitLink, label: "Open Link" };
  }

  // 2. Data payload indicators
  if (typeof data.verification_id === "string" && data.verification_id) {
    return {
      url: `/verification/${data.verification_id}`,
      label: "Review Verification",
    };
  }
  if (typeof data.report_id === "string" && data.report_id) {
    return {
      url: `/reported-posts/${data.report_id}`,
      label: "View Report Details",
    };
  }

  // 3. Category inference by Type or Title
  if (nType === "VERIFICATION_SUBMITTED" || /verification/i.test(notification.title)) {
    if (userId) {
      return {
        url: `/users/${userId}?tab=verification`,
        label: "Review Verification",
      };
    }
    return { url: "/verification", label: "Open Review Queue" };
  }

  if (nType === "POST_REPORTED" || /report/i.test(notification.title)) {
    return { url: "/reported-posts", label: "View Reported Posts" };
  }

  // 4. Default user profile link
  if (userId) {
    return { url: `/users/${userId}`, label: "View User Profile" };
  }

  return null;
}

/**
 * Returns stylish badge styling with small border radius for notification categories.
 */
export function getNotificationTypeBadge(type?: string | null): NotificationBadgeInfo {
  const t = (type || "").toUpperCase();
  switch (t) {
    case "USER_ONBOARDED":
      return {
        label: "Onboarding",
        bgClass: "bg-[#0b2912]",
        textClass: "text-[#7ac925]",
        borderClass: "border-[#7ac925]/40",
      };
    case "VERIFICATION_SUBMITTED":
      return {
        label: "Verification",
        bgClass: "bg-[#2d220a]",
        textClass: "text-[#f59e0b]",
        borderClass: "border-[#f59e0b]/40",
      };
    case "POST_REPORTED":
      return {
        label: "Reported Post",
        bgClass: "bg-[#331114]",
        textClass: "text-[#f87171]",
        borderClass: "border-[#f87171]/40",
      };
    default:
      return {
        label: "Notification",
        bgClass: "bg-[#08233a]",
        textClass: "text-[#38bdf8]",
        borderClass: "border-[#38bdf8]/40",
      };
  }
}
