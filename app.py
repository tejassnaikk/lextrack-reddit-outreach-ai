import streamlit as st
import json
from pipeline import run

st.title("LexTrack AI – Reddit Outreach Planner")

if st.button("Generate Outreach Plan"):
    plan = run()   # uses product info inside pipeline.py
    st.json(plan)