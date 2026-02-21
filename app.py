import streamlit as st
import json
from pipeline import run

st.title("LexTrack AI – Reddit Outreach Planner")

st.subheader("Product Configuration")
name = st.text_input("Product Name", value="TrailMatch")
description = st.text_area("Description", value="A niche dating app for hikers to find romantic partners who love outdoor adventures.")
niche = st.text_input("Niche", value="hiking")
audience = st.text_input("Target Audience", value="Adults 20–35 who hike regularly and want a partner with the same lifestyle.")
keywords_raw = st.text_input("Keywords (comma-separated)", value="hiking, outdoors, dating, relationships")

if st.button("Generate Outreach Plan"):
    product = {
        "name": name,
        "description": description,
        "niche": niche,
        "audience": audience,
        "keywords": [k.strip() for k in keywords_raw.split(",") if k.strip()]
    }

    with st.spinner("Running pipeline — this may take a minute on first run..."):
        try:
            plan = run(product)
            st.success("Plan generated!")
            st.json(plan)
        except FileNotFoundError as e:
            st.error(f"Dataset not found: {e}")
        except Exception as e:
            st.error(f"Pipeline failed: {e}")