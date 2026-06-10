import streamlit as st
import textwrap
import random
import math
import json
from google import genai
from google.genai import types

# Import variables from data.py
from data import LOCATIONS, SHELTER_DATABASE, DANGER_ZONES, DISASTER_PRESETS, SAFETY_GUIDELINES

# ==========================================================================
# PAGE SETUP & STYLING
# ==========================================================================
st.set_page_config(
    page_title="SafeStep v3 — Disaster Decision Companion",
    page_icon="🛡️",
    layout="centered",
    initial_sidebar_state="expanded"
)

# Outlined Outfit font and sleek dark mode theme
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&family=Noto+Sans+KR:wght@300;400;700;900&display=swap');
    
    * {
        font-family: 'Outfit', 'Noto Sans KR', sans-serif;
    }
    
    /* Dark page background */
    .stApp { background-color: #0a0d14 !important; }

    /* Constrain main content to spacious desktop dashboard width */
    div[data-testid="stMainBlockContainer"] {
        max-width: 1200px !important;
        margin: 20px auto !important;
        background: #111827 !important;
        border-radius: 24px !important;
        border: 1px solid #2a2f3e !important;
        box-shadow: 0 20px 60px rgba(0,0,0,0.6) !important;
        padding: 30px 30px 120px 30px !important;
    }
    /* Also constrain the stMain section background */
    section[data-testid="stMain"] {
        background-color: #0a0d14 !important;
    }

    /* Disaster type & location buttons — match dark card style */
    div[data-testid="stButton"] > button {
        background: #1e2433 !important;
        color: white !important;
        border: 1px solid #2a3245 !important;
        border-radius: 12px !important;
        white-space: pre-line !important; /* respect newline characters in button labels */
    }
    div[data-testid="stButton"] > button:hover {
        background: #2a3245 !important;
        border-color: #e74c3c !important;
    }
    div[data-testid="stButton"] > button[kind="primary"] {
        background: #2a3245 !important;
        border: 2px solid #e74c3c !important;
    }

    /* Keep sidebar functional and styled dark */
    section[data-testid="stSidebar"] {
        background-color: #0b0f19 !important;
        border-right: 1px solid #1e293b !important;
    }

    /* Make the top Streamlit header transparent */
    header[data-testid="stHeader"] {
        background-color: transparent !important;
    }

    /* Constrain Streamlit chat input container inside the centered dashboard */
    div[data-testid="stChatInput"] {
        max-width: 1140px !important; /* 1200px minus 30px padding on both sides */
        width: 100% !important;
        left: 50% !important;
        transform: translateX(-50%) !important;
        background-color: #111827 !important;
        bottom: 20px !important;
        border-radius: 14px !important;
        border: 1px solid #2a2f3e !important;
        padding: 10px !important;
    }

    /* Ensure layout responsive on smaller screen dimensions */
    @media (max-width: 1200px) {
        div[data-testid="stChatInput"] {
            max-width: calc(100% - 60px) !important;
        }
    }
    @media (max-width: 768px) {
        div[data-testid="stMainBlockContainer"] {
            max-width: 100% !important;
            margin: 0 !important;
            border: none !important;
            border-radius: 0 !important;
            box-shadow: none !important;
            padding: 16px 16px 100px 16px !important;
        }
        div[data-testid="stChatInput"] {
            max-width: calc(100% - 32px) !important;
            left: 50% !important;
            transform: translateX(-50%) !important;
            bottom: 10px !important;
        }
    }
    
    /* Top Persistent Disclaimer Banner */
    .disclaimer-banner {
        background: linear-gradient(90deg, #ef4444 0%, #b91c1c 100%);
        color: white;
        padding: 8px 16px;
        text-align: center;
        font-weight: 800;
        font-size: 0.95rem;
        border-radius: 8px;
        margin-bottom: 16px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.2);
        animation: pulse-border 2s infinite;
    }
    
    /* Life Threat Warning Banner */
    .life-threat-banner {
        background: linear-gradient(90deg, #7f1d1d 0%, #ef4444 50%, #7f1d1d 100%);
        color: white;
        padding: 16px;
        text-align: center;
        font-weight: 900;
        font-size: 1.2rem;
        border-radius: 8px;
        margin-bottom: 20px;
        border: 3px solid #fca5a5;
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.5);
    }
    
    /* Cards */
    .shelter-card {
        background-color: #1e293b;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 16px;
        margin-bottom: 12px;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    .shelter-card:hover {
        transform: translateY(-2px);
        border-color: #475569;
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.3);
    }
    .shelter-card.selected {
        border-color: #3b82f6;
        background-color: #1e293b;
        box-shadow: 0 0 15px rgba(59, 130, 246, 0.25);
    }
    .shelter-card.unusable {
        border-color: #ef4444;
        background-color: rgba(239, 68, 68, 0.05);
        opacity: 0.7;
    }
    
    /* Badge styling */
    .badge-rank {
        display: inline-block;
        padding: 4px 8px;
        border-radius: 6px;
        font-size: 0.75rem;
        font-weight: 800;
        margin-bottom: 8px;
    }
    .badge-rank.rank-1 { background-color: #10b981; color: white; }
    .badge-rank.rank-2 { background-color: #f59e0b; color: white; }
    .badge-rank.rank-3 { background-color: #3b82f6; color: white; }
    .badge-rank.unusable { background-color: #ef4444; color: white; }
    
    .badge-score {
        float: right;
        font-size: 0.85rem;
        font-weight: 700;
        color: #38bdf8;
    }
    
    /* Progress bar */
    .progress-bar-bg {
        background-color: #334155;
        border-radius: 9999px;
        height: 6px;
        width: 100%;
        margin-top: 6px;
        overflow: hidden;
    }
    .progress-bar-fill {
        height: 100%;
        border-radius: 9999px;
    }
    .progress-green { background-color: #10b981; }
    .progress-orange { background-color: #f59e0b; }
    .progress-red { background-color: #ef4444; }
    
    /* Facility Tag */
    .facility-tag {
        display: inline-block;
        font-size: 0.7rem;
        padding: 2px 6px;
        background-color: #334155;
        border-radius: 4px;
        margin-right: 4px;
        margin-top: 4px;
        color: #cbd5e1;
    }
    .facility-tag.highlight {
        background-color: rgba(59, 130, 246, 0.2);
        border: 1px solid #3b82f6;
        color: #93c5fd;
    }
    
    /* Chat bubbles */
    .chat-bubble {
        padding: 12px 16px;
        border-radius: 12px;
        margin-bottom: 8px;
        max-width: 80%;
        font-size: 0.9rem;
        line-height: 1.4;
    }
    .chat-bubble.bot {
        background-color: #1e293b;
        color: #f8fafc;
        border: 1px solid #334155;
        align-self: flex-start;
    }
    .chat-bubble.user {
        background-color: #2563eb;
        color: white;
        align-self: flex-end;
        text-align: right;
    }
    
    @keyframes pulse-border {
        0% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.4); }
        70% { box-shadow: 0 0 0 10px rgba(239, 68, 68, 0); }
        100% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0); }
    }
</style>
""", unsafe_allow_html=True)

# ==========================================================================
# SESSION STATE INITIALIZATION
# ==========================================================================
if "occupancy_db" not in st.session_state:
    st.session_state.occupancy_db = {s["id"]: s["occupancy"] for s in SHELTER_DATABASE}

if "profile" not in st.session_state:
    st.session_state.profile = {"condition": "adult", "companion": "alone", "transport": "foot"}

if "disaster" not in st.session_state:
    st.session_state.disaster = "flood"

if "user_location_key" not in st.session_state:
    st.session_state.user_location_key = "hufs_gate"

if "phase" not in st.session_state:
    st.session_state.phase = "assess"  # assess | moving | arrived

if "current_plan" not in st.session_state:
    st.session_state.current_plan = {"target_shelter_id": None, "route_key": None}

if "messages" not in st.session_state:
    st.session_state.messages = []

if "overrides" not in st.session_state:
    st.session_state.overrides = {"flood_road": False, "station_collapse": False, "obama_full": False, "kyunghee_full": False, "building_danger": None}

if "last_decision" not in st.session_state:
    st.session_state.last_decision = {
        "decision": "none",
        "immediate_action": None,
        "life_threat": False,
        "needs_recompute": False
    }

# Active auto simulation state
if "auto_sim" not in st.session_state:
    st.session_state.auto_sim = False

if "custom_api_key" not in st.session_state:
    st.session_state.custom_api_key = ""

# Profile onboarding step - defaults to 3 (finished) to render dashboard immediately
if "onboard_step" not in st.session_state:
    st.session_state.onboard_step = 3  # 0: Condition, 1: Companion, 2: Transport, 3: Finished Onboard

# Initialize Google GenAI client (checks custom key first, then st.secrets)
client = None
try:
    api_key = st.session_state.custom_api_key.strip() or st.secrets.get("GEMINI_API_KEY", "").strip()
    if api_key:
        client = genai.Client(api_key=api_key)
except Exception as e:
    client = None

# ==========================================================================
# RULE-BASED FALLBACK (DEMO MODE BRAIN)
# ==========================================================================
def rule_based_brain(user_msg, current_disaster, current_profile):
    msg = user_msg.lower()
    
    # 2-1. 가는 길이 막혔어요
    if any(k in msg for k in ["가는 길이 막혔어요", "가는길이 막혔어요", "길이 막혔어요", "길이 막혀", "길 막혔", "길이 막", "앞이 막", "길 막", "막혀서", "못 가", "못가요"]):
        st.session_state.overrides["flood_road"] = True
        reply = "🚧 현재 대피 경로의 일부 구간이 침수나 붕괴 등으로 통제되었습니다. 해당 경로를 이용하는 대피소의 안전 점수를 하향 조정하고, 실시간으로 안전한 우회 대피 경로와 새로운 추천 대피소를 재계산합니다."
        return {
            "understood": {"disaster_type": current_disaster, "user_location": None, "severity": "high"},
            "decision": "evacuate_now",
            "immediate_action": "막힌 구간을 피해서 다른 우회 경로를 선택하십시오.",
            "life_threat": False,
            "needs_recompute": True,
            "recompute_params": {"mobility": None, "injury": False, "companions": None, "blocked": "flood_road"},
            "reply": reply
        }
        
    # 2-2. 의식 잃은 사람이 보여요
    if any(k in msg for k in ["의식 잃은 사람이 보여요", "의식 잃은 사람", "의식 잃은"]):
        reply = "🚨 심각한 인명 피해 위험이 감지되었습니다! 즉시 119 소방재난본부 또는 112 경찰청에 상황을 신고하여 전문 구조대원을 호출하십시오."
        return {
            "understood": {"disaster_type": current_disaster, "user_location": None, "severity": "critical"},
            "decision": "immediate_action",
            "immediate_action": "즉시 119에 전화로 인명 구조를 요청하십시오.",
            "life_threat": True,
            "needs_recompute": False,
            "recompute_params": {"mobility": None, "injury": False, "companions": None, "blocked": None},
            "reply": reply
        }
        
    # 2-3. 대피소 건물이 흔들렸어요
    if any(k in msg for k in ["대피소 건물이 흔들렸어요", "대피소 건물 흔들", "건물이 흔들", "건물 흔들", "건물 위험", "붕괴", "여기 흔들", "여기가 흔들", "대피소 무너", "대피소가 위험", "도착한 곳이 위험", "도착한 대피소"]):
        # Mark the currently selected shelter as dangerous (building_danger override)
        current_target = st.session_state.current_plan.get("target_shelter_id")
        if current_target:
            st.session_state.overrides["building_danger"] = current_target
        st.session_state.overrides["obama_full"] = True
        st.session_state.phase = "moving"
        reply = "🌋 대피소 건물의 위험이 감지되었습니다! 해당 대피소 내부는 안전하지 않으니 즉시 건물을 탈출하여 인근 야외 광장이나 다른 안전한 대피소로 이동하십시오. 추천 대피소 순위를 재계산합니다."
        return {
            "understood": {"disaster_type": current_disaster, "user_location": None, "severity": "critical"},
            "decision": "evacuate_now",
            "immediate_action": "대피소에서 나와 인근 안전 지역이나 다른 대피소로 대피하십시오.",
            "life_threat": False,
            "needs_recompute": True,
            "recompute_params": {"mobility": None, "injury": False, "companions": None, "blocked": "building_danger"},
            "reply": reply
        }

    # 2-4. 특정 대피소 통제/위험 접수 (예: "주민센터 가려는데 앞이 막혀서 못가요")
    detected_shelter_id = None
    if any(k in msg for k in ["주민센터", "주민 센타", "이문1동", "이문 1동"]):
        detected_shelter_id = 3
    elif any(k in msg for k in ["오바마", "오바마홀", "외대"]):
        detected_shelter_id = 1
    elif any(k in msg for k in ["이문초", "체육관"]):
        detected_shelter_id = 2
    elif any(k in msg for k in ["쌍용"]):
        detected_shelter_id = 4
    elif any(k in msg for k in ["경희대", "평화의전당"]):
        detected_shelter_id = 5
    elif any(k in msg for k in ["현대"]):
        detected_shelter_id = 6

    if detected_shelter_id and any(k in msg for k in ["막혔", "막혀", "못 가", "못가", "침수", "붕괴", "끊겼", "차단", "위험", "가득", "꽉", "만원"]):
        st.session_state.overrides["building_danger"] = detected_shelter_id
        if detected_shelter_id == 1:
            st.session_state.overrides["obama_full"] = True
        elif detected_shelter_id == 5:
            st.session_state.overrides["kyunghee_full"] = True
        
        st.session_state.phase = "moving"
        st.session_state.current_plan["target_shelter_id"] = None
        
        # Re-calculate
        new_recs = calculate_recommendations()
        new_best = next((r for r in new_recs if not r["isUnusable"]), None)
        if new_best:
            st.session_state.current_plan["target_shelter_id"] = new_best["id"]
        
        shelter_name = next((s["name"] for s in SHELTER_DATABASE if s["id"] == detected_shelter_id), "선택한 대피소")
        reply = f"🚧 대피소 '{shelter_name}'로 가는 길이나 대피소 자체가 위험/차단된 것으로 보고되었습니다. 해당 대피소의 접근을 제한하고, 새로운 1순위 대피소({new_best['name'] if new_best else '대안 대피소'})로 경로를 재계산하여 안내합니다."
        return {
            "understood": {"disaster_type": current_disaster, "user_location": None, "severity": "high"},
            "decision": "evacuate_now",
            "immediate_action": "위험한 대피소 경로를 피해서 다른 대안 대피소로 이동하십시오.",
            "life_threat": False,
            "needs_recompute": True,
            "recompute_params": {"mobility": None, "injury": False, "companions": None, "blocked": "building_danger"},
            "reply": reply
        }

    # 1. Detect life threat (Genuine danger/injury language only, NO profanity trigger)
    life_threat = any(k in msg for k in ["의식", "살려", "갇", "쓸려", "숨", "호흡", "부상", "다쳤", "심정지", "쓰러", "질식"])
    
    # 2. Detect recompute needs
    needs_recompute = False
    recompute_params = {"mobility": None, "injury": False, "companions": None, "blocked": None}
    
    # Mobility/transport Keywords
    if any(k in msg for k in ["차", "자동차", "차량", "운전"]):
        needs_recompute = True
        recompute_params["mobility"] = "car"
    elif any(k in msg for k in ["휠체어", "유모차", "보조기", "다리 불편"]):
        needs_recompute = True
        recompute_params["mobility"] = "wheelchair"
    elif any(k in msg for k in ["걸어", "도보", "뛰"]):
        needs_recompute = True
        recompute_params["mobility"] = "foot"
        
    # Injury Keywords
    if any(k in msg for k in ["다쳤", "피나", "부상", "뼈", "골절"]):
        needs_recompute = True
        recompute_params["injury"] = True
        
    # Companion Keywords
    if any(k in msg for k in ["개", "고양이", "반려", "펫", "동물", "애완"]):
        needs_recompute = True
        recompute_params["companions"] = "with_pet"
    elif any(k in msg for k in ["아기", "애기", "아이", "어린이", "자식"]):
        needs_recompute = True
        recompute_params["companions"] = "with_child"
    elif any(k in msg for k in ["할머니", "할아버지", "노인", "어르신", "부모", "엄마", "아빠"]):
        needs_recompute = True
        recompute_params["companions"] = "with_elderly"
        
    # Blocked paths / locations
    if any(k in msg for k in ["막혔", "침수", "못 가", "붕괴", "끊겼", "차단"]):
        needs_recompute = True
        if "이문로" in msg:
            recompute_params["blocked"] = "flood_road"
        elif "외대앞역" in msg or "역" in msg:
            recompute_params["blocked"] = "station_collapse"
            
    # Disaster Type detection
    understood_disaster = current_disaster
    if any(k in msg for k in ["지진", "흔들"]):
        understood_disaster = "earthquake"
    elif any(k in msg for k in ["홍수", "침수", "폭우", "물 차", "강수"]):
        understood_disaster = "flood"
    elif any(k in msg for k in ["산불", "화재", "불났"]):
        understood_disaster = "wildfire"
    elif any(k in msg for k in ["눈", "대설", "폭설", "빙판", "결빙", "한파"]):
        understood_disaster = "snow"
        
    # Location detection
    understood_location = None
    for loc_key, loc_val in LOCATIONS.items():
        if loc_val["short"] in msg or loc_val["name"] in msg:
            understood_location = loc_key
            
    # Decision stay-or-go
    decision = "evacuate_now"
    # Specific stay-or-go rules:
    # High-ground upper floor + severe outside flooding -> recommend shelter_in_place
    if current_disaster == "flood" and any(k in msg for k in ["고지대", "높은", "상층", "2층", "3층", "4층", "옥상", "실내", "방콕", "집안"]):
        decision = "shelter_in_place"
    elif any(k in msg for k in ["대기", "기다릴", "가만히", "있는 게 낫", "나가지 마"]):
        decision = "shelter_in_place"
    elif any(k in msg for k in ["갈까", "대피할", "나갈"]):
        decision = "evacuate_now"
        
    # Immediate Action guideline
    immediate_action = None
    if understood_disaster == "earthquake":
        immediate_action = "엘리베이터 금지, 계단으로 이동하며 가방 등으로 머리를 보호하십시오."
    elif understood_disaster == "flood":
        immediate_action = "지하 공간 절대 진입 금지, 침수 도로를 피하여 즉시 고지대로 이동하십시오."
    elif understood_disaster == "wildfire":
        immediate_action = "가스 밸브를 잠그고 젖은 수 towels/마스크로 코와 입을 막은 후 바람 반대 방향으로 대피하십시오."
    elif understood_disaster == "snow":
        immediate_action = "낙상 예방을 위해 주머니에서 손을 빼고, 제설이 신속히 이뤄진 대로변 보도를 이용하십시오."
        
    # Severity
    severity = "high"
    if life_threat:
        severity = "critical"
        
    # Response sentences
    if life_threat:
        reply = "⚠️ 긴급 구조 신호가 감지되었습니다. 즉시 119 소방 또는 112 경찰에 신고하여 주십시오! 안전을 위한 지원 안내를 백그라운드 대기 중입니다."
    elif decision == "shelter_in_place":
        reply = f"현재 위치의 외부 도로 침수나 낙석 위험이 심각할 경우 고층 실내 대기(대피)가 안전합니다. {DISASTER_PRESETS[understood_disaster]['tips'][0]} 수칙을 철저히 지키십시오."
    else:
        reply = f"신속하고 안전하게 이동할 수 있는 {understood_disaster}용 실시간 대피 경로와 대피소를 분석해 드리겠습니다. 지도를 확인하고 즉시 이동을 시작하십시오."
        
    return {
        "understood": {"disaster_type": understood_disaster, "user_location": understood_location, "severity": severity},
        "decision": decision,
        "immediate_action": immediate_action,
        "life_threat": life_threat,
        "needs_recompute": needs_recompute,
        "recompute_params": recompute_params,
        "reply": reply
    }

# ==========================================================================
# GEMINI API CONNECTOR (BRAIN)
# ==========================================================================
def call_gemini(user_msg, current_disaster, current_profile, current_location):
    # Direct intercept for situation responses 2-1, 2-2, 2-3, 2-4
    msg = user_msg.lower()
    if any(k in msg for k in [
        "가는 길이 막혔어요", "가는길이 막혔어요", "길이 막혔어요", "길이 막혀", "길 막혔", "길이 막", 
        "의식 잃은 사람이 보여요", "의식 잃은 사람", "의식 잃은", 
        "대피소 건물이 흔들렸어요", "대피소 건물 흔들", "건물이 흔들", "건물 흔들", "건물 위험", "붕괴", 
        "여기 흔들", "여기가 흔들", "대피소 무너", "대피소가 위험", "도착한 곳이 위험", "도착한 대피소",
        "주민센터", "주민 센타", "이문1동", "이문 1동", "오바마", "경희대", "평화의전당", "이문초", "쌍용", "현대",
        "막혀", "못가", "앞이 막", "길 막"
    ]):
        return rule_based_brain(user_msg, current_disaster, current_profile)

    if not client:
        return rule_based_brain(user_msg, current_disaster, current_profile)
        
    prompt = f"""
    You are the Brain of "SafeStep", an expert Disaster Decision Companion web app.
    Your role is to interpret the user's message during a disaster in Seoul HUFS/Imun area.
    Given:
    - User message: "{user_msg}"
    - Current disaster type: "{current_disaster}"
    - Current location: "{current_location}"
    - Current profile: {current_profile}
    
    You MUST return ONLY a JSON block matching this schema:
    {{
      "understood": {{
        "disaster_type": "flood"|"earthquake"|"wildfire"|"snow"|null,
        "user_location": "hufs_gate"|"kyunghee_gate"|"hufs_station"|"imun_apt"|"cheonjang_park"|"imun_market"|null,
        "severity": "low"|"high"|"critical"
      }},
      "decision": "evacuate_now"|"shelter_in_place"|"wait"|"reroute"|"immediate_action"|"none",
      "immediate_action": "1 sentence specific action directive in Korean"|null,
      "life_threat": true|false,
      "needs_recompute": true|false,
      "recompute_params": {{
        "mobility": "car"|"wheelchair"|"foot"|null,
        "injury": true|false,
        "companions": "with_child"|"with_elderly"|"with_pet"|"alone"|null,
        "blocked": "flood_road"|"station_collapse"|null
      }},
      "reply": "Korean empathy and quick guidance response (max 2 sentences). Do not assert specific shelter names, safety facts not in KB, or phone numbers."
    }}
    
    Strict constraints:
    1. Set life_threat to true ONLY if user indicates genuine physical threat/injury/danger, such as trapped (갇힘), unconscious (의식 잃음), swept away (쓸려감), bleeding/seriously hurt (부상), or suffocating/cannot breathe (호흡곤란). DO NOT trigger life_threat for generic panic, swearing, or anger.
    2. Set decision to "shelter_in_place" if the user indicates they are on a high floor/high ground in a flood (e.g. 2층, 3층, 옥상, 고지대) or if staying put is safer.
    3. If the user mentions that a road or path is blocked, set needs_recompute to true, and in recompute_params, set "blocked" to "flood_road" (if 이문로 or road flooded) or "station_collapse" (if station area blocked).
    4. If the user indicates they are hurt or injured, set injury to true.
    """
    
    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json"
            )
        )
        return json.loads(response.text)
    except Exception as e:
        # Silently fall back to rule-based path
        return rule_based_brain(user_msg, current_disaster, current_profile)

# ==========================================================================
# SCORING ALGORITHM (SPINE)
# ==========================================================================
def calculate_recommendations():
    disaster = st.session_state.disaster
    condition = st.session_state.profile["condition"]
    companion = st.session_state.profile["companion"]
    transport = st.session_state.profile["transport"]
    user_loc_key = st.session_state.user_location_key
    user_loc = LOCATIONS.get(user_loc_key, LOCATIONS["hufs_gate"])
    
    # Apply capacity overrides
    temp_db = {}
    building_danger_id = st.session_state.overrides.get("building_danger")
    for s_id, occ in st.session_state.occupancy_db.items():
        # Obama full override
        if st.session_state.overrides.get("obama_full") and s_id == 1:
            temp_db[s_id] = 500  # capacity
        # Kyunghee full override
        elif st.session_state.overrides.get("kyunghee_full") and s_id == 5:
            temp_db[s_id] = 800  # capacity
        else:
            temp_db[s_id] = occ
            
    scored = []
    for s in SHELTER_DATABASE:
        s_id = s["id"]
        live_occupancy = temp_db.get(s_id, s["occupancy"])
        
        score = 100
        
        # 1. Proximity from user start location
        dx = s["x"] - user_loc["x"]
        dy = s["y"] - user_loc["y"]
        distance = math.sqrt(dx * dx + dy * dy)
        score -= distance * 0.9
        
        # 2. Crowd penalty
        occ = live_occupancy / s["capacity"]
        if occ >= 0.98:
            score -= 100
        elif occ >= 0.85:
            score -= 35
        elif occ >= 0.60:
            score -= 12
        elif occ < 0.45:
            score += 15
            
        # 3. Disaster-specific rules
        match_details = []
        if disaster == "flood":
            if s_id in [4, 6]:
                score -= 120
                match_details.append("지하 대피소: 침수 위험 (-120)")
            if s_id == 2:
                score -= 25
                match_details.append("하천 인접 감점 (-25)")
            if s_id in [1, 3, 5]:
                score += 15
                match_details.append("고지대 안전지대 (+15)")
        elif disaster == "earthquake":
            if s_id == 1:
                score += 25
                match_details.append("내진 우수 가점 (+25)")
            if s_id == 5:
                score += 30
                match_details.append("내진 최우수 가점 (+30)")
            if s_id in [4, 6]:
                score += 20
                match_details.append("철골 지하 지탱 가점 (+20)")
            if s_id == 3:
                score -= 20
                match_details.append("산사태 우려지 감점 (-20)")
        elif disaster == "wildfire":
            if s_id == 3:
                score -= 110
                match_details.append("산불 경로 대피소 (-110)")
            if s_id == 5:
                score -= 30
                match_details.append("천장산 인접 감점 (-30)")
            if s_id in [2, 4, 6]:
                score += 20
                match_details.append("동부 안심구역 (+20)")
        elif disaster == "snow":
            if s_id in [1, 3, 5]:
                score += 15
                match_details.append("실내 난방 완비 (+15)")
            if s_id in [4, 6]:
                score -= 20
                match_details.append("빙판 램프 감점 (-20)")
                
                # 4. Demographic boosts (DRASTICALLY INCREASED FOR NOTICEABLE RANK SHIFTS)
        if condition == "disabled":
            if "wheelchair" in s["facilities"]:
                score += 150
            else:
                score -= 150
        elif condition == "pregnant":
            if "medical_center" in s["facilities"]:
                score += 100
            if "infant_care" in s["facilities"]:
                score += 80
        elif condition == "elderly":
            if "medical_center" in s["facilities"]:
                score += 100
            if "wheelchair" in s["facilities"]:
                score += 50
        elif condition == "child":
            if "infant_care" in s["facilities"]:
                score += 100
                
        # 5. Companion boosts (DRASTICALLY INCREASED FOR NOTICEABLE RANK SHIFTS)
        if companion == "with_pet":
            if "pet_friendly" in s["facilities"]:
                score += 150
            else:
                score -= 120
        if companion == "with_elderly" and "medical_center" in s["facilities"]:
            score += 80
        if companion == "with_child" and "infant_care" in s["facilities"]:
            score += 80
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
        
        # Resolve route times and blockages
        by_loc = s["routesByLocation"].get(user_loc_key, {})
        route_data = by_loc.get(disaster, {})
        
        is_unusable = False
        dist_meters = round(distance * 11)
        
        # 0. Building danger override: Mark the specific shelter as unusable
        if building_danger_id and s_id == building_danger_id:
            is_unusable = True
            score -= 200  # Massive penalty for dangerous building
        
        if route_data:
            # Check static timeFoot unusable
            if route_data.get("timeFoot") == 999:
                is_unusable = True
            
            # Check dynamic route blockages from overrides
            warning_txt = (route_data.get("warning") or "").lower()
            inst_txt = (route_data.get("instructions") or "").lower()
            
            # 1. Flood road override: Blocks 이문로 routes
            if st.session_state.overrides.get("flood_road"):
                if "이문로" in warning_txt or "이문로" in inst_txt or "지하차도" in warning_txt or "지하차도" in inst_txt:
                    is_unusable = True
            
            # 2. Station collapse override: Blocks routes near station or starting from station
            if st.session_state.overrides.get("station_collapse"):
                if "외대앞역" in warning_txt or "외대앞역" in inst_txt or user_loc_key == "hufs_station":
                    is_unusable = True
        else:
            is_unusable = True
            
        scored.append({
            "id": s_id,
            "name": s["name"],
            "capacity": s["capacity"],
            "occupancy": live_occupancy,
            "facilities": s["facilities"],
            "desc": s["desc"],
            "distance": dist_meters,
            "occupancyRate": round((live_occupancy / s["capacity"]) * 100),
            "finalScore": final_score,
            "matchDetails": match_details,
            "isUnusable": is_unusable
        })
        
    # Sort: Descending order of score, but put unusable at bottom
    scored.sort(key=lambda x: (not x["isUnusable"], x["finalScore"]), reverse=True)
    return scored

# ==========================================================================
# PLAN INVALIDATION CHECKER
# ==========================================================================
def check_plan_invalidation(recs):
    target_id = st.session_state.current_plan.get("target_shelter_id")
    if not target_id:
        return False, None, None
        
    # Find active shelter status in the computed recommendations
    target_shelter = None
    for r in recs:
        if r["id"] == target_id:
            target_shelter = r
            break
            
    if not target_shelter:
        return False, None, None
        
    # Invalidation trigger: target is unusable OR target is full (occupancyRate >= 98%)
    is_invalid = target_shelter["isUnusable"] or target_shelter["occupancyRate"] >= 98
    
    if is_invalid:
        # Find first usable recommended shelter to switch to
        new_target = None
        for r in recs:
            if not r["isUnusable"] and r["occupancyRate"] < 98:
                new_target = r
                break
                
        if new_target:
            old_name = target_shelter["name"]
            new_name = new_target["name"]
            
            # Update plan in state
            st.session_state.current_plan["target_shelter_id"] = new_target["id"]
            return True, old_name, new_name
            
    return False, None, None

# ==========================================================================
# DYNAMIC SVG MAP GENERATOR
# ==========================================================================
def generate_svg_map(selected_shelter_id, selected_disaster, user_loc_key, active_overrides, occupancy_db, top_recs):
    user_loc = LOCATIONS.get(user_loc_key, LOCATIONS["hufs_gate"])
    ux, uy = user_loc["x"], user_loc["y"]
    
    active_hazards = DANGER_ZONES.get(selected_disaster, [])
    all_hazards = []
    for h in active_hazards:
        all_hazards.append({"name": h["name"], "x": h["x"], "y": h["y"], "r": h["r"]})
        
    if active_overrides.get("flood_road"):
        all_hazards.append({"name": "이문로 긴급 침수 발생", "x": 50, "y": 60, "r": 12})
    if active_overrides.get("station_collapse"):
        all_hazards.append({"name": "외대앞역 붕괴 위험", "x": 50, "y": 88, "r": 14})
        
    svg = []
    svg.append('<svg viewBox="0 0 100 100" class="svg-map" xmlns="http://www.w3.org/2000/svg" style="background-color: #0f172a; border-radius: 12px; width: 100%; height: auto; box-shadow: inset 0 0 20px rgba(0,0,0,0.5);">')
    
    svg.append("""
    <defs>
        <style>
            .map-grid line { stroke: #1e293b; stroke-width: 0.2; }
            .map-road-bg { stroke: #1e293b; stroke-width: 2.5; stroke-linecap: round; fill: none; }
            .map-road { stroke: #334155; stroke-width: 1.2; stroke-linecap: round; fill: none; }
            .landmark-label { fill: #475569; font-size: 2px; font-weight: bold; pointer-events: none; }
            .water-label { fill: #38bdf8; font-weight: bold; pointer-events: none; }
            .map-water { fill: #0c4a6e; opacity: 0.8; }
            .map-hazard-zone { fill: rgba(239, 68, 68, 0.15); stroke: #ef4444; stroke-width: 0.4; stroke-dasharray: 1 1; }
            .hazard-marker-glow { fill: #ef4444; opacity: 0.3; }
            .hazard-marker { fill: #ef4444; }
            .node-user { fill: #3b82f6; stroke: white; stroke-width: 0.5; }
            .node-user-pulse { fill: #3b82f6; opacity: 0.3; }
            .node-shelter { stroke: white; stroke-width: 0.5; transition: all 0.2s; }
            .node-shelter-selected { stroke: #3b82f6; stroke-width: 1.2; }
            .map-route-glow { stroke: #10b981; stroke-width: 4; stroke-linecap: round; stroke-linejoin: round; fill: none; opacity: 0.4; }
            .map-route { stroke: #10b981; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; fill: none; stroke-dasharray: 8 2; }
        </style>
    </defs>
    """)
    
    # Grid lines
    svg.append('<g class="map-grid">')
    for i in range(9):
        svg.append(f'<line x1="{(i+1)*10}" y1="0" x2="{(i+1)*10}" y2="100" />')
        svg.append(f'<line x1="0" y1="{(i+1)*10}" x2="100" y2="{(i+1)*10}" />')
    svg.append('</g>')
    
    # Mountain Cheonjangsan
    svg.append('<path d="M 0,0 L 25,0 L 20,20 L 5,35 L 0,40 Z" fill="#1e3a1e" opacity="0.45" />')
    svg.append('<text x="5" y="14" class="landmark-label">천장산 산림지대</text>')
    
    # River Jungnangcheon
    svg.append('<path d="M 85,0 Q 92,30 83,60 T 95,100 L 100,100 L 100,0 Z" class="map-water" />')
    svg.append('<text x="93" y="22" class="water-label" transform="rotate(75,93,22)" font-size="2">중랑천</text>')
    
    # Roads
    svg.append("""
    <g>
        <line x1="50" y1="0" x2="50" y2="100" class="map-road-bg" />
        <path d="M 50,60 L 45,45 M 45,45 L 25,45 M 25,45 L 25,75 M 50,60 L 25,75" class="map-road-bg" />
        <path d="M 50,60 L 70,60 L 70,35 M 70,35 L 85,35" class="map-road-bg" />
        <path d="M 50,88 L 75,88 L 75,80" class="map-road-bg" />
        <path d="M 50,60 L 50,88" class="map-road-bg" />
        <path d="M 14,55 L 50,52" class="map-road-bg" />
        <path d="M 10,28 L 45,35" class="map-road-bg" />
        <line x1="50" y1="0" x2="50" y2="100" class="map-road" />
        <path d="M 50,60 L 45,45 M 45,45 L 25,45 M 25,45 L 25,75 M 50,60 L 25,75" class="map-road" />
        <path d="M 50,60 L 70,60 L 70,35 M 70,35 L 85,35" class="map-road" />
        <path d="M 50,88 L 75,88 L 75,80" class="map-road" />
        <path d="M 50,60 L 50,88" class="map-road" />
        <path d="M 14,55 L 50,52" class="map-road" />
    </g>
    <text x="52" y="8" class="landmark-label" font-size="1.8" letter-spacing="0.2">← 이문로 대로 →</text>
    <text x="53" y="93" class="landmark-label" font-size="2">외대앞역 삼거리</text>
    <text x="30" y="55" class="landmark-label" font-size="1.8">외대캠퍼스 뒷길</text>
    <text x="71" y="58" class="landmark-label" font-size="1.8">이문주택가</text>
    """)
    
    # Hazard zones
    for hz in all_hazards:
        svg.append(f'<circle cx="{hz["x"]}" cy="{hz["y"]}" r="{hz["r"]}" class="map-hazard-zone" />')
        svg.append(f'<circle cx="{hz["x"]}" cy="{hz["y"]}" r="2" class="hazard-marker-glow" />')
        svg.append(f'<circle cx="{hz["x"]}" cy="{hz["y"]}" r="0.8" class="hazard-marker" />')
        svg.append(f'<text x="{hz["x"]}" y="{hz["y"] - hz["r"] - 1.5}" fill="#ef4444" font-size="2" font-weight="900" text-anchor="middle">{hz["name"]}</text>')
        
    # Route path
    active_shelter = None
    for s in SHELTER_DATABASE:
        if s["id"] == selected_shelter_id:
            active_shelter = s
            break
            
    # Check if active is unusable
    rec_matching = [r for r in top_recs if r["id"] == selected_shelter_id]
    is_active_unusable = rec_matching[0]["isUnusable"] if rec_matching else True
            
    if active_shelter and not is_active_unusable:
        by_loc = active_shelter["routesByLocation"].get(user_loc_key, {})
        route_data = by_loc.get(selected_disaster, {})
        if route_data:
            blocked_path = route_data.get("blocked")
            primary_path = route_data.get("path")
            
            if blocked_path:
                svg.append(f'<path d="{blocked_path}" stroke="#ef4444" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="1.5 2.5" opacity="0.8" />')
            svg.append(f'<path d="{primary_path}" class="map-route-glow" />')
            svg.append(f'<path d="{primary_path}" class="map-route" />')
            
    # Shelter pins
    top_ids = [r["id"] for r in top_recs]
    for s in SHELTER_DATABASE:
        s_id = s["id"]
        
        # Get dynamic properties from top_recs or fallback
        rec_info = [r for r in top_recs if r["id"] == s_id]
        if rec_info:
            live_occ = rec_info[0]["occupancy"]
            occ_rate = rec_info[0]["occupancyRate"]
            is_unusable = rec_info[0]["isUnusable"]
        else:
            live_occ = occupancy_db.get(s_id, s["occupancy"])
            occ_rate = round((live_occ / s["capacity"]) * 100)
            by_loc = s["routesByLocation"].get(user_loc_key, {})
            is_unusable = by_loc.get(selected_disaster, {}).get("timeFoot") == 999 if by_loc.get(selected_disaster) else True
            
        is_rec = s_id in top_ids
        rec_index = top_ids.index(s_id) + 1 if is_rec else 0
        
        pin_size = 2.5
        pin_color = "#4b5563"
        is_selected = (s_id == selected_shelter_id)
        
        if is_rec and not is_unusable:
            if occ_rate >= 85:
                pin_size = 6.5
                pin_color = "#ef4444"
            elif occ_rate >= 50:
                pin_size = 4.5
                pin_color = "#f59e0b"
            else:
                pin_size = 3.5
                pin_color = "#10b981"
                
        if is_unusable:
            pin_color = "#1e293b"
            pin_size = 2.5
            
        selected_class = "node-shelter-selected" if is_selected else ""
        crowded_class = "node-shelter-crowded" if (is_rec and occ_rate >= 85 and not is_unusable) else ""
        
        svg.append(f'<g id="pin-shelter-{s_id}">')
        svg.append(f'<circle cx="{s["x"]}" cy="{s["y"]}" r="{pin_size}" fill="{pin_color}" class="node-shelter {selected_class} {crowded_class}" />')
        
        if is_rec and not is_unusable:
            svg.append(f'<text x="{s["x"]}" y="{s["y"]+0.8}" fill="white" font-size="2.6" font-weight="900" text-anchor="middle" pointer-events="none">{rec_index}</text>')
        elif is_unusable:
            svg.append(f'<text x="{s["x"]}" y="{s["y"]+0.8}" fill="#ef4444" font-size="2.2" font-weight="900" text-anchor="middle" pointer-events="none">X</text>')
            
        label_color = '#f8fafc' if is_rec else '#64748b'
        svg.append(f'<text x="{s["x"]}" y="{s["y"] - pin_size - 1.2}" fill="{label_color}" font-size="2.2" font-weight="bold" text-anchor="middle">{s["name"]}</text>')
        svg.append('</g>')
        
    # User pin
    svg.append(f'<g id="map-user-pin">')
    svg.append(f'<circle cx="{ux}" cy="{uy}" r="5.5" class="node-user-pulse" />')
    svg.append(f'<circle cx="{ux}" cy="{uy}" r="2.5" class="node-user" />')
    svg.append(f'<text x="{ux}" y="{uy+5.5}" fill="#3b82f6" font-size="2.4" font-weight="bold" text-anchor="middle">📍 {LOCATIONS[user_loc_key]["short"]}</text>')
    svg.append('</g>')
    
    svg.append('</svg>')
    return "\n".join(svg)

# ==========================================================================
# SIDEBAR CONTROLS (SPINE CONTROL PANEL)
# ==========================================================================
with st.sidebar:
    st.markdown('<h1 style="color:#f8fafc; font-size:1.5rem; font-weight:800; display:flex; align-items:center; gap:8px;">🛡️ SafeStep <span style="font-size:0.8rem; background-color:#ef4444; padding:2px 6px; border-radius:4px; font-weight:900;">v3</span></h1>', unsafe_allow_html=True)
    st.markdown("---")
    
    # Optional Gemini API Key expander
    with st.expander("🔑 Gemini API 설정 (선택사항)", expanded=False):
        api_key_input = st.text_input(
            "API Key", 
            value=st.session_state.custom_api_key, 
            type="password", 
            help="Gemini API 키를 여기에 입력하시면 데모 모드 규칙 기반 답변 대신 실제 Gemini LLM과 연동하여 자유롭게 대화할 수 있습니다."
        )
        if api_key_input != st.session_state.custom_api_key:
            st.session_state.custom_api_key = api_key_input
            st.rerun()

    st.markdown("### 💬 SafeStep AI Chat Companion")
    
    # Render chat messages using native Streamlit st.chat_message
    for m in st.session_state.messages:
        role = "user" if m["role"] == "user" else "assistant"
        with st.chat_message(role):
            st.markdown(m["content"], unsafe_allow_html=True)
            
    # Chat input inside sidebar
    user_chat_input = st.chat_input("질문이나 현재 직면하신 위험 상황을 입력하십시오 (예: '의식 잃은 사람 있어요', '건물 흔들렸어')")
    
    if user_chat_input:
        # Auto-complete onboarding if active
        if st.session_state.onboard_step < 3:
            if "condition" not in st.session_state.profile or not st.session_state.profile["condition"]:
                st.session_state.profile["condition"] = "adult"
            if "companion" not in st.session_state.profile or not st.session_state.profile["companion"]:
                st.session_state.profile["companion"] = "alone"
            if "transport" not in st.session_state.profile or not st.session_state.profile["transport"]:
                st.session_state.profile["transport"] = "foot"
            st.session_state.onboard_step = 3
            st.session_state.messages.append({
                "role": "bot",
                "content": "대피소 매칭 완료! 대피 지도를 참고하여 지정된 경로를 따라 즉각적인 대피 이동을 시작하십시오."
            })
            
        st.session_state.messages.append({"role": "user", "content": user_chat_input})
        
        try:
            response_json = call_gemini(
                user_msg=user_chat_input,
                current_disaster=st.session_state.disaster,
                current_profile=st.session_state.profile,
                current_location=LOCATIONS[st.session_state.user_location_key]["name"]
            )
            
            st.session_state.last_decision = {
                "decision": response_json.get("decision", "none"),
                "immediate_action": response_json.get("immediate_action"),
                "life_threat": response_json.get("life_threat", False),
                "needs_recompute": response_json.get("needs_recompute", False)
            }
            
            understood = response_json.get("understood", {})
            if understood.get("disaster_type"):
                st.session_state.disaster = understood["disaster_type"]
            if understood.get("user_location"):
                st.session_state.user_location_key = understood["user_location"]
                
            if response_json.get("needs_recompute"):
                # If they were arrived and the LLM detected danger/recompute, we assume the current shelter is dangerous
                if st.session_state.phase == "arrived":
                    current_target = st.session_state.current_plan.get("target_shelter_id")
                    if current_target:
                        st.session_state.overrides["building_danger"] = current_target
                        st.session_state.overrides["obama_full"] = True
                
                # Reset arrived status to moving
                st.session_state.phase = "moving"
                
                params = response_json.get("recompute_params", {})
                if params.get("mobility"):
                    st.session_state.profile["transport"] = params["mobility"]
                if params.get("injury"):
                    st.session_state.profile["condition"] = "disabled"
                if params.get("companions"):
                    st.session_state.profile["companion"] = params["companions"]
                if params.get("blocked"):
                    blocked_key = params["blocked"]
                    if blocked_key == "building_danger":
                        # building_danger is already set by rule_based_brain
                        pass
                    else:
                        st.session_state.overrides[blocked_key] = True
                
                # CRITICAL: Reset current plan so the top recommendation updates
                old_target_id = st.session_state.current_plan.get("target_shelter_id")
                st.session_state.current_plan["target_shelter_id"] = None
                
                # Re-calculate recommendations to find the new best shelter
                new_recs = calculate_recommendations()
                new_best = next((r for r in new_recs if not r["isUnusable"]), None)
                if new_best:
                    st.session_state.current_plan["target_shelter_id"] = new_best["id"]
                    # If the new best is different from the old one, add a ranking update message
                    if old_target_id and new_best["id"] != old_target_id:
                        old_shelter_name = next((s["name"] for s in SHELTER_DATABASE if s["id"] == old_target_id), "이전 대피소")
                        reply_update = f"📊 **추천 순위 변동!** 기존 추천 대피소 '{old_shelter_name}'의 안전 점수가 하락하여, 새로운 1순위 대피소로 **{new_best['name']}** (적합도 {new_best['finalScore']}점)을 안내합니다. 즉시 경로를 변경하여 이동하십시오."
                        st.session_state.messages.append({"role": "assistant", "content": reply_update})
                    
            reply = response_json.get("reply", "안전을 최우선으로 행동해 주시기 바랍니다.")
        except Exception as e:
            try:
                fallback_res = rule_based_brain(
                    user_msg=user_chat_input,
                    current_disaster=st.session_state.disaster,
                    current_profile=st.session_state.profile
                )
                reply = fallback_res.get("reply", "안내를 불러오지 못했습니다. 119 또는 120에 확인하세요.")
            except Exception as e2:
                reply = "안내를 불러오지 못했습니다. 즉시 119에 신고하거나 120 다산콜센터에 상황을 문의하십시오."
                
        st.session_state.messages.append({"role": "assistant", "content": reply})
        st.rerun()
# ==========================================================================
# AUTO-SIMULATION FRAGMENT (TICKER)
# ==========================================================================
@st.fragment(run_every=6 if st.session_state.auto_sim else None)
def run_auto_sim():
    if st.session_state.auto_sim:
        # 1. Update occupancies randomly
        for s_id in st.session_state.occupancy_db:
            shift = random.randint(-5, 9)
            s_orig = next(s for s in SHELTER_DATABASE if s["id"] == s_id)
            capacity = s_orig["capacity"]
            current_occ = st.session_state.occupancy_db[s_id]
            st.session_state.occupancy_db[s_id] = max(10, min(capacity, current_occ + shift))
            
        # 2. Check if current plan is invalidated by the tick
        recs = calculate_recommendations()
        invalidated, old_name, new_name = check_plan_invalidation(recs)
        if invalidated:
            st.session_state.messages.append({
                "role": "assistant",
                "content": f"🚨 상황 업데이트: 방금 대피소 {old_name}가 수용량 초과 또는 침수로 인해 폐쇄되었습니다. 지금 가장 가까운 대안 대피소인 {new_name}로 대피 경로를 변경하여 즉시 이동해 주십시오."
            })
            st.rerun()


# Execute fragment loop
run_auto_sim()

# ==========================================================================
# MAIN PANEL RENDER
# ==========================================================================

# 1. Persistent Safety Disclaimer Banner
try:
    st.markdown('<div class="disclaimer-banner">🚨 본 서비스는 시뮬레이션 프로토타입입니다. 실제 긴급 상황은 즉시 119에 신고하세요.</div>', unsafe_allow_html=True)
except Exception as e:
    st.error(f"Error rendering Disclaimer Banner: {e}")

# 2. Conditional Life Threat 119 Callout
try:
    if st.session_state.last_decision.get("life_threat"):
        st.markdown(textwrap.dedent("""
        <div class="life-threat-banner">
            ⚠️ 긴급 인명 위험 상황 감지! (Life Threat Detected)<br>
            <span style="font-size:1.6rem; font-weight:900;">즉시 119(소방), 112(경찰), 120(다산콜센터)에 구조를 요청하십시오!</span><br>
            <span style="font-size:0.9rem; font-weight:bold; opacity:0.9; margin-top:8px; display:inline-block;">
                챗봇 대화보다는 구조대원과의 직접 연결이 최우선입니다.
            </span>
        </div>
        """), unsafe_allow_html=True)
except Exception as e:
    st.error(f"Error rendering Life Threat Banner: {e}")

# 3. Title & Disaster Tabs Selector
try:
    preset = DISASTER_PRESETS[st.session_state.disaster]

    col_title, col_tabs = st.columns([1.5, 2.5])
    with col_title:
        st.markdown(f'<h2 style="margin:0; font-weight:900; color:#ef4444; font-size:1.5rem; letter-spacing:-0.5px;">🚨 {preset["badgeText"]}</h2>', unsafe_allow_html=True)
        st.markdown(f'<p style="margin:2px 0 16px 0; color:#94a3b8; font-size:0.9rem;">{preset["mainTitle"]}</p>', unsafe_allow_html=True)

    with col_tabs:
        # Disaster Switcher Tabs
        disaster_keys = ["flood", "earthquake", "wildfire", "snow"]
        disaster_names = ["🌊 호우/침수", "🌋 지진 발생", "🔥 산불 확산", "❄️ 대설・결빙"]
        cols_tabs = st.columns(4)
        for idx, d_key in enumerate(disaster_keys):
            with cols_tabs[idx]:
                is_active = (st.session_state.disaster == d_key)
                btn_style = "primary" if is_active else "secondary"
                if st.button(disaster_names[idx], type=btn_style, use_container_width=True, key=f"tab_{d_key}"):
                    st.session_state.disaster = d_key
                    st.rerun()
except Exception as e:
    st.error(f"Error rendering Disaster Selector: {e}")

# 4. 6 Start Location Cards (Main Area)
col_left, col_right = st.columns([1.1, 0.9])

with col_left:
    # 👤 대피자 맞춤 프로필 설정
    st.markdown('<h3 style="font-weight:800; color:#f8fafc; font-size:1.1rem; margin-top:10px; margin-bottom:8px;">👤 대피자 맞춤 프로필 설정</h3>', unsafe_allow_html=True)
    
    # Presets row
    st.markdown('<p style="font-size:0.8rem; color:#94a3b8; margin-bottom:4px; margin-top:2px;">프로필 프리셋 빠른 선택:</p>', unsafe_allow_html=True)
    col_p1, col_p2, col_p3, col_p4 = st.columns(4)
    with col_p1:
        if st.button("성인일반 🧑", use_container_width=True, key="preset_adult_main"):
            st.session_state.profile = {"condition": "adult", "companion": "alone", "transport": "foot"}
            st.session_state.onboard_step = 3
            st.rerun()
    with col_p2:
        if st.button("임산부 🤰", use_container_width=True, key="preset_pregnant_main"):
            st.session_state.profile = {"condition": "pregnant", "companion": "with_child", "transport": "foot"}
            st.session_state.onboard_step = 3
            st.rerun()
    with col_p3:
        if st.button("고령자 👵", use_container_width=True, key="preset_elderly_main"):
            st.session_state.profile = {"condition": "elderly", "companion": "with_pet", "transport": "foot"}
            st.session_state.onboard_step = 3
            st.rerun()
    with col_p4:
        if st.button("교통약자 ♿", use_container_width=True, key="preset_disabled_main"):
            st.session_state.profile = {"condition": "disabled", "companion": "alone", "transport": "wheelchair"}
            st.session_state.onboard_step = 3
            st.rerun()

    # Dropdowns row
    col_profile_1, col_profile_2, col_profile_3 = st.columns(3)
    
    with col_profile_1:
        cond_options = {
            "adult": "일반 성인 (14~59세) 🧑",
            "child": "아동 (13세 미만) 👶",
            "elderly": "고령자 (60세 이상) 👵",
            "pregnant": "임산부 🤰",
            "disabled": "장애인 / 교통약자 ♿"
        }
        # Ensure condition is in cond_options to prevent index errors
        curr_cond = st.session_state.profile.get("condition", "adult")
        if curr_cond not in cond_options:
            curr_cond = "adult"
        selected_cond = st.selectbox(
            "대피자 특성 및 연령대",
            options=list(cond_options.keys()),
            format_func=lambda x: cond_options[x],
            index=list(cond_options.keys()).index(curr_cond)
        )
        if selected_cond != st.session_state.profile.get("condition"):
            st.session_state.profile["condition"] = selected_cond
            st.rerun()
            
    with col_profile_2:
        comp_options = {
            "alone": "혼자 대피함 🙋‍♂️",
            "with_child": "아동 동반 👶",
            "with_elderly": "노약자 동반 👵",
            "with_pet": "반려동물 동반 🐾"
        }
        curr_comp = st.session_state.profile.get("companion", "alone")
        if curr_comp not in comp_options:
            curr_comp = "alone"
        selected_comp = st.selectbox(
            "동행자 여부",
            options=list(comp_options.keys()),
            format_func=lambda x: comp_options[x],
            index=list(comp_options.keys()).index(curr_comp)
        )
        if selected_comp != st.session_state.profile.get("companion"):
            st.session_state.profile["companion"] = selected_comp
            st.rerun()
            
    with col_profile_3:
        trans_options = {
            "foot": "도보 대피 이동 🚶",
            "car": "차량 이동 🚗",
            "wheelchair": "휠체어 / 보행 보조기 ♿"
        }
        curr_trans = st.session_state.profile.get("transport", "foot")
        if curr_trans not in trans_options:
            curr_trans = "foot"
        selected_trans = st.selectbox(
            "가용 이동 수단",
            options=list(trans_options.keys()),
            format_func=lambda x: trans_options[x],
            index=list(trans_options.keys()).index(curr_trans)
        )
        if selected_trans != st.session_state.profile.get("transport"):
            st.session_state.profile["transport"] = selected_trans
            st.rerun()
            
    st.markdown("---")

    # 📍 현재 출발 위치 선택
    try:
        st.markdown('<h3 style="font-weight:800; color:#f8fafc; font-size:1.1rem; margin-bottom:12px;">📍 현재 출발 위치 선택</h3>', unsafe_allow_html=True)
        
        loc_details = {
            'hufs_gate': {'icon': '🏫', 'sub': '이문동 중심'},
            'kyunghee_gate': {'icon': '🏫', 'sub': '회기동 서편'},
            'hufs_station': {'icon': '🚉', 'sub': '1호선/경의중앙'},
            'imun_apt': {'icon': '🏢', 'sub': '이문3동 북동'},
            'cheonjang_park': {'icon': '🌲', 'sub': '천장산로 서측'},
            'imun_market': {'icon': '🛒', 'sub': '이문로 상업가'},
        }
        
        cols_loc = st.columns(3)
        for idx, (loc_key, loc_val) in enumerate(LOCATIONS.items()):
            col_idx = idx % 3
            with cols_loc[col_idx]:
                details = loc_details.get(loc_key, {'icon': '📍', 'sub': ''})
                is_active = (st.session_state.user_location_key == loc_key)
                btn_style = "primary" if is_active else "secondary"
                # Format label as emoji + bold name + subtitle
                label = f"{details['icon']}\n**{loc_val['name']}**\n{details['sub']}"
                if st.button(
                    label, 
                    key=f"loc_btn_{loc_key}", 
                    type=btn_style, 
                    use_container_width=True
                ):
                    st.session_state.user_location_key = loc_key
                    st.rerun()
    except Exception as e:
        st.error(f"Error rendering Start Location Cards: {e}")

    st.markdown("---")

    # 🚧 실시간 재난 시뮬레이터 (Moved to main col_left)
    st.markdown('<h3 style="font-weight:800; color:#f8fafc; font-size:1.1rem; margin-bottom:12px;">🚧 실시간 재난 시뮬레이터</h3>', unsafe_allow_html=True)
    col_sim_1, col_sim_2 = st.columns(2)
    with col_sim_1:
        st.session_state.overrides["flood_road"] = st.checkbox(
            "⚠️ 이문로 침수 발생 (Flood)",
            value=st.session_state.overrides["flood_road"],
            key="sim_flood_main"
        )
        st.session_state.overrides["station_collapse"] = st.checkbox(
            "⚠️ 외대앞역 붕괴 위험 (Collapse)",
            value=st.session_state.overrides["station_collapse"],
            key="sim_collapse_main"
        )
    with col_sim_2:
        st.session_state.overrides["obama_full"] = st.checkbox(
            "🚫 오바마홀 정원 초과 (Full)",
            value=st.session_state.overrides["obama_full"],
            key="sim_obama_main"
        )
        st.session_state.overrides["kyunghee_full"] = st.checkbox(
            "🚫 평화의전당 정원 초과 (Full)",
            value=st.session_state.overrides["kyunghee_full"],
            key="sim_kyunghee_main"
        )
        
    col_sim_actions = st.columns(2)
    with col_sim_actions[0]:
        if st.button("🔄 시뮬레이터 초기화", use_container_width=True, key="reset_sim_main"):
            st.session_state.overrides = {"flood_road": False, "station_collapse": False, "obama_full": False, "kyunghee_full": False, "building_danger": None}
            st.session_state.occupancy_db = {s["id"]: s["occupancy"] for s in SHELTER_DATABASE}
            st.session_state.phase = "assess"
            st.rerun()
    with col_sim_actions[1]:
        st.session_state.auto_sim = st.toggle("6초마다 실시간 혼잡도 변동", value=st.session_state.auto_sim, key="toggle_autosim_main")
        
    st.markdown("---")
    
    # Presets & LLM Badge
    if client:
        st.markdown('<span style="background-color:#1e3a8a; color:#93c5fd; padding:4px 8px; border-radius:12px; font-size:0.75rem; font-weight:bold; display:inline-block; border:1px solid #3b82f6;">● Gemini Live Connected</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span style="background-color:#7f1d1d; color:#fca5a5; padding:4px 8px; border-radius:12px; font-size:0.75rem; font-weight:bold; display:inline-block; border:1px solid #ef4444;">● 데모 모드 (LLM 미연결)</span>', unsafe_allow_html=True)


# ==========================================================================
# INTERACTIVE DATA PROCESSING (SPINE)
# ==========================================================================
recommendations = []
selected_shelter_id = None
try:
    # Re-evaluate algorithm
    recommendations = calculate_recommendations()

    # Resolve route blockage check on load for current plan
    plan_invalidated, old_p_name, new_p_name = check_plan_invalidation(recommendations)
    if plan_invalidated:
        st.session_state.messages.append({
            "role": "bot",
            "content": f"🚨 상황 업데이트: 방금 대피소 {old_p_name}가 수용량 초과 또는 침수로 인해 폐쇄되었습니다. 지금 가장 가까운 대안 대피소인 {new_p_name}로 대피 경로를 변경하여 즉시 이동해 주십시오."
        })
        st.rerun()

    # Set default plan target if not initialized
    if not st.session_state.current_plan.get("target_shelter_id"):
        # Select first usable recommended shelter
        first_usable = next((r for r in recommendations if not r["isUnusable"]), None)
        if first_usable:
            st.session_state.current_plan["target_shelter_id"] = first_usable["id"]

    selected_shelter_id = st.session_state.current_plan["target_shelter_id"]
except Exception as e:
    st.error(f"Error calculating recommendations/routes: {e}")

# ==========================================================================
# FULL DASHBOARD INTERFACE
# ==========================================================================
top_3 = []
if recommendations:
    with col_right:
        # Stacked single-column layout for phone frame (430px)
        try:
            st.markdown('<h3 style="font-weight:800; color:#f8fafc; font-size:1.1rem; margin-bottom:12px;">🏆 추천 대피소 TOP 3</h3>', unsafe_allow_html=True)
        
            # Render top 3 shelters as cards
            top_3 = [r for r in recommendations if r["id"] in [1, 2, 3, 4, 5, 6]][:3]
        
            # Check if all top 3 shelters are unusable
            all_unusable = all(r["isUnusable"] for r in top_3)
        
            if all_unusable:
                st.error("🚨 경고: 현재 기상 및 도로 통제 상황에서 안전하게 접근 가능한 대피소가 지역 내에 존재하지 않습니다! 즉시 실내 최상층 고지대로 대피하고 119에 연락해 주십시오.")
        
                        # Render top 3 shelters as native containers to eliminate HTML parsing bugs
            for idx, shelter in enumerate(top_3):
                is_selected = (shelter["id"] == selected_shelter_id)
                is_unusable = shelter["isUnusable"]
                
                with st.container(border=True):
                    # Header with rank and score
                    col_rank, col_score = st.columns([2, 1])
                    with col_rank:
                        if is_unusable:
                            st.markdown("🔴 **대피 불가**")
                        else:
                            rank_emojis = ["🥇", "🥈", "🥉"]
                            st.markdown(f"{rank_emojis[idx] if idx < 3 else '🔹'} **{idx+1}순위 추천**")
                    with col_score:
                        if is_unusable:
                            st.markdown("<p style='text-align:right; color:#ef4444; margin:0; font-weight:bold;'>진입 통제</p>", unsafe_allow_html=True)
                        else:
                            st.markdown(f"<p style='text-align:right; color:#10b981; margin:0; font-weight:bold;'>{shelter['finalScore']}점 적합</p>", unsafe_allow_html=True)
                            
                    st.subheader(shelter["name"])
                    st.caption(shelter["desc"])
                    
                    if is_unusable:
                        st.error("⚠️ 지하 대피 구역 침수/붕괴 등으로 인해 절대 진입 불가 구간입니다.")
                    else:
                        # Stats
                        col_stat1, col_stat2 = st.columns(2)
                        with col_stat1:
                            st.markdown(f"🚶 거리: **{shelter['distance']}m**")
                        with col_stat2:
                            st.markdown(f"👥 총 정원: **{shelter['capacity']}인**")
                            
                        # Occupancy
                        occ_rate = shelter["occupancyRate"]
                        st.markdown(f"📊 실시간 수용도: **{shelter['occupancy']} / {shelter['capacity']} 명 ({occ_rate}%)**")
                        
                        # Streamlit progress bar
                        st.progress(occ_rate / 100.0)
                        
                        # Facilities
                        facility_icons = {
                            "wheelchair": "♿ 휠체어 램프",
                            "medical_center": "🏥 임시 의료진",
                            "pet_friendly": "🐾 반려동물 수용",
                            "infant_care": "🍼 영유아실"
                        }
                        facs_list = []
                        for fac in shelter["facilities"]:
                            req = False
                            if fac == "wheelchair" and (st.session_state.profile["transport"] == "wheelchair" or st.session_state.profile["condition"] == "disabled"):
                                req = True
                            elif fac == "pet_friendly" and st.session_state.profile["companion"] == "with_pet":
                                req = True
                            elif fac == "infant_care" and (st.session_state.profile["companion"] == "with_child" or st.session_state.profile["condition"] in ["child", "pregnant"]):
                                req = True
                            elif fac == "medical_center" and (st.session_state.profile["companion"] == "with_elderly" or st.session_state.profile["condition"] in ["elderly", "pregnant"]):
                                req = True
                            
                            if req:
                                facs_list.append(f"**{facility_icons.get(fac, fac)} (맞춤)**")
                            else:
                                facs_list.append(facility_icons.get(fac, fac))
                        if facs_list:
                            st.markdown("🛡️ **편의시설**: " + " | ".join(facs_list))
                            
                    # Select button
                    if not is_unusable:
                        if is_selected:
                            st.button(f"👉 {shelter['name']} 선택됨", key=f"sel_{shelter['id']}", disabled=True, type="primary", use_container_width=True)
                        else:
                            if st.button(f"🔗 {shelter['name']} 대피 경로로 변경", key=f"sel_{shelter['id']}", use_container_width=True):
                                st.session_state.current_plan["target_shelter_id"] = shelter["id"]
                                st.rerun()
        except Exception as e:
            st.error(f"Error rendering Recommendations list: {e}")

        # SVG Map (stacked below shelter cards)
        try:
            st.markdown('<h3 style="font-weight:800; color:#f8fafc; font-size:1.1rem; margin-top:20px; margin-bottom:12px;">🗺️ 실시간 대피 동선 지도</h3>', unsafe_allow_html=True)
        
            # Render SVG map dynamically
            svg_content = generate_svg_map(
                selected_shelter_id=selected_shelter_id,
                selected_disaster=st.session_state.disaster,
                user_loc_key=st.session_state.user_location_key,
                active_overrides=st.session_state.overrides,
                occupancy_db=st.session_state.occupancy_db,
                top_recs=top_3
            )
            st.components.v1.html(svg_content, height=340, scrolling=False)
        
            # SVG Map Legend
            st.markdown("""
            <div style="display:flex; flex-wrap:wrap; gap:6px; justify-content:center; font-size:0.7rem; color:#cbd5e1; background-color:#1e293b; padding:8px; border-radius:8px; border:1px solid #334155;">
                <span>📍 내 위치</span>
                <span>🟢 여유</span>
                <span>🟡 혼잡</span>
                <span>🔴 만원</span>
                <span>❌ 차단</span>
            </div>
            """, unsafe_allow_html=True)
        except Exception as e:
            st.error(f"Error rendering SVG Map: {e}")

        # Route Details & Safety Guidelines (stacked)
        st.markdown("---")
    
        try:
            # Route instructions details
            active_shelter_dict = next((s for s in SHELTER_DATABASE if s["id"] == selected_shelter_id), None)
            if active_shelter_dict:
                by_loc = active_shelter_dict["routesByLocation"].get(st.session_state.user_location_key, {})
                route_data = by_loc.get(st.session_state.disaster, {})
            
                # Resolve travel speed multiplier
                speed_factor = 1.0
                speed_label = "도보 대피"
                cond = st.session_state.profile["condition"]
                trans = st.session_state.profile["transport"]
            
                if cond == "disabled":
                    speed_factor = 2.0
                    speed_label = "교통약자 도보 (속도 지연)"
                elif cond == "pregnant":
                    speed_factor = 1.6
                    speed_label = "임산부 서행 대피"
                elif cond == "elderly":
                    speed_factor = 1.5
                    speed_label = "고령자 대피 서행"
                elif cond == "child":
                    speed_factor = 1.3
                    speed_label = "아동 보행 서행"
                
                minutes = route_data.get("timeFoot", 10) if route_data else 10
            
                if trans == "car":
                    minutes = route_data.get("timeCar", 3) if route_data else 3
                    speed_label = "차량 긴급 피난"
                elif trans == "wheelchair":
                    minutes = round(route_data.get("timeWheelchair", 15) * (1.2 if cond == "disabled" else 1.0)) if route_data else 15
                    speed_label = "휠체어/보행 보조기"
                else:
                    minutes = round(minutes * speed_factor)
                
                is_unusable = route_data.get("timeFoot") == 999 if route_data else True
            
                st.markdown("### 🗺️ 대피 경로 상세 안내")
                if is_unusable:
                    st.error("🚨 이 대피소는 현재 재난 위험 및 통제로 진입이 불가합니다! 다른 대피소의 안내 경로를 선택하십시오.")
                else:
                    st.markdown(f"**⏱️ 예상 대피 시간: 약 {minutes}분 ({speed_label})**")
                    st.markdown(f"**출발지:** {LOCATIONS[st.session_state.user_location_key]['name']}")
                    st.markdown(f"**상세 경로:** {route_data.get('instructions')}")
                
                    # Render warning if warning is present
                    warn_text = route_data.get("warning")
                    if warn_text:
                        st.warning(f"**⚠️ 위험 지대 우회 알림:** {warn_text}")
                        
                    # Arrival and Danger reporting buttons
                    st.markdown("---")
                    if st.session_state.phase == "arrived":
                        st.success(f"🎉 **{active_shelter_dict['name']} 대피소 도착 완료!**\n\n현재 대피소 내에 안전하게 대피한 상태입니다. 대피소 내부 안전 지침을 준수하시기 바랍니다.")
                        
                        col_arr_1, col_arr_2 = st.columns(2)
                        with col_arr_1:
                            if st.button("🚨 대피소 위험 상황 보고 (재탐색)", key="shelter_danger_report", use_container_width=True, type="secondary"):
                                st.session_state.overrides["building_danger"] = selected_shelter_id
                                st.session_state.overrides["obama_full"] = True
                                st.session_state.phase = "moving"
                                st.session_state.current_plan["target_shelter_id"] = None
                                
                                # Re-calculate
                                new_recs = calculate_recommendations()
                                new_best = next((r for r in new_recs if not r["isUnusable"]), None)
                                if new_best:
                                    st.session_state.current_plan["target_shelter_id"] = new_best["id"]
                                    reply_text = f"🚨 **긴급 위험 접수**: 현재 대피소 **{active_shelter_dict['name']}**의 위험 상황이 접수되었습니다. 즉시 해당 건물을 탈출하여 새로운 대피소인 **{new_best['name']}** (적합도 {new_best['finalScore']}점)으로 대피 경로를 변경하여 즉각 이동하십시오!"
                                else:
                                    reply_text = "🚨 **긴급 위험 접수**: 현재 대피소의 위험이 보고되었으나 주변 대피소가 모두 만원이거나 차단되었습니다. 즉시 인근 실내 최상층으로 이동하고 119 구조팀을 기다리십시오."
                                st.session_state.messages.append({"role": "assistant", "content": reply_text})
                                st.rerun()
                        with col_arr_2:
                            if st.button("🚶 대피 중 상태로 되돌리기", key="leave_shelter", use_container_width=True):
                                st.session_state.phase = "moving"
                                st.rerun()
                    else:
                        if st.button("📍 대피소 도착 완료", key="arrive_shelter", use_container_width=True, type="primary"):
                            st.session_state.phase = "arrived"
                            st.session_state.messages.append({
                                "role": "assistant",
                                "content": f"🎉 **{active_shelter_dict['name']} 대피소 도착 완료!** 대피소 내에 안전하게 대피하여 대기하여 주십시오. 혹시 건물이 흔들리거나 다른 위험 상황이 발생하면 챗봇에 알려주시거나 아래의 [🚨 대피소 위험 상황 보고] 버튼을 클릭해 즉시 다른 안전한 대피소를 안내받으실 수 있습니다."
                            })
                            st.rerun()
        except Exception as e:
            st.error(f"Error rendering Route Directions: {e}")
    
        try:
            # Action guidelines from Spine Safety KB
            st.markdown("### 💡 국민재난안전포털 대피 수칙")
            guidelines = SAFETY_GUIDELINES.get(st.session_state.disaster, [])
            for g in guidelines:
                st.markdown(f"- {g}")
        except Exception as e:
            st.error(f"Error rendering Safety Guidelines: {e}")

    