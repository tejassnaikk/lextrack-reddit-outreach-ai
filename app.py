
import streamlit as st
import json
from pipeline import run_product

st.set_page_config(page_title="LexTrack AI – Reddit Outreach Planner", layout="wide")
st.title("LexTrack AI – Reddit Outreach Planner (Kaggle-only)")

# --- Session state to store multiple products ---
if "products" not in st.session_state:
    st.session_state.products = []

if "selected_idx" not in st.session_state:
    st.session_state.selected_idx = None

# --- Sidebar: Add a new product (dating app) ---
st.sidebar.header("Add a New Dating App")

with st.sidebar.form("add_product_form"):
    name = st.text_input("App name", value="TrailMatch")
    description = st.text_area(
        "Description",
        value="A niche dating app for hikers to find romantic partners who love outdoor adventures."
    )
    niche = st.text_input("Niche", value="hiking")
    audience = st.text_input("Target audience", value="Adults 20–35 who hike regularly")
    keywords_raw = st.text_input("Keywords (comma-separated)", value="hiking,outdoors,dating,relationships")
    top_n = st.slider("Top N subreddits", min_value=3, max_value=15, value=8)

    add_clicked = st.form_submit_button("➕ Add App")

if add_clicked:
    keywords = [k.strip() for k in keywords_raw.split(",") if k.strip()]
    product = {
        "name": name.strip(),
        "description": description.strip(),
        "niche": niche.strip(),
        "audience": audience.strip(),
        "keywords": keywords
    }
    st.session_state.products.append(product)
    st.session_state.selected_idx = len(st.session_state.products) - 1
    st.sidebar.success(f"Added: {product['name']}")

# --- Main: Choose which app to run ---
st.subheader("Select an App to Run")

if len(st.session_state.products) == 0:
    st.info("Add a dating app in the left sidebar to begin.")
    st.stop()

product_names = [p["name"] for p in st.session_state.products]
selected_name = st.selectbox(
    "Apps you've added",
    product_names,
    index=st.session_state.selected_idx if st.session_state.selected_idx is not None else 0
)

selected_product = next(p for p in st.session_state.products if p["name"] == selected_name)

col1, col2 = st.columns([1, 1])

with col1:
    st.write("### Current App Input")
    st.json(selected_product)

with col2:
    st.write("### Actions")
    run_clicked = st.button("🚀 Generate Outreach Plan", type="primary")
    clear_clicked = st.button("🗑️ Clear All Apps")

if clear_clicked:
    st.session_state.products = []
    st.session_state.selected_idx = None
    st.rerun()

# --- Run pipeline and show output ---
if run_clicked:
    with st.spinner("Running pipeline... (first run may take longer)"):
        plan = run_product(selected_product, top_n=top_n)

    st.success("Outreach plan generated!")

    st.write("## Recommended Subreddits")
    st.json(plan["recommended_subreddits"])

    st.write("## Post Drafts (templates)")
    st.json(plan["post_drafts"])

    st.download_button(
        "⬇️ Download JSON plan",
        data=json.dumps(plan, indent=2),
        file_name=f"{selected_product['name']}_posting_plan.json",
        mime="application/json"
    )