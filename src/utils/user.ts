import type { AdminUserDetails, AdminUserListItem } from "@/types/admin";
import type { UserStatus } from "@/types";

/** Best available human name for a user record, never empty. */
export function getUserDisplayName(
  user: Pick<AdminUserListItem, "full_name" | "user_name" | "username" | "email"> | null | undefined
): string {
  if (!user) return "Unknown user";
  return (
    user.full_name?.trim() ||
    user.user_name?.trim() ||
    user.username?.trim() ||
    user.email?.split("@")[0] ||
    "Unknown user"
  );
}

/** "@handle" form, falling back to the email local-part. */
export function getUserHandle(
  user: Pick<AdminUserListItem, "username" | "user_name" | "email"> | null | undefined
): string {
  const handle = user?.username?.trim() || user?.user_name?.trim() || user?.email?.split("@")[0];
  if (!handle) return "—";
  return handle.startsWith("@") ? handle : `@${handle}`;
}

/**
 * Maps the API's flags onto the badge vocabulary `StatusBadge` understands.
 * The explicit `status` string wins when the backend sends one we recognise.
 */
export function toUserStatus(
  user: Pick<AdminUserListItem, "status" | "is_blocked" | "is_verified"> | null | undefined
): UserStatus {
  if (!user) return "Pending";
  if (user.is_blocked) return "Blocked";

  switch (user.status?.toLowerCase()) {
    case "blocked":
      return "Blocked";
    case "active":
      return "Active";
    case "unverified":
    case "hidden":
    case "pending":
      return "Pending";
    default:
      return user.is_verified === false ? "Pending" : "Active";
  }
}

/** `joined_on` is pre-formatted by the API; `created_at` is the ISO fallback. */
export function formatJoinedOn(
  user: Pick<AdminUserListItem, "joined_on" | "created_at"> | null | undefined
): string {
  if (user?.joined_on) return user.joined_on;
  return formatDate(user?.created_at);
}

export function formatDate(value?: string | null): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString("en-GB", {
    day: "2-digit",
    month: "long",
    year: "numeric",
  });
}

/** Reads a nested profile field out of the untyped `user_details` bag. */
export function readDetail(
  details: AdminUserDetails["user_details"],
  ...keys: string[]
): string {
  if (!details) return "—";
  for (const key of keys) {
    const value = details[key];
    if (typeof value === "string" && value.trim()) return value;
    if (typeof value === "number") return String(value);
  }
  return "—";
}
