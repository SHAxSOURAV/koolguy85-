# Reel Circle Mobile App — Push Notifications & Deep Linking Guide

This document is a complete technical specification for mobile application developers integrating **OneSignal Push Notifications** with the Reel Circle backend.

---

## 1. OneSignal Device Registration (Mobile App Responsibility)

To receive push notifications, the mobile app **must send the OneSignal Player ID / Subscription ID** to the backend. The backend stores this as `onesignal_id` on the user record.

### When to Send `onesignal_id`:
1. **On Login / Signup Verification:**
   - Endpoint: `POST /api/v1/auth/verify-otp` or `POST /api/v1/auth/login`
   - Payload:
     ```json
     {
       "email": "angler@example.com",
       "otp_code": "123456",
       "onesignal_id": "your-onesignal-player-or-subscription-id"
     }
     ```
2. **On Onboarding / Profile Update:**
   - Endpoint: `POST /api/v1/user/onboarding` or `PUT /api/v1/user/profile`
   - Send `onesignal_id` in the request body.
3. **On Token Refresh / App Startup:**
   - If user permissions change or OneSignal assigns a new ID, update via profile update endpoint.

---

## 2. Push Notification Data Payload Structure

Every push notification sent via OneSignal carries a JSON `data` payload designed for **client-side deep linking**:

```json
{
  "type": "TRIP_REVIEW_PROMPT | SYSTEM | REACTION | COMMENT | FOLLOW | MESSAGE | SUPPORT_TICKET",
  "notification_id": "673f...",
  "target_id": "<trip_id | post_id | user_id | ticket_id | pin_id>",
  "comment_id": "<comment_id_if_applicable>",
  "sender_id": "<user_id_of_sender>",
  "sender_name": "John Doe",
  "sender_avatar": "https://s3.../avatar.jpg"
}
```

### Deep Linking Navigation Map:

| Notification `type` | `target_id` Represents | Suggested Mobile Screen / Route |
|---|---|---|
| `TRIP_REVIEW_PROMPT` | Trip ID | `/trips/:tripId/reviews` (Open Review Bottom Sheet / Modal) |
| `SYSTEM` (Trip Event) | Trip ID | `/trips/:tripId` (Trip Details Screen) |
| `SYSTEM` (Hazard Alert) | Hazard Pin ID | `/map?pinId=:pinId` (Focus map on hazard) |
| `SYSTEM` (Verification) | Verification ID | `/profile/verification-status` |
| `REACTION` | Post ID / Comment ID | `/community/posts/:postId` (Post Detail & Comments) |
| `COMMENT` | Post ID | `/community/posts/:postId#comment_:commentId` |
| `FOLLOW` | User ID | `/profile/user/:userId` (Angler Profile) |
| `MESSAGE` | Sender User ID | `/chat/:senderId` (Direct Message Conversation) |
| `SUPPORT_TICKET` | Ticket ID | `/profile/support/:ticketId` (Support Ticket View) |

---

## 3. Complete Push Notification Events Catalog

---

### Category A: Trips & Buddy Up

#### 1. Trip Cancelled by Host
- **Trigger:** Host cancels or deletes a trip.
- **Recipient:** Confirmed participants / buddies who joined the trip.
- **Title:** `Trip Cancelled`
- **Body:** `The fishing trip '<trip_name>' has been cancelled by the host.`
- **Data Payload:**
  ```json
  {
    "type": "SYSTEM",
    "target_id": "<trip_id>",
    "sender_id": "<host_id>",
    "sender_name": "<host_name>"
  }
  ```

#### 2. New Trip Join Request Received
- **Trigger:** An angler clicks "Request to Join" on a trip.
- **Recipient:** Trip Host (`owner_id`).
- **Title:** `New Trip Join Request`
- **Body:** `<sender_name> has requested to join your trip '<trip_name>'.`
- **Data Payload:**
  ```json
  {
    "type": "SYSTEM",
    "target_id": "<trip_id>",
    "sender_id": "<requester_user_id>",
    "sender_name": "<requester_name>"
  }
  ```

#### 3. Trip Join Request Accepted
- **Trigger:** Host approves the angler's request.
- **Recipient:** The angler who sent the request.
- **Title:** `Trip Join Request Accepted!`
- **Body:** `Your request to join trip '<trip_name>' has been accepted by the owner!`
- **Data Payload:**
  ```json
  {
    "type": "SYSTEM",
    "target_id": "<trip_id>",
    "sender_id": "<host_id>"
  }
  ```

#### 4. Trip Join Request Rejected
- **Trigger:** Host rejects or declines the angler's request.
- **Recipient:** The angler who sent the request.
- **Title:** `Trip Join Request Status`
- **Body:** `Your request to join trip '<trip_name>' was not accepted by the owner.`
- **Data Payload:**
  ```json
  {
    "type": "SYSTEM",
    "target_id": "<trip_id>",
    "sender_id": "<host_id>"
  }
  ```

