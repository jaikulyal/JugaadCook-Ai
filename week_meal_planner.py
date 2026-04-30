import streamlit as st
import re
import json

def extract_json(text):
    try:
        json_str = re.search(r'\[.*\]', text, re.DOTALL).group(0)
        return json.loads(json_str)
    except Exception as e:
        print("JSON Extraction Error:", e)
        return None
    
def run_planner(client):

    st.title("📅 Smart Weekly Meal Planner")

    diet = st.selectbox("🥗 Diet", ["Vegetarian", "Non-Vegetarian"])
    time_pref = st.selectbox("⏱ Time", ["Quick", "Balanced", "Elaborate"])
    budget = st.selectbox("💰 Budget", ["Low", "Medium", "Flexible"])

    # ✅ Dal Input
    dals_input = st.text_input(
        "🥣 Enter 5-7 dals/pulses (comma separated)",
        placeholder="rajma, chana, moong, toor, masoor"
    )

    if "plan" not in st.session_state:
        st.session_state.plan = None

    if st.button("Generate Weekly Plan"):

        dal_list = [d.strip().lower() for d in dals_input.split(",") if d.strip()]

        if len(dal_list) < 5:
            st.warning("Enter at least 5 dals")
            st.stop()

        # ✅ Ensure 7 UNIQUE dals
        extra_dals_pool = [
            "urad", "lobia", "kulthi", "green peas", "black chana",
            "yellow peas", "horse gram"
        ]

        for d in extra_dals_pool:
            if len(dal_list) >= 7:
                break
            if d not in dal_list:
                dal_list.append(d)

        dal_list = dal_list[:7]  # ensure exactly 7

        with st.spinner("Planning your week... 🧠"):

            prompt = f"""
You are an expert Indian home chef.

Create a 7-day Indian meal plan.

User Preferences:
- Diet: {diet}
- Cooking Time: {time_pref}
- Budget: {budget}

MANDATORY DAL USAGE:
Use these dals EXACTLY once each for lunch (no repetition):
{dal_list}

STRICT RULES:
- Return ONLY valid JSON
- No explanation
- MUST return EXACTLY 7 items
- Lunch MUST be: dal (from list) + rice + simple side
- Each day MUST use a DIFFERENT dal from the list

FORMAT:
[
  {{
    "day": "Day 1",
    "breakfast": "",
    "lunch": "",
    "dinner": ""
  }}
]
"""

            # ✅ FIRST CALL
            response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7
            )

            result = response.choices[0].message.content
            plan = extract_json(result)

            # 🔁 RETRY FIX
            if not plan:
                response = client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    messages=[
                        {"role": "system", "content": "Return ONLY valid JSON array."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.3
                )
                result = response.choices[0].message.content
                plan = extract_json(result)

            if not plan:
                st.error("❌ Failed to generate plan")
                st.code(result)
                return

            # ✅ SAVE
            st.session_state.plan = plan

    # ---------- DISPLAY ----------
    if st.session_state.plan:

        for d in st.session_state.plan:

            st.subheader(d.get("day", ""))

            st.write(f"🍳 Breakfast: {d.get('breakfast', '')}")
            st.write(f"🍛 Lunch: {d.get('lunch', '')}")
            st.write(f"🌙 Dinner: {d.get('dinner', '')}")

            st.divider()