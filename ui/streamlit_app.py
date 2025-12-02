# ui/streamlit_app.py
import streamlit as st
from pathlib import Path
import sys
import random

root = Path(__file__).parent.parent
sys.path.append(str(root))
from client.RealTimeSportsChatbot import RealTimeSportsChatbot

st.set_page_config(page_title="BD Sports Live", page_icon="⚽", layout="wide")

st.markdown("""
<style>
    .live {background: #00ff00; padding:10px; border-radius:10px; color:black; font-weight:bold; text-align:center;}
    .goal {background:#ff1744; color:white; padding:15px; border-radius:15px; font-size:22px; margin:10px 0;}
    .match-card {background:#f0f0f0; padding:15px; border-radius:10px; margin:10px 0;}
</style>
""", unsafe_allow_html=True)

st.title("Bangladesh & World Sports Live")
st.markdown("### Today's Matches | Live Scores | Cricket | Football")

if "bot" not in st.session_state:
    with st.spinner("Initializing bot..."):
        st.session_state.bot = RealTimeSportsChatbot()
    st.success("Sports bot is ready!")

if "msgs" not in st.session_state:
    st.session_state.msgs = []

if st.button("Refresh"):
    st.session_state.bot.refresh()
    st.rerun()

col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("Live & Upcoming Matches")
    for m in st.session_state.bot.live_fixtures:
        if m["date"] >= "2025-12-01":
            with st.container():
                st.markdown(f"<div class='match-card'>", unsafe_allow_html=True)
                if m["status"] == "live":
                    st.markdown("<div class='live'>LIVE NOW</div>", unsafe_allow_html=True)
                    st.markdown(f"**{m['home_team']} {m.get('score', 'vs')} {m['away_team']}**")
                    st.caption(f"{m['competition']} • {m.get('current_minute', '?')}' • {m.get('note', '')}")
                    if random.random() < 0.1:  # Simulate GOAL for UI
                        st.markdown("<div class='goal'>GOAL!</div>", unsafe_allow_html=True)
                else:
                    st.markdown(f"**{m['home_team']} vs {m['away_team']}**")
                    st.caption(f"{m['competition']} • {m['time']} UTC • {m['venue']}")
                st.markdown("</div>", unsafe_allow_html=True)

with col2:
    st.subheader("Chat with Bot")
    for msg in st.session_state.msgs:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("What are today's matches? What's Bangladesh's score?"):
        st.session_state.msgs.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner(""):
                ans = st.session_state.bot.answer(prompt)
            st.markdown(ans)
        st.session_state.msgs.append({"role": "assistant", "content": ans})

st.markdown("---")