#### 5. Trip Review Prompt (For Buddies / Anglers)
- **Trigger:** Automated worker fires after trip is completed (1 min post-completion).
- **Recipient:** Confirmed buddies / participants.
- **Title:** `How was your fishing trip?`
- **Body:** `How was your trip '<trip_name>'? Leave a review for host <host_name> and your fellow anglers!`
- **Data Payload:**
  ```json
  {
    "type": "TRIP_REVIEW_PROMPT",
    "target_id": "<trip_id>",
    "sender_id": "<host_id>",
    "sender_name": "<host_name>",
    "sender_avatar": "<host_avatar>"
  }
  ```

#### 6. Trip Review Prompt (For Host)
- **Trigger:** Automated worker fires after trip is completed (1 min post-completion).
- **Recipient:** Trip Host (`owner_id`).
- **Title:** `How was your fishing trip?`
- **Body:** `How was your trip '<trip_name>'? Rate and review your buddy anglers!`
- **Data Payload:**
  ```json
  {
    "type": "TRIP_REVIEW_PROMPT",
    "target_id": "<trip_id>",
    "sender_name": "Reel Circle"
  }
  ```

#### 7. New Review Received
- **Trigger:** An angler or host submits a review and rating for another member.
- **Recipient:** The reviewee (the user being rated).
- **Title:** `New Review Received!`
- **Body:** `<reviewer_name> gave you a <rating>-star review for trip '<trip_name>'.`
- **Data Payload:**
  ```json
  {
    "type": "SYSTEM",
    "target_id": "<trip_id>",
    "sender_id": "<reviewer_user_id>",
    "sender_name": "<reviewer_name>",
    "sender_avatar": "<reviewer_avatar>"
  }
  ```

---

### Category B: Community & Social Feed

#### 8. New Post Reaction
- **Trigger:** Someone likes or reacts (`like`, `love`, `celebrate`, `haha`) to a user's post.
- **Recipient:** Post author.
- **Title:** `New Post Reaction`
- **Body:** `<sender_name> reacted (<reaction_type>) to your post.`
- **Data Payload:**
  ```json
  {
    "type": "REACTION",
    "target_id": "<post_id>",
    "sender_id": "<reactor_id>",
    "sender_name": "<reactor_name>",
    "sender_avatar": "<reactor_avatar>"
  }
  ```

#### 9. New Comment on Post
- **Trigger:** Someone comments on a user's post.
- **Recipient:** Post author.
- **Title:** `New Comment`
- **Body:** `<sender_name> commented on your post: "<snippet>"`
- **Data Payload:**
  ```json
  {
    "type": "COMMENT",
    "target_id": "<post_id>",
    "comment_id": "<comment_id>",
    "sender_id": "<commenter_id>",
    "sender_name": "<commenter_name>",
    "sender_avatar": "<commenter_avatar>"
  }
  ```

#### 10. New Comment Reaction
- **Trigger:** Someone reacts to a user's comment.
- **Recipient:** Comment author.
- **Title:** `New Comment Reaction`
- **Body:** `<sender_name> reacted (<reaction_type>) to your comment.`
- **Data Payload:**
  ```json
  {
    "type": "REACTION",
    "target_id": "<post_id_or_comment_id>",
    "comment_id": "<comment_id>",
    "sender_id": "<reactor_id>",
    "sender_name": "<reactor_name>"
  }
  ```

#### 11. New Follower
- **Trigger:** An angler follows another user.
- **Recipient:** The followed user.
- **Title:** `New Follower`
- **Body:** `<sender_name> started following you.`
- **Data Payload:**
  ```json
  {
    "type": "FOLLOW",
    "target_id": "<follower_user_id>",
    "sender_id": "<follower_user_id>",
    "sender_name": "<follower_name>",
    "sender_avatar": "<follower_avatar>"
  }
  ```

---

### Category C: Direct Messaging (Chat)

#### 12. New Direct Chat Message
- **Trigger:** A 1-to-1 message or photo is sent.
- **Recipient:** The chat partner / recipient.
- **Title:** `New Message from <sender_name>`
- **Body:** Message preview text or `[Photo]`
- **Data Payload:**
  ```json
  {
    "type": "MESSAGE",
    "target_id": "<sender_user_id>",
    "sender_id": "<sender_user_id>",
    "sender_name": "<sender_name>",
    "sender_avatar": "<sender_avatar>"
  }
  ```

---

### Category D: Marine Hazards & GPS Proximity Alerts

