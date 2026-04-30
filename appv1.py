import streamlit as st
from groq import Groq
import os
from dotenv import load_dotenv

# 🔥 Import all modules
from ingredients_to_recipe import run_recipe
from week_meal_planner import run_planner
from grocery_buy_list import run_grocery   # ✅ NEW

# ---------- Load API ---------- local .env file
#load_dotenv()
#client = Groq(api_key=os.getenv("GROQ_API_KEY"))

client = Groq(api_key=st.secrets["GROQ_API_KEY"])
# ---------- Mode ----------
mode = st.selectbox(
    "Choose Feature",
    ["🍳 Recipe Generator", "📅 Weekly Meal Planner", "🛒 Grocery List Maker"]
)

# ---------- Routing ----------
if mode == "🍳 Recipe Generator":
    run_recipe(client)

elif mode == "📅 Weekly Meal Planner":
    run_planner(client)

elif mode == "🛒 Grocery List Maker":
    run_grocery(client)   # ✅ CALL FUNCTIONv1