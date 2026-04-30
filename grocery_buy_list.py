import streamlit as st
import json
import re
import urllib.parse
# ---------- Utils ----------
def extract_json(text):
    try:
        return json.loads(text)
    except:
        pass

    try:
        start = text.find("{")
        end = text.rfind("}") + 1
        if start != -1 and end != -1:
            return json.loads(text[start:end])
    except:
        pass

    return None


# ---------- MAIN FUNCTION ----------
def run_grocery(client):

    st.title("🛒 Smart Grocery List Maker")
    st.write("Generate a weekly grocery list based on your family size.")

    # ✅ ---------- SESSION INIT ----------
    if "grocery" not in st.session_state:
        st.session_state.grocery = None

    if "cart" not in st.session_state:
        st.session_state.cart = []

    # ---------- Inputs ----------
    family_size = st.slider("👨‍👩‍👧‍👦 Family members", 1, 10, 3)

    planner_dals = st.session_state.get("dals", "")

    dals_input = st.text_input(
        "🥣 Dals/Legumes",
        value=planner_dals,
        placeholder="rajma, chana, moong, toor"
    )

    generate_btn = st.button("Generate Grocery List 🛒")

    # ---------- GENERATE ----------
    if generate_btn:

        dal_list = [d.strip() for d in dals_input.split(",") if d.strip()]

        if len(dal_list) < 3:
            st.warning("Please enter at least 3 dals")
            st.stop()

        with st.spinner("Preparing grocery list... 🧠"):

            total_dal_grams = family_size * 350
            per_dal = int(total_dal_grams / len(dal_list))

            grocery_prompt = f"""
You are an expert Indian household planner.

Create a COMPLETE weekly grocery list.

INPUT:
- Family size: {family_size}
- Dals: {", ".join(dal_list)}
- Each dal approx: {per_dal} grams

STRICT RULES:
- Return ONLY valid JSON object
- No text outside JSON
- Include:
    Vegetables, Fruits, Grains, Pulses, Dairy, Spices
    
DAL QUANTITY LOGIC (VERY IMPORTANT):
- Assume 1 person consumes ~50g raw dal per meal
- Lunch has dal every day for 7 days
- Total dal per person per week = 350g
- Total dal needed = family_size × 350g
- Divide total dal equally across all given dals
- Example:
  If 4 people → 4 × 350g = 1400g total
  If 7 dals → each dal ≈ 200g
-1 kg (262g × 4) : Do not show any calculation in the output, just provide the final quantity for each dal based on the logic above.  
RULES:
- Quantities should be realistic for 1 week
- Use units: kg, grams, liters
- Include:
    - Vegetables
    - Fruits (add 2–3 seasonal fruits)
    - Grains
    - Pulses (MUST include all input dals with calculated quantity)
    - Dairy
    - Spices
    - Basic kitchen items

- Avoid duplicates
- Keep it practical for Indian households

OUTPUT FORMAT (STRICT JSON):
{{
  "Vegetables": [{{"item": "", "quantity": ""}}],
  "Fruits": [{{"item": "", "quantity": ""}}],
  "Grains": [{{"item": "", "quantity": ""}}],
  "Pulses": [{{"item": "", "quantity": ""}}],
  "Dairy": [{{"item": "", "quantity": ""}}],
  "Spices": [{{"item": "", "quantity": ""}}]
}}
"""

            response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[{"role": "user", "content": grocery_prompt}],
                temperature=0.3
            )

            result = response.choices[0].message.content
            grocery = extract_json(result)

            # 🔁 Retry once
            if not grocery:
                response = client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    messages=[
                        {"role": "system", "content": "Return ONLY valid JSON object."},
                        {"role": "user", "content": grocery_prompt}
                    ],
                    temperature=0.2
                )
                result = response.choices[0].message.content
                grocery = extract_json(result)

            if not grocery:
                st.error("❌ Failed to generate grocery list")
                st.code(result)
                st.stop()

            # ✅ SAVE TO SESSION (CRITICAL FIX)
            st.session_state.grocery = grocery


    # ---------- DISPLAY ----------
    if st.session_state.grocery:

        grocery = st.session_state.grocery

        st.title("🛒 Weekly Grocery List")

        for category, items in grocery.items():
            st.subheader(category)

            for idx, item in enumerate(items):

                col1, col2, col3 = st.columns([4, 2, 1])

                with col1:
                    st.markdown(f"**{item.get('item')}**")

                with col2:
                    st.write(item.get("quantity"))

                with col3:
                    if st.button("➕", key=f"{category}_{idx}"):

                        # avoid duplicates
                        if item not in st.session_state.cart:
                            st.session_state.cart.append(item)
                            st.toast(f"{item.get('item')} added 🛒")

            st.divider()

    # ---------- CART ----------
    st.markdown("---")
    st.title("🛍️ Your Cart")

    if st.session_state.cart:

        for i, item in enumerate(st.session_state.cart):

            col1, col2 = st.columns([4, 1])

            with col1:
                st.write(f"{item['item']} — {item['quantity']}")

            with col2:
                if st.button("❌", key=f"remove_{i}"):
                    st.session_state.cart.pop(i)
                    st.rerun()

        if st.button("🧾 Checkout"):
            st.success("✅ Order placed (Demo)")
            st.session_state.cart = []
        
        for category, items in st.session_state.grocery.items():

            item_names = [i["item"] for i in items]
            query = " ".join(item_names)

            url = "https://blinkit.com/s/?q=" + urllib.parse.quote(query)

            st.link_button(f"Buy {category} on Blinkit", url)
               

        """if st.session_state.cart:

    # Convert cart items → search query
            item_names = [item["item"] for item in st.session_state.cart]
            search_query = " ".join(item_names)

            blinkit_url = "https://blinkit.com/s/?q=" + urllib.parse.quote(search_query)

            st.link_button("🛒 Order on Blinkit", blinkit_url)"""
    else:
        st.info("Cart is empty")