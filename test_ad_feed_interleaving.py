import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from app.services.feed_ranking_service import FeedRankingService
from app.services.post_service import PostService
from app.services.advertisement_service import AdvertisementService

async def run_tests():
    feed_service = FeedRankingService()
    post_service = PostService()
    ad_service = AdvertisementService()

    active_ads = [
        {"id": "ad_1", "title": "Nike Fishing Boots", "banner_url": "https://example.com/ad1.jpg", "redirect_url": "https://example.com/ad1"},
        {"id": "ad_2", "title": "Shimano Reel", "banner_url": "https://example.com/ad2.jpg", "redirect_url": "https://example.com/ad2"},
        {"id": "ad_3", "title": "Garmin Fishfinder", "banner_url": "https://example.com/ad3.jpg", "redirect_url": "https://example.com/ad3"},
    ]

    mock_db = MagicMock()

    print("=== TEST 1: Page-by-page fetching with size=10, interval=12 ===")
    with patch.object(feed_service, "get_ad_settings", new_callable=AsyncMock) as mock_settings, \
         patch("app.services.advertisement_service.advertisement_service.get_active_advertisements", new_callable=AsyncMock) as mock_get_ads:

        mock_settings.return_value = {
            "ad_feed_interval": 12,
            "is_ad_enabled": True,
            "max_ads_per_page": None,
        }
        mock_get_ads.return_value = active_ads

        # Page 1: posts 1..10 (offset=0) -> No milestone (12 not reached)
        posts_p1 = [{"id": f"p_{i}"} for i in range(1, 11)]
        res_p1 = await feed_service.interleave_feed_advertisements(mock_db, posts_p1, start_offset=0)
        assert len(res_p1["injected_advertisements"]) == 0
        print("PASS: Page 1 (offset=0): 0 ads (Milestone 12 not yet reached)")

        # Page 2: posts 11..20 (offset=10) -> Post 12 reached! Ad 1 expected.
        posts_p2 = [{"id": f"p_{i}"} for i in range(11, 21)]
        res_p2 = await feed_service.interleave_feed_advertisements(mock_db, posts_p2, start_offset=10)
        assert len(res_p2["injected_advertisements"]) == 1
        ad_p2 = res_p2["injected_advertisements"][0]
        assert ad_p2["id"] == "ad_1"
        assert ad_p2["insert_after_post_index"] == 12
        assert ad_p2["insert_after_slice_index"] == 2
        print("PASS: Page 2 (offset=10): Ad 1 injected after post #12 (slice index 2)")

        # Page 5: posts 41..50 (offset=40) -> Post 48 reached! REPEAT Ad 1!
        posts_p5 = [{"id": f"p_{i}"} for i in range(41, 51)]
        res_p5 = await feed_service.interleave_feed_advertisements(mock_db, posts_p5, start_offset=40)
        assert len(res_p5["injected_advertisements"]) == 1
        ad_p5 = res_p5["injected_advertisements"][0]
        assert ad_p5["id"] == "ad_1"
        assert ad_p5["insert_after_post_index"] == 48
        print("PASS: Page 5 (offset=40): REPEAT Ad 1 successfully looped after post #48!")

    print("\n=== TEST 2: Single large batch (60 posts) with interval=12 ===")
    with patch.object(feed_service, "get_ad_settings", new_callable=AsyncMock) as mock_settings, \
         patch("app.services.advertisement_service.advertisement_service.get_active_advertisements", new_callable=AsyncMock) as mock_get_ads:

        mock_settings.return_value = {
            "ad_feed_interval": 12,
            "is_ad_enabled": True,
            "max_ads_per_page": None,
        }
        mock_get_ads.return_value = active_ads

        posts_all = [{"id": f"p_{i}"} for i in range(1, 61)]
        res_all = await feed_service.interleave_feed_advertisements(mock_db, posts_all, start_offset=0)
        injected = res_all["injected_advertisements"]
        assert len(injected) == 5
        assert [ad["id"] for ad in injected] == ["ad_1", "ad_2", "ad_3", "ad_1", "ad_2"]
        assert [ad["insert_after_post_index"] for ad in injected] == [12, 24, 36, 48, 60]
        print(f"PASS: 60 posts generated 5 ads in exact sequence: {[ad['id'] for ad in injected]}")

    print("\n=== TEST 3: SPONSORED ADS ENABLE TOGGLE CHECK ===")
    # 3A: Toggle is OFF (is_ad_enabled = False)
    with patch.object(feed_service, "get_ad_settings", new_callable=AsyncMock) as mock_settings, \
         patch("app.services.advertisement_service.advertisement_service.get_active_advertisements", new_callable=AsyncMock) as mock_get_ads:

        mock_settings.return_value = {
            "ad_feed_interval": 12,
            "is_ad_enabled": False,
            "max_ads_per_page": None,
        }
        mock_get_ads.return_value = active_ads

        posts = [{"id": f"p_{i}"} for i in range(1, 61)]
        res_disabled = await feed_service.interleave_feed_advertisements(mock_db, posts, start_offset=0)
        assert len(res_disabled["injected_advertisements"]) == 0
        assert res_disabled["is_ad_enabled"] is False
        print("PASS 3A: Interleaving when toggle is OFF -> injected_advertisements is EMPTY.")

        # Test standalone random ad banner when toggle is OFF
        with patch("app.services.feed_ranking_service.feed_ranking_service.get_ad_settings", new_callable=AsyncMock) as mock_global_settings, \
             patch.object(ad_service, "get_active_advertisements", new_callable=AsyncMock) as mock_active:
            mock_global_settings.return_value = {"is_ad_enabled": False}
            mock_active.return_value = active_ads
            random_banner = await ad_service.get_random_active_advertisement(mock_db)
            assert random_banner is None, f"Expected None when ads disabled, got {random_banner}"
            print("PASS 3B: Standalone banner when toggle is OFF -> returns None.")

    # 3C: Toggle is ON (is_ad_enabled = True)
    with patch.object(feed_service, "get_ad_settings", new_callable=AsyncMock) as mock_settings, \
         patch("app.services.advertisement_service.advertisement_service.get_active_advertisements", new_callable=AsyncMock) as mock_get_ads:

        mock_settings.return_value = {
            "ad_feed_interval": 12,
            "is_ad_enabled": True,
            "max_ads_per_page": None,
        }
        mock_get_ads.return_value = active_ads

        posts = [{"id": f"p_{i}"} for i in range(1, 25)]
        res_enabled = await feed_service.interleave_feed_advertisements(mock_db, posts, start_offset=0)
        assert len(res_enabled["injected_advertisements"]) == 2
        assert res_enabled["is_ad_enabled"] is True
        print("PASS 3C: Interleaving when toggle is ON -> injected_advertisements correctly populated.")

        with patch("app.services.feed_ranking_service.feed_ranking_service.get_ad_settings", new_callable=AsyncMock) as mock_global_settings, \
             patch.object(ad_service, "get_active_advertisements", new_callable=AsyncMock) as mock_active:
            mock_global_settings.return_value = {"is_ad_enabled": True}
            mock_active.return_value = active_ads
            random_banner_on = await ad_service.get_random_active_advertisement(mock_db)
            assert random_banner_on is not None, "Expected banner when ads enabled, got None"
            print(f"PASS 3D: Standalone banner when toggle is ON -> returns banner '{random_banner_on['title']}'.")

    print("\nALL FEED & TOGGLE TESTS PASSED WITH 100% SUCCESS!")

if __name__ == "__main__":
    asyncio.run(run_tests())
