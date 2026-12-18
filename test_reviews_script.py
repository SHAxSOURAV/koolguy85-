import requests
import json
import time
from pymongo import MongoClient

API_URL = "http://127.0.0.1:7776/api/v1"
DB_URL = "mongodb+srv://new_user_0:Q70h3dmIcznI8hrr@cluster0.f5qcyev.mongodb.net/?appName=Cluster0"

client = MongoClient(DB_URL)
db = client['marine_navigation']

def register_and_verify(email, password="Password123@"):
    res = requests.post(f"{API_URL}/auth/signup", json={
        "email": email,
        "password": password,
        "confirm_password": password,
        "is_agree": True
    })
    
    if res.status_code == 400 and ("already exists" in res.text or "already registered" in res.text):
        print(f"User {email} already exists. Attempting login...")
        login_res = requests.post(f"{API_URL}/auth/signin", json={
            "email": email,
            "password": password
        })
        if login_res.status_code == 200:
            token = login_res.json()['access_token']
            user_id = login_res.json().get('user', {}).get('id', '')
            db['users'].update_one({"email": email}, {"$set": {
                "is_identity_verified": True,
                "is_subscription_active": True
            }})
            return token, user_id
        else:
            print("Login failed", login_res.text)
            return None, None

    if res.status_code != 201:
        print("Signup failed:", res.text)
    res.raise_for_status()
    
    time.sleep(1)
    # Fetch OTP directly from MongoDB since it's hidden in the API response
    user_doc = None
    for _ in range(5):
        user_doc = db['users'].find_one({"email": email})
        if user_doc and 'otp_code' in user_doc:
            break
        time.sleep(1)
            
    if not user_doc or 'otp_code' not in user_doc:
        print(f"Could not find OTP for email: {email}")
        raise Exception(f"OTP not found in DB for {email}")
        
    otp = str(user_doc['otp_code'])
    
    # We also mark them verified and subscribed here since we have the DB connection
    db['users'].update_one({"email": email}, {"$set": {
        "is_identity_verified": True,
        "is_subscription_active": True
    }})
    
    verify_res = requests.post(f"{API_URL}/auth/verify-email", json={
        "email": email,
        "otp": otp
    })
    if verify_res.status_code != 200:
        print("Verify failed:", verify_res.text)
    verify_res.raise_for_status()
    token = verify_res.json()['access_token']
    
    user_id = str(user_doc['_id'])
    
    return token, user_id

def create_trip(token, name):
    headers = {"Authorization": f"Bearer {token}"}
    files = {
        'file': ('dummy.jpg', b'dummy content', 'image/jpeg')
    }
    data = {
        "trip_name": name,
        "water_type": "fresh",
        "fishing_from": "land",
        "required_skill_level": "all",
        "description": f"Description for {name}",
        "date": "2026-10-10",
        "time": "08:00 AM",
        "open_spots": 10,
        "city": "Test City",
        "state": "TS",
        "meeting_address": "123 Test St"
    }
    res = requests.post(f"{API_URL}/trips", headers=headers, data=data, files=files)
    if res.status_code != 201:
        print("Create trip failed", res.text)
    res.raise_for_status()
    return res.json()['id']

def join_trip(token, trip_id):
    headers = {"Authorization": f"Bearer {token}"}
    res = requests.post(f"{API_URL}/trips/{trip_id}/join-requests", headers=headers)
    if res.status_code != 200:
        print("Join trip failed", res.text)
    res.raise_for_status()
    return res.json()['id']

def get_join_requests(token, trip_id):
    headers = {"Authorization": f"Bearer {token}"}
    res = requests.get(f"{API_URL}/trips/{trip_id}/join-requests", headers=headers)
    res.raise_for_status()
    data = res.json()
    if 'data' in data:
        return data['data']
    elif 'items' in data:
        return data['items']
    return data

def approve_join_request(token, trip_id, request_id):
    headers = {"Authorization": f"Bearer {token}"}
    data = {"status": "accepted"}
    res = requests.patch(f"{API_URL}/trips/{trip_id}/join-requests/{request_id}", headers=headers, json=data)
    if res.status_code != 200:
        print("Approve join failed", res.text)
    res.raise_for_status()

def mark_trip_completed(token, trip_id):
    headers = {"Authorization": f"Bearer {token}"}
    res = requests.patch(f"{API_URL}/trips/{trip_id}/complete", headers=headers)
    if res.status_code != 200:
        print("Complete trip failed", res.text)
    res.raise_for_status()

