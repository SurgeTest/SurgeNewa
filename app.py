import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date

st.set_page_config(page_title="StFx MBB Tagging App", layout="wide")

# -----------------
# Init state
# -----------------
if "plays" not in st.session_state:
    st.session_state.plays = []
if "events" not in st.session_state:
    st.session_state.events = []
if "opponent" not in st.session_state:
    st.session_state.opponent = ""
if "game_date" not in st.session_state:
    st.session_state.game_date = date.today()
if "pending_play" not in st.session_state:
    st.session_state.pending_play = None
if "pending_result" not in st.session_state:
    st.session_state.pending_result = "0"

# -----------------
# Sidebar
# -----------------
st.sidebar.header("Game Info")
st.session_state.opponent = st.sidebar.text_input("Opponent", value=st.session_state.opponent)
st.session_state.game_date = st.sidebar.date_input("Date", value=st.session_state.game_date)

st.sidebar.markdown("---")
st.sidebar.header("Manage Plays")
new_play = st.sidebar.text_input("New play name")
if st.sidebar.button("Add Play"):
    if new_play.strip() and new_play not in st.session_state.plays:
        st.session_state.plays.append(new_play.strip())

if st.session_state.plays:
    play_to_delete = st.sidebar.selectbox("Delete play", ["—"] + st.session_state.plays)
    if play_to_delete != "—" and st.sidebar.button("Delete Selected"):
        st.session_state.plays = [p for p in st.session_state.plays if p != play_to_delete]
        st.session_state.events = [e for e in st.session_state.events if e["Play"] != play_to_delete]

if st.sidebar.button("Clear All Plays"):
    st.session_state.plays = []
    st.session_state.events = []

# -----------------
# Main Title
# -----------------
st.title("StFx MBB Tagging App")
st.subheader("Tag Plays")

# -----------------
# Tagging buttons
# -----------------
cols = st.columns(3)
for i, play in enumerate(st.session_state.plays):
    if cols[i % 3].button(play, key=f"btn_{play}"):
        st.session_state.pending_play = play

# -----------------
# Result prompt
# -----------------
if st.session_state.pending_play:
    with st.form("result_form", clear_on_submit=True):
        st.write(f"Result for **{st.session_state.pending_play}**")
        choice = st.radio("Select result:", ["0", "1", "2", "3", "Foul"], horizontal=True)
        submitted = st.form_submit_button("Confirm")
        if submitted:
            points = 0 if choice == "Foul" else int(choice)
            st.session_state.events.append({
                "Date": st.session_state.game_date.isoformat(),
                "Opponent": st.session_state.opponent,
                "Play": st.session_state.pending_play,
                "Result": choice,
                "Points": points,
                "Success": points > 0,
            })
            st.session_state.pending_play = None

# -----------------
# Data summary
# -----------------
def make_summary(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["Play", "Attempts", "Points", "PPP", "Frequency", "Success Rate"])
    g = df.groupby("Play")
    attempts = g.size().rename("Attempts")
    points = g["Points"].sum()
    successes = g["Success"].sum()
    total_attempts = attempts.sum()
    summary = pd.DataFrame({
        "Play": attempts.index,
        "Attempts": attempts.values,
        "Points": points.values,
        "PPP": (points/attempts).round(3),
        "Frequency": ((attempts/total_attempts)*100).round(1),
        "Success Rate": ((successes/attempts)*100).round(1),
    })
    return summary.sort_values("Attempts", ascending=False)

events_df = pd.DataFrame(st.session_state.events)
summary_df = make_summary(events_df)

st.markdown("---")
st.subheader("Summary Table")
st.dataframe(summary_df, use_container_width=True)

# Chart
st.subheader("Summary Chart")
metric = st.selectbox("Chart metric", ["Attempts", "Points", "PPP", "Frequency", "Success Rate"], index=2)
if not summary_df.empty:
    fig = px.bar(summary_df, x="Play", y=metric, text=metric, title=f"{metric} by Play")
    fig.update_traces(texttemplate="%{text}", textposition="outside")
    st.plotly_chart(fig, use_container_width=True)

# Raw log
with st.expander("Raw Event Log"):
    st.dataframe(events_df, use_container_width=True)

# -----------------
# Export
# -----------------
if not events_df.empty:
    st.download_button("Download Summary CSV", summary_df.to_csv(index=False).encode(),
                       file_name=f"summary_{st.session_state.game_date}_{st.session_state.opponent}.csv")
    st.download_button("Download Raw Events CSV", events_df.to_csv(index=False).encode(),
                       file_name=f"events_{st.session_state.game_date}_{st.session_state.opponent}.csv")
