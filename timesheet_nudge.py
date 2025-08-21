import streamlit as st
from datetime import datetime, date
import pandas as pd

# --------------------------
# App & Page Setup
# --------------------------
st.set_page_config(page_title="AI Timesheet Buddy", page_icon="🕒", layout="centered")
st.title("🕒 AI Timesheet Buddy – Enterprise Nudge (Demo)")

# --------------------------
# Session State (per user)
# --------------------------
if "last_filled_date" not in st.session_state:
    st.session_state.last_filled_date = None  # date when user last clicked "Fill"
if "streak" not in st.session_state:
    st.session_state.streak = 0               # consecutive filled days
if "status" not in st.session_state:
    st.session_state.status = "Not Filled"    # "Filled ✅" / "❌ Missed Today" / "Not Filled"
if "today_initialized" not in st.session_state:
    st.session_state.today_initialized = date.today()  # to reset next day

# Daily reset (when a new day starts)
if st.session_state.today_initialized != date.today():
    st.session_state.today_initialized = date.today()
    st.session_state.status = "Not Filled"
    # do NOT change streak here (it changes only when missed or filled)

# --------------------------
# Helpers
# --------------------------
def fill_timesheet():
    """Mark today's timesheet as filled and update streak."""
    today = date.today()
    # If yesterday (or earlier) wasn't filled and status still "Not Filled" by EOD, streak reset happens in miss_timesheet()
    st.session_state.last_filled_date = today
    # If today not yet marked missed, continue/increase streak
    if st.session_state.status != "❌ Missed Today":
        st.session_state.streak = (st.session_state.streak or 0) + 1
    else:
        # If already marked missed today then filling later shouldn't happen in real system,
        # but for demo, allow: set streak to 1
        st.session_state.streak = 1
    st.session_state.status = "Filled ✅"

def miss_timesheet():
    """Mark today as missed and reset streak."""
    st.session_state.status = "❌ Missed Today"
    st.session_state.streak = 0

def streak_progress(streak, milestone=7):
    """Return a progress ratio towards a milestone."""
    return min(streak / milestone, 1.0)

# --------------------------
# Sidebar Controls
# --------------------------
st.sidebar.header("⚙️ Controls")
role = st.sidebar.radio("Choose View", ["Employee", "Manager"])
mode = st.sidebar.radio("Mode", ["Real-Time", "Demo"])

# In Demo mode, allow slot/time selection
demo_slot = None
if mode == "Demo":
    demo_slot = st.sidebar.radio("Choose Slot", ["Morning (11 AM)", "Evening (4 PM)", "After 5 PM"])

# Current system time
now = datetime.now()
current_date = date.today()
st.caption(f"Today: {current_date.strftime('%d-%b-%Y')}  •  Current Time: {now.strftime('%I:%M %p')}")

# --------------------------
# EMPLOYEE VIEW
# --------------------------
if role == "Employee":
    st.subheader("👤 Employee View")

    # Decide current slot (Real-Time vs Demo)
    slot = None
    if mode == "Real-Time":
        if now.hour == 11:
            slot = "Morning"
        elif now.hour == 16:
            slot = "Evening"
        elif now.hour >= 17:
            slot = "After 5 PM"
    else:  # Demo mode
        if "Morning" in demo_slot:
            slot = "Morning"
        elif "Evening" in demo_slot:
            slot = "Evening"
        else:
            slot = "After 5 PM"

    # Call-to-Action Nudges & Outcomes
    if slot == "Morning":
        if st.session_state.last_filled_date == current_date:
            st.success("✅ You already filled your timesheet today.")
        else:
            st.warning("⏰ **Action Required:** Morning nudge – please fill your timesheet now.")
            if st.button("✅ Fill Timesheet (Morning)"):
                fill_timesheet()

    elif slot == "Evening":
        if st.session_state.last_filled_date == current_date:
            st.success("✅ Timesheet already filled earlier today.")
        else:
            st.error("🚨 **Urgent:** You missed the morning slot. Please fill before EOD.")
            if st.button("✅ Fill Timesheet (Evening)"):
                fill_timesheet()

    elif slot == "After 5 PM":
        if st.session_state.last_filled_date != current_date:
            # Mark missed and show a clear message
            if st.session_state.status != "❌ Missed Today":
                miss_timesheet()
            st.error("⚠️ Timesheet **not filled today**. Streak **reset to 0**.")
        else:
            st.success("✅ You filled your timesheet earlier today. No further action needed.")

    else:
        # No active nudge window right now (Real-Time before 11 or between windows)
        if st.session_state.last_filled_date == current_date:
            st.success("✅ Timesheet already filled today.")
        else:
            st.info("ℹ️ No active nudge right now. Next nudges: **11 AM** and **4 PM**.")

    # Status Panel
    st.markdown("---")
    st.subheader("📊 Your Daily Status")
    col1, col2 = st.columns(2)
    with col1:
        st.write(f"**Today:** {st.session_state.status}")
    with col2:
        st.write(f"**Streak:** {st.session_state.streak} days")

    st.progress(streak_progress(st.session_state.streak, milestone=7))
    if st.session_state.streak in [5, 10, 20]:
        st.info(f"🏅 Milestone reached: **{st.session_state.streak}-day streak**")

# --------------------------
# MANAGER VIEW
# --------------------------
else:
    st.subheader("👥 Manager Dashboard")

    # Mock team data (and reflect current user's demo state in it)
    employees = [
        {"name": "Deepika", "streak": 2, "status": "Filled ✅"},
        {"name": "Ravi",    "streak": 5, "status": "Filled ✅"},
        {"name": "Ananya",  "streak": 0, "status": "❌ Missed Today"},
        {"name": "Karthik", "streak": 3, "status": "Filled ✅"},
    ]

    # Reflect current demo user's latest status into the table (assume "Deepika" is you)
    for row in employees:
        if row["name"].lower() == "deepika":
            row["status"] = st.session_state.status
            row["streak"] = st.session_state.streak

    df = pd.DataFrame(employees)

    # Summary metrics
    total = len(df)
    filled = int((df["status"] == "Filled ✅").sum())
    missed = int((df["status"] == "❌ Missed Today").sum())

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Associates", total)
    c2.metric("Filled Today", filled)
    c3.metric("Missed Today", missed)

    st.markdown("### Team Status")
    st.dataframe(df.style.map(
        lambda v: "color: green; font-weight: 600;" if v == "Filled ✅"
        else ("color: red; font-weight: 600;" if v == "❌ Missed Today" else ""),
        subset="status"
    ))

    st.markdown("### Streak Distribution")
    st.bar_chart(df.set_index("name")["streak"])

    st.markdown("---")
    st.caption("Note: This is a safe demo. In production, this would integrate with Ultimatix for real-time data & SSO.")
