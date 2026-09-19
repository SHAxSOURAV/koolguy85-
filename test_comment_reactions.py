import json
import urllib.request
import urllib.error

TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI2YTZlZGIxMzRkYjliNmI3YjMzYzI3NGIiLCJyb2xlIjoiVXNlciIsInR5cGUiOiJhY2Nlc3MiLCJleHAiOjE3OTA0MDYyMTIsImlhdCI6MTc4OTgwNjI3Mn0.69H5ufBCHj10SALPDjHT_JBv7EOt8xODkC9spzfCzjs"
HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json",
    "Accept": "application/json",
}

def api_request(url, method="GET", body=None):
    data = json.dumps(body).encode("utf-8") if body else None
    req = urllib.request.Request(url, data=data, headers=HEADERS, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))

def test_comment_dislike_and_reactions():
    comment_id = "6aac17f27035a25edea85c0e"
    print(f"=== Testing Comment Reaction Logic for Comment {comment_id} ===")

    # Step 0: Ensure comment starts clean (unreact if any)
    api_request(f"http://localhost:7776/api/v1/posts/comments/{comment_id}/react", method="PATCH", body={"reaction_type": "unreact"})

    # Step 1: React with "unlike" -> should set reaction to "dislike"
    print("\n--- 1. PATCH with 'unlike' (should record as 'dislike') ---")
    status, res = api_request(f"http://localhost:7776/api/v1/posts/comments/{comment_id}/react", method="PATCH", body={"reaction_type": "unlike"})
    print(f"Status {status}: {json.dumps(res, indent=2)}")
    assert status == 200, f"Expected 200, got {status}: {res}"
    assert res["is_liked"] is False, f"Expected is_liked False, got {res['is_liked']}"
    assert res["is_disliked"] is True, f"Expected is_disliked True, got {res['is_disliked']}"
    assert res["user_reaction"] == "dislike", f"Expected user_reaction 'dislike', got {res['user_reaction']}"
    assert res["dislikes_count"] >= 1, f"Expected dislikes_count >= 1, got {res['dislikes_count']}"
    assert res["reaction_counts"]["dislike"] >= 1, f"Expected dislike count >= 1"

    # Step 2: PATCH with "unlike" again -> same reaction toggles off (unreacts)
    print("\n--- 2. PATCH with 'unlike' again (should toggle off / unreact) ---")
    status, res = api_request(f"http://localhost:7776/api/v1/posts/comments/{comment_id}/react", method="PATCH", body={"reaction_type": "unlike"})
    print(f"Status {status}: {json.dumps(res, indent=2)}")
    assert status == 200
    assert res["is_liked"] is False
    assert res["is_disliked"] is False
    assert res["user_reaction"] is None
    assert res["reaction_counts"]["dislike"] == 0
    assert res["message"] == "Reaction removed"

    # Step 3: React with "dislike" directly
    print("\n--- 3. PATCH with 'dislike' directly ---")
    status, res = api_request(f"http://localhost:7776/api/v1/posts/comments/{comment_id}/react", method="PATCH", body={"reaction_type": "dislike"})
    print(f"Status {status}: {json.dumps(res, indent=2)}")
    assert status == 200
    assert res["is_liked"] is False
    assert res["is_disliked"] is True
    assert res["user_reaction"] == "dislike"
    assert res["dislikes_count"] == 1

    # Step 4: Switch to "like"
    print("\n--- 4. PATCH with 'like' (should switch from dislike to like) ---")
    status, res = api_request(f"http://localhost:7776/api/v1/posts/comments/{comment_id}/react", method="PATCH", body={"reaction_type": "like"})
    print(f"Status {status}: {json.dumps(res, indent=2)}")
    assert status == 200
    assert res["is_liked"] is True
    assert res["is_disliked"] is False
    assert res["user_reaction"] == "like"
    assert res["likes_count"] >= 1
    assert res["dislikes_count"] == 0
    assert res["reaction_counts"]["dislike"] == 0
    assert res["reaction_counts"]["like"] >= 1

    # Step 5: Click "like" again -> toggle off
    print("\n--- 5. PATCH with 'like' again (should toggle off) ---")
    status, res = api_request(f"http://localhost:7776/api/v1/posts/comments/{comment_id}/react", method="PATCH", body={"reaction_type": "like"})
    print(f"Status {status}: {json.dumps(res, indent=2)}")
    assert status == 200
    assert res["is_liked"] is False
    assert res["is_disliked"] is False
    assert res["user_reaction"] is None
    assert res["message"] == "Reaction removed"

    # Step 6: Test other reactions: love, fire, haha
    print("\n--- 6. Test love -> fire -> haha -> unreact ---")
    _, res_love = api_request(f"http://localhost:7776/api/v1/posts/comments/{comment_id}/react", method="PATCH", body={"reaction_type": "love"})
    assert res_love["is_liked"] is True
    assert res_love["user_reaction"] == "love"

    _, res_fire = api_request(f"http://localhost:7776/api/v1/posts/comments/{comment_id}/react", method="PATCH", body={"reaction_type": "fire"})
    assert res_fire["is_liked"] is True
    assert res_fire["user_reaction"] == "fire"
    assert res_fire["reaction_counts"]["love"] == 0

    _, res_haha = api_request(f"http://localhost:7776/api/v1/posts/comments/{comment_id}/react", method="PATCH", body={"reaction_type": "haha"})
    assert res_haha["is_liked"] is True
    assert res_haha["user_reaction"] == "haha"

    # Step 7: Test GET /comments/{comment_id}/reactions endpoint
    print("\n--- 7. GET /comments/{comment_id}/reactions detail breakdown ---")
    status, detail = api_request(f"http://localhost:7776/api/v1/posts/comments/{comment_id}/reactions")
    print(f"Status {status}: {json.dumps(detail, indent=2)}")
    assert status == 200
    assert detail["is_liked"] is True
    assert detail["is_disliked"] is False
    assert detail["user_reaction"] == "haha"
    assert "dislike" in detail["reaction_counts"]
    assert "dislikes_count" in detail

    # Step 8: Clean up by sending "unreact"
    print("\n--- 8. Explicit 'unreact' ---")
    status, res = api_request(f"http://localhost:7776/api/v1/posts/comments/{comment_id}/react", method="PATCH", body={"reaction_type": "unreact"})
    assert status == 200
    assert res["is_liked"] is False
    assert res["is_disliked"] is False
    assert res["user_reaction"] is None
    assert res["message"] == "Reaction removed"

    print("\nALL COMMENT REACTION AND TOGGLE TESTS PASSED 100%!")

if __name__ == "__main__":
    test_comment_dislike_and_reactions()