def leave_review(token, trip_id, rating, review_text, reviewee_id=None):
    headers = {"Authorization": f"Bearer {token}"}
    data = {
        "rating": rating,
        "review_text": review_text
    }
    if reviewee_id:
        data["reviewee_user_id"] = reviewee_id
    res = requests.post(f"{API_URL}/trips/{trip_id}/reviews", headers=headers, json=data)
    if res.status_code != 201:
        pass
    return res

def get_profile_reviews(token, review_type="all"):
    headers = {"Authorization": f"Bearer {token}"}
    res = requests.get(f"{API_URL}/profile/reviews?review_type={review_type}", headers=headers)
    res.raise_for_status()
    return res.json()

def main():
    print("Creating 20 users...")
    users = []
    for i in range(20):
        email = f"review_tester_{i}@yopmail.com"
        token, uid = register_and_verify(email)
        users.append({"email": email, "token": token, "id": uid})
        print(f"Created user {i}: {email}")
        time.sleep(0.5)
        
    host1 = users[0]
    buddies1 = users[1:10]
    
    host2 = users[10]
    buddies2 = users[11:20]
    
    print("\nHost 1 creates a trip and buddies join...")
    trip1_id = create_trip(host1['token'], "Trip by Host 1")
    print(f"Trip 1 ID: {trip1_id}")
    
    for b in buddies1:
        join_trip(b['token'], trip1_id)
        time.sleep(0.5)
        
    requests1 = get_join_requests(host1['token'], trip1_id)
    for req in requests1:
        print("Join request object:", req)
        req_id = req.get('request_id')
        approve_join_request(host1['token'], trip1_id, req_id)
        time.sleep(0.5)
        
    print("Host 1 completes the trip.")
    mark_trip_completed(host1['token'], trip1_id)
    
    print("\nHost 2 creates a trip and buddies join...")
    trip2_id = create_trip(host2['token'], "Trip by Host 2")
    print(f"Trip 2 ID: {trip2_id}")
    
    for b in buddies2:
        join_trip(b['token'], trip2_id)
        time.sleep(0.5)
        
    requests2 = get_join_requests(host2['token'], trip2_id)
    for req in requests2:
        req_id = req.get('request_id')
        approve_join_request(host2['token'], trip2_id, req_id)
        time.sleep(0.5)
        
    print("Host 2 completes the trip.")
    mark_trip_completed(host2['token'], trip2_id)
    
    print("\n--- Leaving Reviews ---")
    print("Buddies of Host 1 are reviewing Host 1...")
    for i, b in enumerate(buddies1):
        rating = 5.0 if i % 2 == 0 else 4.0
        leave_review(b['token'], trip1_id, rating, f"Great host {i}")
        time.sleep(0.5)
        
    print("Host 1 is reviewing buddies...")
    for i, b in enumerate(buddies1):
        rating = 3.0 if i % 2 == 0 else 4.0
        leave_review(host1['token'], trip1_id, rating, f"Good buddy {i}", reviewee_id=b['id'])
        time.sleep(0.5)

    print("Buddies of Host 2 are reviewing Host 2...")
    for i, b in enumerate(buddies2):
        rating = 4.5
        leave_review(b['token'], trip2_id, rating, f"Nice host {i}")
        time.sleep(0.5)
        
    print("Host 2 is reviewing buddies...")
    for i, b in enumerate(buddies2):
        rating = 5.0
        leave_review(host2['token'], trip2_id, rating, f"Excellent buddy {i}", reviewee_id=b['id'])
        time.sleep(0.5)
        
    print("\n--- Reports ---")
    h1_reviews = get_profile_reviews(host1['token'])
    print(f"Host 1 (User 0) Reviews Report:")
    print(json.dumps(h1_reviews, indent=2))
    
    h2_reviews = get_profile_reviews(host2['token'])
    print(f"Host 2 (User 10) Reviews Report:")
    print(json.dumps(h2_reviews, indent=2))
    
    b1_reviews = get_profile_reviews(buddies1[0]['token'])
    print(f"Buddy 1 (User 1) Reviews Report:")
    print(json.dumps(b1_reviews, indent=2))

    b2_reviews = get_profile_reviews(buddies2[0]['token'])
    print(f"Buddy 11 (User 11) Reviews Report:")
    print(json.dumps(b2_reviews, indent=2))

if __name__ == "__main__":
    main()
