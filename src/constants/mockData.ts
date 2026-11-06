import { MetricCardData, ActivityData, DashboardUser, VerificationItem, AdvertisementItem, SupportTicketItem } from "@/types";

export const MOCK_METRICS: MetricCardData[] = [
  { id: "total-users", title: "Total Users", value: 277, iconType: "users", valueColor: "#7ac925" },
  { id: "verified-anglers", title: "Verified Anglers", value: 112, iconType: "anglers", valueColor: "#7ac925" },
  { id: "pending-verify", title: "Pending Verify", value: 112, iconType: "pending", valueColor: "#ff5252" },
  { id: "reports", title: "Reported Posts", value: 16, iconType: "reports", valueColor: "#ff5252" },
  { id: "help-support", title: "Help & support", value: 16, iconType: "support", valueColor: "#7ac925" },
];

export const MOCK_ACTIVITIES: ActivityData[] = [
  { id: "act-1", title: "Users Joined", count: "07", percentage: "5%", isHigher: true, iconType: "users" },
  { id: "act-2", title: "New Verifications", count: "00", percentage: "5%", isHigher: false, iconType: "verification" },
  { id: "act-3", title: "New Help & Support", count: "01", percentage: "1%", isHigher: true, iconType: "support" },
];

export const MOCK_RECENT_USERS: DashboardUser[] = [
  { id: "u-1", name: "Emily Carter", email: "saifuddin.uk@gmail.com", joinedOn: "Jul 12, 2025", status: "Active" },
  { id: "u-2", name: "Michael Smith", email: "sakib.cse@gmail.com", joinedOn: "Jul 16, 2025", status: "Blocked" },
  { id: "u-3", name: "Linda Perez", email: "sajid.bd@gmail.com", joinedOn: "Jul 14, 2025", status: "Active" },
  { id: "u-4", name: "John Miller", email: "asif.cmt@gmail.com", joinedOn: "Jul 20, 2025", status: "Active" },
  // { id: "u-5", name: "Michael Smith", email: "mamun.dev@gmail.com", joinedOn: "Jul 20, 2025", status: "Active" },
  // { id: "u-6", name: "James Anderson", email: "nahid.dev@gmail.com", joinedOn: "Jul 18, 2025", status: "Active" },
  // { id: "u-7", name: "Sophia White", email: "asif.cmt@gmail.com", joinedOn: "Jul 18, 2025", status: "Active" },
  // { id: "u-8", name: "Ayesha Rahman", email: "fahim.tech@gmail.com", joinedOn: "Jul 10, 2025", status: "Active" },
  // { id: "u-9", name: "Karen Thompson", email: "tanvir.ui@gmail.com", joinedOn: "Jul 19, 2025", status: "Active" },
];

export const MOCK_VERIFICATIONS: VerificationItem[] = [
  { id: "v-1", name: "Emily Carter", email: "saifuddin.ui@gmail.com", submittedOn: "Jul 12, 2025", status: "Approved", username: "@EmilyC", address: "Maple Street, New York", experienceLevel: "Intermediate" },
  { id: "v-2", name: "Michael Smith", email: "sakib.cse@gmail.com", submittedOn: "Jul 16, 2025", status: "Rejected", username: "@MikeS", address: "Sunset Blvd, California", experienceLevel: "Expert" },
  { id: "v-3", name: "Linda Perez", email: "sajid.bd@gmail.com", submittedOn: "Jul 14, 2025", status: "Pending", username: "@LindaP", address: "Main Street, Texas", experienceLevel: "Beginner" },
  { id: "v-4", name: "John Miller", email: "asif.cmt@gmail.com", submittedOn: "Jul 20, 2025", status: "Active", username: "@JohnM", address: "5th Avenue, New York", experienceLevel: "Intermediate" },
  { id: "v-5", name: "Michael Smith", email: "mamun.dev@gmail.com", submittedOn: "Jul 20, 2025", status: "Pending", username: "@MikeDev", address: "Pine Street, Florida", experienceLevel: "Beginner" },
  { id: "v-6", name: "James Anderson", email: "nahid.dev@gmail.com", submittedOn: "Jul 18, 2025", status: "Pending", username: "@JamesA", address: "Ocean Drive, Miami", experienceLevel: "Expert" },
  { id: "v-7", name: "Sophia White", email: "asif.cmt@gmail.com", submittedOn: "Jul 18, 2025", status: "Pending", username: "@SophiaW", address: "Broadway, New York", experienceLevel: "Beginner" },
  { id: "v-8", name: "Ayesha Rahman", email: "fahim.tech@gmail.com", submittedOn: "Jul 10, 2025", status: "Pending", username: "@AyeshaR", address: "Highland Ave, Seattle", experienceLevel: "Intermediate" },
  { id: "v-9", name: "Karen Thompson", email: "tanvir.ui@gmail.com", submittedOn: "Jul 19, 2025", status: "Pending", username: "@KarenT", address: "Lake Road, Oregon", experienceLevel: "Expert" },
];

