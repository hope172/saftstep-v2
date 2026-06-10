import math
import sys
import os

# Append the workspace folder to import data
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from data import LOCATIONS, SHELTER_DATABASE

def calculate_recommendations(disaster, condition, companion, transport, start_location_key, active_overrides, live_occupancies=None):
    user_loc = LOCATIONS[start_location_key]
    
    scored = []
    for s_orig in SHELTER_DATABASE:
        s = s_orig.copy()
        
        # Apply live occupancies or overrides
        if live_occupancies and s["id"] in live_occupancies:
            s["occupancy"] = live_occupancies[s["id"]]
            
        if active_overrides.get("obama_full") and s["id"] == 1:
            s["occupancy"] = s["capacity"]
        if active_overrides.get("kyunghee_full") and s["id"] == 5:
            s["occupancy"] = s["capacity"]
            
        score = 100
        
        # 1. Proximity from USER_LOCATION
        dx = s["x"] - user_loc["x"]
        dy = s["y"] - user_loc["y"]
        distance = math.sqrt(dx * dx + dy * dy)
        score -= distance * 0.9
        
        # 2. Crowd penalty
        occ = s["occupancy"] / s["capacity"]
        if occ >= 0.98:
            score -= 100
        elif occ >= 0.85:
            score -= 35
        elif occ >= 0.60:
            score -= 12
        elif occ < 0.45:
            score += 15
            
        # 3. Disaster-specific rules
        if disaster == "flood":
            if s["id"] in [4, 6]:
                score -= 120
            if s["id"] == 2:
                score -= 25
            if s["id"] in [1, 3, 5]:
                score += 15
        elif disaster == "earthquake":
            if s["id"] == 1:
                score += 25
            if s["id"] == 5:
                score += 30
            if s["id"] in [4, 6]:
                score += 20
            if s["id"] == 3:
                score -= 20
        elif disaster == "wildfire":
            if s["id"] == 3:
                score -= 110
            if s["id"] == 5:
                score -= 30
            if s["id"] in [2, 4, 6]:
                score += 20
        elif disaster == "snow":
            if s["id"] in [1, 3, 5]:
                score += 15
            if s["id"] in [4, 6]:
                score -= 20
                
        # 4. Demographic boosts
        if condition == "disabled":
            if "wheelchair" in s["facilities"]:
                score += 50
            else:
                score -= 60
        elif condition == "pregnant":
            if "medical_center" in s["facilities"]:
                score += 30
            if "infant_care" in s["facilities"]:
                score += 20
        elif condition == "elderly":
            if "medical_center" in s["facilities"]:
                score += 25
            if "wheelchair" in s["facilities"]:
                score += 15
        elif condition == "child":
            if "infant_care" in s["facilities"]:
                score += 25
                
        # 5. Companion boosts
        if companion == "with_pet":
            if "pet_friendly" in s["facilities"]:
                score += 40
            else:
                score -= 30
        if companion == "with_elderly" and "medical_center" in s["facilities"]:
            score += 20
        if companion == "with_child" and "infant_care" in s["facilities"]:
            score += 20
            
        final_score = max(0, round(score))
        
        # Resolve route usability
        by_loc = s["routesByLocation"].get(start_location_key, {})
        route_data = by_loc.get(disaster, {})
        
        is_unusable = False
        dist_meters = round(distance * 11)
        if route_data:
            is_unusable = (route_data.get("timeFoot") == 999)
            
        scored.append({
            "id": s["id"],
            "name": s["name"],
            "finalScore": final_score,
            "isUnusable": is_unusable,
            "distance": dist_meters,
            "occupancyRate": round(occ * 100)
        })
        
    # Sort
    scored.sort(key=lambda x: x["finalScore"], reverse=True)
    return [s for s in scored if not s["isUnusable"]][:3]

# Run regression test
if __name__ == '__main__':
    print("Running regression test...")
    # Inputs: disaster=flood, condition=child, companion=with_child, transport=car, location=hufs_gate
    results = calculate_recommendations(
        disaster="flood",
        condition="child",
        companion="with_child",
        transport="car",
        start_location_key="hufs_gate",
        active_overrides={}
    )
    
    print("TOP 3 Recommendations:")
    for i, r in enumerate(results):
        print(f"Rank {i+1}: {r['name']} - Score: {r['finalScore']}, Dist: {r['distance']}m, Occ: {r['occupancyRate']}%")
        
    # Assert Rank #1 is 이문1동 주민센터 (ID: 3)
    assert len(results) > 0, "No recommendations returned!"
    rank1 = results[0]
    assert rank1["id"] == 3, f"Expected Rank 1 to be 이문1동 주민센터 (ID: 3), got {rank1['name']} (ID: {rank1['id']})"
    
    # Assert score is 149 +- 1
    score = rank1["finalScore"]
    print(f"Verified: Rank 1 is {rank1['name']} with score {score}")
    assert abs(score - 149) <= 1, f"Expected score to be 149 +- 1, got {score}"
    
    # Assert life_threat detection
    print("Running life_threat detection test...")
    def check_life_threat(msg):
        # Fallback keyword logic
        return any(k in msg.lower() for k in ["의식", "살려", "갇", "쓸려", "숨", "호흡", "부상", "다쳤", "심정지", "쓰러", "질식"])
        
    # Test cases:
    # 1. Genuine danger
    assert check_life_threat("물에 휩쓸려가고 있어요 살려주세요") == True, "Should detect life threat for swept away / help"
    assert check_life_threat("의식을 잃은 사람이 있습니다") == True, "Should detect life threat for unconscious"
    assert check_life_threat("건물 지하에 갇혔어요") == True, "Should detect life threat for trapped"
    assert check_life_threat("숨을 쉴 수가 없어요 질식할 것 같습니다") == True, "Should detect life threat for choking"
    
    # 2. Profanity or regular panic
    assert check_life_threat("아 씨발 물 차오르는데 어떡함 진짜 좆같네") == False, "Should NOT detect life threat for profanity alone"
    assert check_life_threat("지진 나서 너무 무서워요 어쩌죠") == False, "Should NOT detect life threat for general fear/panic"
    assert check_life_threat("대피소 어디로 가야 하나요?") == False, "Should NOT detect life threat for normal questions"
    
    print("SUCCESS: Life threat detection tests passed!")
    print("SUCCESS: All regression tests passed successfully!")
