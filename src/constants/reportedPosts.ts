export type ReportStatus = "Pending" | "Resolved";

export interface ReportedPostItem {
  id: string;
  postId: string;
  caption: string;
  image: string;
  reportedBy: string;
  reportType: string;
  reportedOn: string;
  status: ReportStatus;
}

const images = [
  "https://images.unsplash.com/photo-1544551763-46a013bb70d5?w=200&auto=format&fit=crop",
  "https://images.unsplash.com/photo-1510133768164-a8f7e4d4e3dc?w=200&auto=format&fit=crop",
  "https://images.unsplash.com/photo-1559825481-12a05cc00344?w=200&auto=format&fit=crop",
];

export const REPORTED_POSTS: ReportedPostItem[] = [
  ["Alex Müller", "Inappropriate Content", "Jul 19, 2025", "Pending"],
  ["Sophie Schneider", "Spam", "Jul 13, 2025", "Pending"],
  ["Alex Müller", "Spam", "Jul 19, 2025", "Pending"],
  ["Lena Fischer", "Unsafe Content", "Jul 15, 2025", "Pending"],
  ["Maximilian Becker", "Unsafe Content", "Jul 12, 2025", "Resolved"],
  ["Alex Müller", "False Information", "Jul 14, 2025", "Resolved"],
  ["Jonas Weber", "False Information", "Jul 12, 2025", "Resolved"],
  ["Emma Braun", "Harassment or Bullying", "Jul 17, 2025", "Resolved"],
  ["Sophie Schneider", "Harassment or Bullying", "Jul 19, 2025", "Resolved"],
].map(([reportedBy, reportType, reportedOn, status], index) => ({
  id: `report-${index + 1}`,
  postId: `post-${index + 1}`,
  caption: index === 0 ? "It's a perfect day to cast your line! The sky is clear, the breeze is gentle..." : "Today is a wonderful day for fishing! The sun is shining bright...",
  image: images[index % images.length],
  reportedBy,
  reportType,
  reportedOn,
  status: status as ReportStatus,
}));
