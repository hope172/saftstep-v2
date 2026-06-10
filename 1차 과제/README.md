# SafeStep v3 — Disaster Decision Companion

SafeStep is a mobile-first "Disaster Decision Companion" designed to help users make step-by-step safe decisions during critical disaster events. It implements a strict Brain-Spine separation: the unified Google GenAI API (Gemini-2.0-flash) acts as the semantic **Brain** to analyze user text input, while deterministic rules, safety knowledge bases, and SVG mapping act as the robust **Spine**.

---

## 🚀 How to Run the App

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. (Optional) Set up your Gemini API Key in `.streamlit/secrets.toml`:
   ```toml
   GEMINI_API_KEY = "your-api-key-here"
   ```
   *Note: If no API key is provided, the app runs in **Demo Mode (LLM 미연결)** using a robust keyword-based rule fallback. The continuous loop, SVG mapping, and all three demo scripts function identically in both modes.*
3. Start the application:
   ```bash
   streamlit run app.py
   ```

---

## 🗺️ Demo Scripts

Here are three walk-through scenarios to demonstrate the continuous re-evaluation loop,stay-or-go decision support, and safety guardrails.

### Scenario ①: Target Shelter Capacity Override Mid-Move $\rightarrow$ Proactive Re-guidance
This scenario shows how the Spine handles real-time situation changes (like a shelter going full) without calling Gemini, immediately updating the user's plan.
1. In the sidebar under **👤 프로필 불러오기 (Preset)**, click **성인일반 (일인)** to quickly load a profile.
2. Select **한국외대 정문** as the starting location.
3. Observe that **한국외대 오바마홀** is selected as the top recommendation (1순위 추천) and highlighted on the map.
4. In the sidebar under **🚧 실시간 재난 시뮬레이터**, check the box **🚫 오바마홀 정원 초과 (Obama Hall Full)**.
5. Observe the immediate updates:
   - A warning alert is pushed to the chat feed: *"🚨 상황 업데이트: 방금 대피소 한국외대 오바마홀가 수용량 초과 또는 침수로 인해 폐쇄되었습니다. 지금 가장 가까운 대안 대피소인 이문초등학교 체육관로 대피 경로를 변경하여 즉시 이동해 주십시오."*
   - The map route changes dynamically to point to **이문초등학교 체육관**.
   - The dashboard updates **이문초등학교 체육관** as the active recommendation.

### Scenario ②: "건물 흔들렸어" Free-Form Text $\rightarrow$ Earthquake Immediate Action + Shelter
This scenario shows how free-form text input triggers an immediate shift in disaster type and provides immediate safety warnings.
1. Type **"건물이 흔들렸어 어떡해"** into the persistent chat box at the bottom and press Enter.
2. Observe that:
   - The app's disaster mode switches to **지진 발생 (Earthquake)**.
   - The Brain responds with a Korean empathy reply.
   - The **지진 대피소 추천 목록** (like 오바마홀 or 평화의전당) updates as the top recommendation because they have high seismic ratings.
   - An immediate-action guideline is highlighted under the route details card: *"엘리베이터 금지, 계단으로 이동하며 가방 등으로 머리를 보호하십시오."*

### Scenario ③: High-Ground Floor + Outside Flooding $\rightarrow$ Recommend Staying Put
This scenario shows how the stay-or-go decision changes to `shelter_in_place` based on the context of the user being on a high floor.
1. Change the disaster type tab at the top back to **🌊 호우/침수 (Flood)**.
2. In the chat box, type **"밖에는 물이 차오르고 있는데 나는 상가 3층에 있어"** and press Enter.
3. Observe that:
   - The Brain interprets the user is on an upper floor (3층) during a flood.
   - The recommended decision changes to **shelter_in_place (실내 대기)**.
   - The chat response advises the user that staying inside on a high floor is safer than attempting to cross flooded streets: *"현재 위치의 외부 도로 침수나 낙석 위험이 심각할 경우 고층 실내 대기(대피)가 안전합니다..."*
   - (Verification in Demo Mode): If you disconnect the `GEMINI_API_KEY` (Demo Mode badge visible), type the same message, and observe that it matches the fallback keywords `3층` and `물` to trigger the identical `shelter_in_place` advice.