#### 13. Hazard Ahead (Moving User)
- **Trigger:** Angler moves within 0.25 miles of an active hazard/warning pin.
- **Recipient:** Moving angler.
- **Title:** `⚠️ <Category> Alert Ahead!`
- **Body:** `Caution: '<pin_title>' is <distance> ahead of your current location.`
- **Data Payload:**
  ```json
  {
    "type": "SYSTEM",
    "target_id": "<pin_id>",
    "sender_id": "<pin_creator_id>"
  }
  ```

#### 14. Hazard Dropped Nearby (New Pin)
- **Trigger:** An angler drops a new hazard pin near active users (within 0.25 miles).
- **Recipient:** Nearby active anglers.
- **Title:** `⚠️ <Category> Alert Ahead!`
- **Body:** `A '<pin_title>' report was dropped <distance> from your location.`
- **Data Payload:**
  ```json
  {
    "type": "SYSTEM",
    "target_id": "<pin_id>",
    "sender_id": "<reporter_user_id>"
  }
  ```

---

### Category E: Account & Identity Verification

#### 15. Email Verified (Welcome)
- **Trigger:** User completes OTP email verification.
- **Recipient:** Verifying user.
- **Title:** `Email Verified`
- **Body:** `Your email has been verified successfully!`

#### 16. Identity Verification Approved
- **Trigger:** Admin approves user ID document.
- **Recipient:** Applicant user.
- **Title:** `Identity Verification Approved`
- **Body:** `Your identity verification request has been approved by admin!`
- **Data Payload:**
  ```json
  {
    "type": "SYSTEM",
    "target_id": "<verification_id>"
  }
  ```

#### 17. Identity Verification Rejected
- **Trigger:** Admin rejects user ID document.
- **Recipient:** Applicant user.
- **Title:** `Identity Verification Rejected`
- **Body:** `Your identity verification request was rejected. Reason: <rejection_reason>`
- **Data Payload:**
  ```json
  {
    "type": "SYSTEM",
    "target_id": "<verification_id>"
  }
  ```

---

### Category F: Customer Support (CMS)

#### 18. Support Ticket Reply
- **Trigger:** Admin responds to a support ticket.
- **Recipient:** User who submitted the ticket.
- **Title:** `Support Ticket Reply`
- **Body:** `Admin replied to your support ticket: "<reply_snippet>"`
- **Data Payload:**
  ```json
  {
    "type": "SUPPORT_TICKET",
    "target_id": "<ticket_id>",
    "sender_id": "admin",
    "sender_name": "Support Team"
  }
  ```

---

### Category G: Admin Alerts (Sent to Admin Team)

#### 19. New User Onboarded
- **Trigger:** A new user completes onboarding steps.
- **Recipient:** All users with `role="Admin"`.
- **Title:** `New User Onboarded`
- **Body:** `User '<full_name>' (<username>) has successfully completed onboarding.`

#### 20. New Verification Submitted
- **Trigger:** A user submits an ID document for verification.
- **Recipient:** All users with `role="Admin"`.
- **Title:** `New Verification Request`
- **Body:** `User '<display_name>' has submitted an identity verification request for review.`

---

## 4. Mobile Integration Checklist for App Developers

1. **OneSignal SDK Initialization:**
   Initialize OneSignal in your React Native / Flutter / Native app entry point with `ONESIGNAL_APP_ID`.
2. **User Identity Linking:**
   When the user logs in, call:
   ```javascript
   OneSignal.login(userId); // or OneSignal.setExternalUserId(userId)
   ```
   And send `OneSignal.User.pushSubscription.id` or `OneSignal.getDeviceState().userId` to the backend auth/profile API.
3. **Notification Click Listener (Deep Linking):**
   ```javascript
   OneSignal.Notifications.addEventListener('click', (event) => {
     const data = event.notification.additionalData;
     if (!data) return;

     switch (data.type) {
       case 'TRIP_REVIEW_PROMPT':
         navigation.navigate('TripReviewsScreen', { tripId: data.target_id });
         break;
       case 'MESSAGE':
         navigation.navigate('ChatScreen', { recipientId: data.sender_id });
         break;
       case 'COMMENT':
       case 'REACTION':
         navigation.navigate('PostDetailScreen', { postId: data.target_id });
         break;
       case 'FOLLOW':
         navigation.navigate('UserProfileScreen', { userId: data.target_id });
         break;
       case 'SUPPORT_TICKET':
         navigation.navigate('SupportTicketScreen', { ticketId: data.target_id });
         break;
       default:
         if (data.target_id) {
           // Fallback to trip or hazard navigation
         }
     }
   });
   ```
4. **Foreground Notifications:**
   In-app bell notifications and real-time updates are simultaneously emitted via **WebSocket** (`ws://.../ws/notifications`). If the app is foregrounded, you can display custom in-app banners using WebSocket data.