export const MOCK_ADVERTISEMENTS: AdvertisementItem[] = [
  { id: "ad-1", sl: "01", bannerUrl: "/images/ad1.png", redirectUrl: "https://shimano.com/sale", createdOn: "Jul 13, 2025", startDate: "01 Jul 2026", endDate: "Jul 13, 2025", schedule: "Jul 13, 2025", status: "Scheduled" },
  { id: "ad-2", sl: "02", bannerUrl: "/images/ad2.png", redirectUrl: "https://shimano.com/sale", createdOn: "Jul 13, 2025", startDate: "01 Jul 2026", endDate: "Jul 13, 2025", schedule: "Jul 13, 2025", status: "Scheduled" },
  { id: "ad-3", sl: "03", bannerUrl: "/images/ad1.png", redirectUrl: "https://shimano.com/sale", createdOn: "Jul 13, 2025", startDate: "01 Jul 2026", endDate: "Jul 13, 2025", schedule: "Jul 13, 2025", status: "Scheduled" },
  { id: "ad-4", sl: "04", bannerUrl: "/images/ad2.png", redirectUrl: "https://shimano.com/sale", createdOn: "Jul 13, 2025", startDate: "01 Jul 2026", endDate: "Jul 13, 2025", schedule: "Jul 13, 2025", status: "Scheduled" },
  { id: "ad-5", sl: "05", bannerUrl: "/images/ad1.png", redirectUrl: "https://shimano.com/sale", createdOn: "Jul 13, 2025", startDate: "01 Jul 2026", endDate: "Jul 13, 2025", schedule: "Jul 13, 2025", status: "Active" },
  { id: "ad-6", sl: "06", bannerUrl: "/images/ad2.png", redirectUrl: "https://shimano.com/sale", createdOn: "Jul 13, 2025", startDate: "01 Jul 2026", endDate: "Jul 13, 2025", schedule: "Jul 13, 2025", status: "Active" },
  { id: "ad-7", sl: "07", bannerUrl: "/images/ad1.png", redirectUrl: "https://shimano.com/sale", createdOn: "Jul 13, 2025", startDate: "01 Jul 2026", endDate: "Jul 13, 2025", schedule: "Jul 13, 2025", status: "Active" },
  { id: "ad-8", sl: "08", bannerUrl: "/images/ad2.png", redirectUrl: "https://shimano.com/sale", createdOn: "Jul 13, 2025", startDate: "01 Jul 2026", endDate: "Jul 13, 2025", schedule: "Jul 13, 2025", status: "Expired" },
  { id: "ad-9", sl: "09", bannerUrl: "/images/ad1.png", redirectUrl: "https://shimano.com/sale", createdOn: "Jul 13, 2025", startDate: "01 Jul 2026", endDate: "Jul 13, 2025", schedule: "Jul 13, 2025", status: "Expired" },
];

export const MOCK_NOTIFICATIONS = [
  { id: "n-1", title: "New User Registered", description: "John Carter has successfully created a new customer account.", timeAgo: "5 min ago", isRead: false },
  { id: "n-2", title: "New Provider Registered", description: "Mike Anderson has completed registration and set up their profile.", timeAgo: "18 min ago", isRead: false },
  { id: "n-3", title: "New Task Report Submitted", description: "A task report has been submitted by John Carter for admin review.", timeAgo: "12 min ago", isRead: false },
  { id: "n-4", title: "New Help & Support Message", description: "A new support message has been submitted by Mike Anderson.", timeAgo: "1 hour ago", isRead: false },
];

