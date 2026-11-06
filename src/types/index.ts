export type UserStatus = "Active" | "Blocked" | "Pending" | "Approved" | "Rejected";
export type AdStatus = "Scheduled" | "Active" | "Expired" | "To Do";

export interface DashboardUser {
  id: string;
  name: string;
  email: string;
  joinedOn: string;
  status: UserStatus;
  avatarUrl?: string;
}

export interface VerificationItem {
  id: string;
  name: string;
  email: string;
  submittedOn: string;
  status: UserStatus;
  username?: string;
  address?: string;
  experienceLevel?: string;
}

export interface AdvertisementItem {
  id: string;
  sl: string;
  bannerUrl: string;
  redirectUrl: string;
  createdOn: string;
  startDate: string;
  endDate: string;
  schedule: string;
  status: AdStatus;
}

export interface SupportTicketItem {
  id: string;
  name: string;
  email: string;
  contactReason: string;
  submittedOn: string;
  status: "To Do" | "Resolved";
  message?: string;
}

export interface MetricCardData {
  id: string;
  title: string;
  value: number | string;
  iconType: "users" | "anglers" | "pending" | "support" | "reports";
  valueColor?: string;
  href?: string;
}

export interface ActivityData {
  id: string;
  title: string;
  count: string;
  percentage: string;
  isHigher: boolean;
  iconType: "users" | "verification" | "support";
  /** Server-authored comparison wording, e.g. "12% higher than yesterday". */
  comparisonText?: string;
  /** No movement against the previous period — render a neutral note. */
  isFlat?: boolean;
}

export interface NavItem {
  key: string;
  label: string;
  href: string;
  icon: string;
}

export interface CustomButtonProps {
  title: string;
  function?: () => void;
  onClick?: () => void;
  href?: string;
  variant?: "primary" | "secondary" | "danger" | "ghost" | "outline";
  icon?: React.ReactNode;
  disabled?: boolean;
  fullWidth?: boolean;
  className?: string;
  type?: "button" | "submit" | "reset";
  loading?: boolean;
}

export interface AppNotification {
  id: string;
  title: string;
  description: string;
  timeAgo: string;
  isRead: boolean;
}
