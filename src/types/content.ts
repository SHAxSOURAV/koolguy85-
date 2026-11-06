export interface UserPostItem {
  post_id: string;
  id: string;
  title: string | null;
  post_images: string[];
  post_reaction_count: number;
  post_comment_count: number;
  posted_on: string;
  posted_on_formatted: string;
  city: string | null;
  views_count: number;
  is_pinned: boolean;
  is_hidden: boolean;
  is_deleted: boolean;
}

export interface UserTripItem {
  trip_id: string;
  id: string;
  trip_title: string;
  trip_tittle?: string;
  trip_image: string;
  date: string;
  time: string;
  participant_count: number;
  participent_count?: number;
  open_spots: number;
  status: string;
  host_id: string;
  host_name: string;
  host_profile_picture?: string;
  user_role: string;
}

export interface UserContentQuery {
  userId: string;
  type: "post" | "trip";
  page?: number;
  size?: number;
  offset?: number;
}

export interface UserContentResponse<T> {
  user_id: string;
  type: "post" | "trip";
  items: T[];
  total: number;
  page: number;
  size: number;
  offset: number;
  has_more: boolean;
}

/* ------------------------------------------------------------------ *
 * Content Detail (Auto-detected: Post or Trip)
 * ------------------------------------------------------------------ */

export interface PostAuthor {
  user_id: string;
  full_name: string;
  username: string;
  profile_picture: string;
}

export interface ReactionCounts {
  like?: number;
  love?: number;
  fire?: number;
  haha?: number;
  [key: string]: number | undefined;
}

export interface PostDetailData {
  _id?: string;
  id: string;
  user_id: string;
  author: PostAuthor;
  title: string | null;
  images: string[];
  city: string | null;
  hashtags: string[];
  likes_count: number;
  comments_count: number;
  views_count: number;
  shares_count: number;
  is_pinned: boolean;
  is_archived: boolean;
  is_reported: boolean;
  report_count: number;
  is_hidden: boolean;
  hidden_reason: string | null;
  is_deleted: boolean;
  deleted_at: string | null;
  deleted_reason: string | null;
  created_at: string;
  updated_at: string;
  reaction_counts?: ReactionCounts;
}

export interface TripOwner {
  owner_id: string;
  owner_name: string;
  owner_username: string;
  owner_profile_picture: string;
  owner_is_verified: boolean;
}

export interface TripJoinedMember {
  user_id: string;
  name?: string;
  username?: string;
  profile_picture?: string;
  joined_at?: string;
  status?: string;
  is_identity_verified?: boolean;
  is_verified?: boolean;
}

export interface TripDetailData {
  id: string;
  trip_name: string;
  trip_cover_photo: string;
  water_type: string;
  fishing_from: string;
  boat_type: string;
  required_skill_level: string;
  description: string;
  what_to_bring: string[];
  date: string;
  time: string;
  timezone?: string;
  start_datetime?: string;
  rsvp_deadline: string;
  is_rsvp_closed?: boolean;
  open_spots: number;
  city?: string | null;
  state?: string | null;
  meeting_address: string | null;
  status: string;
  completed_at: string | null;
  owner: TripOwner;
  joined_members: TripJoinedMember[];
  total_member_already_join: number;
  is_owner: boolean;
  my_join_status: string;
  created_at: string;
  updated_at: string;
}

export interface ContentDetailResponse {
  id: string;
  entity_type: "post" | "trip";
  data: PostDetailData | TripDetailData;
  post_details: PostDetailData | null;
  trip_details: TripDetailData | null;
}