export const MOCK_HELP_SUPPORT_TICKETS: SupportTicketItem[] = [
  { id: "tk-1", name: "Maria Gonzalez", email: "sakib.cse@gmail.com", contactReason: "suspicious post", submittedOn: "Jul 13, 2025", status: "To Do", message: "I recently noticed that I am unable to log into my account and received a notification that it has been blocked. I believe this may have been a misunderstanding. Could you please review my account and let me know the reason for the restriction? I would appreciate your assistance in resolving this matter as soon as possible." },
  { id: "tk-2", name: "Olivia Martinez", email: "fahim.tech@gmail.com", contactReason: "Rating Dispute", submittedOn: "Jul 12, 2025", status: "To Do", message: "I recently noticed that I am unable to log into my account and received a notification that it has been blocked. I believe this may have been a misunderstanding. Could you please review my account and let me know the reason for the restriction? I would appreciate your assistance in resolving this matter as soon as possible." },
  { id: "tk-3", name: "Maria Gonzalez", email: "sakib.cse@gmail.com", contactReason: "Notification Issue", submittedOn: "Jul 13, 2025", status: "To Do", message: "I recently noticed that I am unable to log into my account and received a notification that it has been blocked. I believe this may have been a misunderstanding. Could you please review my account and let me know the reason for the restriction? I would appreciate your assistance in resolving this matter as soon as possible." },
  { id: "tk-4", name: "Maria Gonzalez", email: "sakib.cse@gmail.com", contactReason: "Notification Issue", submittedOn: "Jul 13, 2025", status: "To Do", message: "I recently noticed that I am unable to log into my account and received a notification that it has been blocked. I believe this may have been a misunderstanding. Could you please review my account and let me know the reason for the restriction? I would appreciate your assistance in resolving this matter as soon as possible." },
  { id: "tk-5", name: "Sarah Lopez", email: "riyad.ui@gmail.com", contactReason: "Notification Issue", submittedOn: "Jul 16, 2025", status: "Resolved", message: "I recently noticed that I am unable to log into my account and received a notification that it has been blocked. I believe this may have been a misunderstanding. Could you please review my account and let me know the reason for the restriction? I would appreciate your assistance in resolving this matter as soon as possible." },
  { id: "tk-6", name: "Olivia Martinez", email: "fahim.tech@gmail.com", contactReason: "Rating Dispute", submittedOn: "Jul 12, 2025", status: "To Do", message: "I recently noticed that I am unable to log into my account and received a notification that it has been blocked. I believe this may have been a misunderstanding. Could you please review my account and let me know the reason for the restriction? I would appreciate your assistance in resolving this matter as soon as possible." },
  { id: "tk-7", name: "Olivia Martinez", email: "fahim.tech@gmail.com", contactReason: "Rating Dispute", submittedOn: "Jul 12, 2025", status: "To Do", message: "I recently noticed that I am unable to log into my account and received a notification that it has been blocked. I believe this may have been a misunderstanding. Could you please review my account and let me know the reason for the restriction? I would appreciate your assistance in resolving this matter as soon as possible." },
  { id: "tk-8", name: "Sarah Lopez", email: "riyad.ui@gmail.com", contactReason: "Notification Issue", submittedOn: "Jul 16, 2025", status: "Resolved", message: "I recently noticed that I am unable to log into my account and received a notification that it has been blocked. I believe this may have been a misunderstanding. Could you please review my account and let me know the reason for the restriction? I would appreciate your assistance in resolving this matter as soon as possible." },
  { id: "tk-9", name: "Sarah Lopez", email: "riyad.ui@gmail.com", contactReason: "Notification Issue", submittedOn: "Jul 16, 2025", status: "Resolved", message: "I recently noticed that I am unable to log into my account and received a notification that it has been blocked. I believe this may have been a misunderstanding. Could you please review my account and let me know the reason for the restriction? I would appreciate your assistance in resolving this matter as soon as possible." },
];
