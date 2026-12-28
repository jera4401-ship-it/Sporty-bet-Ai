import json
import streamlit as st
from google import genai
from google.genai import types
from PIL import Image

st.set_page_config(page_title="SportyBet Virtuals Picker", layout="centered")
st.title("SportyBet Virtuals Picker")

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

num_picks = st.slider("Top games to pick:", min_value=1, max_value=5, value=2)
max_odds = st.slider("Max allowed odds (skips risky games):", min_value=1.15, max_value=2.50, value=1.55, step=0.05)

uploaded_file = st.file_uploader("Upload SportyBet screenshot", type=["png", "jpg", "jpeg"])

if uploaded_file:
    image = Image.open(uploaded_file)
    st.image(image, width="stretch")

    if st.button("Get Top Picks"):
        with st.spinner("Detecting market and analyzing..."):
            prompt = """
            Read this SportyBet Instant Virtuals screenshot.
            1. Detect the active market tab: "1X2", "1X2 - 1UP", or "1X2 - 2UP".
            2. Read ONLY the 1, X, and 2 columns for every match row.
            3. Pick the lowest odd outcome per match (tailor the reason to 1X2, 1UP, or 2UP).

            Return ONLY JSON:
            {
              "detected_market": "1X2" | "1X2 - 1UP" | "1X2 - 2UP",
              "market_summary": "1 short sentence",
              "matches": [
                {
                  "match": "Home vs Away",
                  "winner": "Team Name or Draw",
                  "odds": 1.45,
                  "reason": "1 short sentence"
                }
              ]
            }
            """
            try:
                image = image.convert("RGB")
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=[image, prompt],
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json"
                    ),
                )
                raw = (
                    response.text.strip()
                    .removeprefix("```json")
                    .removeprefix("```")
                    .removesuffix("```")
                    .strip()
                )
                data = json.loads(raw)
            except Exception as e:
                st.error(f"API Error: {e}")
                st.stop()

            valid = [
                m for m in data.get("matches", [])
                if m.get("odds") is not None and float(m["odds"]) <= max_odds
            ]
            valid.sort(key=lambda x: float(x["odds"]))
            top = valid[:num_picks]

            st.success(f"**Market:** {data.get('detected_market', 'Unknown')}")
            if data.get("market_summary"):
                st.caption(data["market_summary"])

            if not top:
                st.warning(f"No safe games under {max_odds:.2f} odds in this round. Skip and upload the next round.")
            else:
                combined_prob = 1.0
                combined_odds = 1.0
                for i, item in enumerate(top, 1):
                    odd = float(item["odds"])
                    prob = 1 / odd
                    combined_prob *= prob
                    combined_odds *= odd
                    st.markdown(
                        f"**{i}. {item['match']}** → **{item['winner']}** (`{odd:.2f}` | ~{prob*100:.0f}%)"
                    )
                    if item.get("reason"):
                        st.caption(f"↳ {item['reason']}")

                st.info(
                    f"**Combined Odds:** `{combined_odds:.2f}` | **Est. Slip Probability:** ~{combined_prob*100:.0f}%"
                )
                if len(top) < num_picks:
                    st.caption(f"Only {len(top)} game(s) met your max odds limit of {max_odds:.2f}.")
