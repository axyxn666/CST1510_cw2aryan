"""Streamlit earthquake dashboard with bcrypt login and private CRUD records."""

from datetime import date, datetime, time, timezone

import pandas as pd
import streamlit as st

from app_model.db import connect_db, initialise_db
from app_model.records import create_record, delete_record, get_records, update_record
from app_model.schema import login_user, register_user
from load_data import EarthquakeData

st.set_page_config(page_title="Earthquake Monitor", page_icon="🌍", layout="wide")
st.title("🌍 Earthquake Monitor")
st.caption("Explore recent USGS earthquake activity and keep your own event records.")


@st.cache_data(show_spinner=False)
def load_earthquakes() -> pd.DataFrame:
    return EarthquakeData().load()


connection = connect_db()
initialise_db(connection)

if "user" not in st.session_state:
    st.session_state.user = None


def authentication_screen() -> None:
    """Render the public sign-in and account registration forms."""
    login_tab, register_tab = st.tabs(["Sign in", "Create account"])
    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Username", key="login_username")
            password = st.text_input("Password", type="password", key="login_password")
            submitted = st.form_submit_button("Sign in", type="primary")
        if submitted:
            user = login_user(connection, username, password)
            if user:
                st.session_state.user = {"id": user["id"], "username": user["username"]}
                st.rerun()
            st.error("Username or password is incorrect.")
    with register_tab:
        with st.form("register_form"):
            username = st.text_input("Choose a username", key="register_username")
            password = st.text_input("Choose a password", type="password", key="register_password")
            confirm = st.text_input("Confirm password", type="password")
            submitted = st.form_submit_button("Create account")
        if submitted:
            if password != confirm:
                st.error("The passwords do not match.")
            else:
                success, message = register_user(connection, username, password)
                (st.success if success else st.error)(message)


def earthquake_dashboard() -> None:
    """Show the public data, summary metrics, filters and magnitude chart."""
    try:
        earthquakes = load_earthquakes()
    except (OSError, ValueError, pd.errors.ParserError) as error:
        st.error(f"Earthquake data could not be loaded: {error}")
        st.info("Check that DATA/raw.csv exists and contains the expected USGS columns.")
        return

    if earthquakes.empty:
        st.warning("There are no valid earthquake rows in the CSV yet.")
        return

    minimum, maximum = float(earthquakes.mag.min()), float(earthquakes.mag.max())
    low, high = st.slider("Magnitude range", 0.0, max(10.0, maximum),
                          (max(0.0, minimum), maximum), step=0.1)
    view = earthquakes[earthquakes.mag.between(low, high)]
    c1, c2, c3 = st.columns(3)
    c1.metric("Events in range", f"{len(view):,}")
    c2.metric("Largest magnitude", f"{view.mag.max():.1f}" if not view.empty else "—")
    c3.metric("Tsunami flagged", f"{int(view.tsunami.sum()):,}")

    left, right = st.columns([3, 2])
    with left:
        st.subheader("Magnitude distribution")
        if view.empty:
            st.info("No events fall inside this magnitude range.")
        else:
            bins = pd.cut(view["mag"], bins=[-float("inf"), 2, 3, 4, 5, 6, 7, float("inf")],
                          labels=["<2", "2–3", "3–4", "4–5", "5–6", "6–7", "7+"])
            st.bar_chart(bins.value_counts(sort=False).rename("Events"))
    with right:
        st.subheader("Recent events")
        st.dataframe(view[["time", "place", "mag", "depth_km", "tsunami"]].head(100),
                     use_container_width=True, hide_index=True)
    st.caption("Source: USGS Earthquake Hazards Program. The dashboard reads the local CSV snapshot in DATA/raw.csv.")


def record_manager(owner_id: int) -> None:
    """Create, edit and delete records attached to the current account."""
    st.subheader("My earthquake records")
    st.caption("These saved records are private to your account and stored in SQLite.")
    add_tab, edit_tab, delete_tab = st.tabs(["Add record", "Edit record", "Delete record"])
    with add_tab:
        with st.form("create_record"):
            col_a, col_b = st.columns(2)
            event_date = col_a.date_input("Date", value=date.today(), key="new_date")
            event_time = col_b.time_input("Time (UTC)", value=time(12, 0), key="new_time")
            place = st.text_input("Location", key="new_place")
            col_c, col_d = st.columns(2)
            magnitude = col_c.number_input("Magnitude", 0.0, 10.0, 3.0, 0.1, key="new_mag")
            depth = col_d.number_input("Depth (km)", 0.0, 800.0, 10.0, 0.5, key="new_depth")
            tsunami = st.checkbox("Tsunami alert", key="new_tsunami")
            notes = st.text_area("Notes", key="new_notes")
            submitted = st.form_submit_button("Save record", type="primary")
        if submitted:
            if not place.strip():
                st.error("Enter a location before saving.")
            else:
                timestamp = datetime.combine(event_date, event_time, tzinfo=timezone.utc).isoformat()
                create_record(connection, owner_id, timestamp, place, magnitude, depth, tsunami, notes)
                st.success("Record saved.")
                st.rerun()

    records = get_records(connection, owner_id)
    if records:
        st.dataframe(pd.DataFrame([dict(row) for row in records]).drop(columns=["owner_id"]),
                     use_container_width=True, hide_index=True)
        labels = {f"#{row['id']} · {row['place']} · M{row['magnitude']:.1f}": row for row in records}
        with edit_tab:
            selection = st.selectbox("Choose a record", list(labels), key="edit_select")
            record = labels[selection]
            existing_date = pd.to_datetime(record["event_time"], utc=True).date()
            existing_time = pd.to_datetime(record["event_time"], utc=True).time().replace(tzinfo=None)
            with st.form("update_record"):
                col_a, col_b = st.columns(2)
                edit_date = col_a.date_input("Date", value=existing_date, key="edit_date")
                edit_time = col_b.time_input("Time (UTC)", value=existing_time, key="edit_time")
                edit_place = st.text_input("Location", value=record["place"], key="edit_place")
                col_c, col_d = st.columns(2)
                edit_mag = col_c.number_input("Magnitude", 0.0, 10.0, float(record["magnitude"]), 0.1, key="edit_mag")
                edit_depth = col_d.number_input("Depth (km)", 0.0, 800.0, float(record["depth_km"]), 0.5, key="edit_depth")
                edit_tsunami = st.checkbox("Tsunami alert", bool(record["tsunami"]), key="edit_tsunami")
                edit_notes = st.text_area("Notes", value=record["notes"], key="edit_notes")
                submitted = st.form_submit_button("Update record")
            if submitted:
                timestamp = datetime.combine(edit_date, edit_time, tzinfo=timezone.utc).isoformat()
                update_record(connection, record["id"], owner_id, timestamp, edit_place,
                              edit_mag, edit_depth, edit_tsunami, edit_notes)
                st.success("Record updated.")
                st.rerun()
        with delete_tab:
            selection = st.selectbox("Choose a record to remove", list(labels), key="delete_select")
            record = labels[selection]
            if st.button("Delete selected record", type="secondary"):
                delete_record(connection, record["id"], owner_id)
                st.success("Record deleted.")
                st.rerun()
    else:
        with edit_tab:
            st.info("Add a record first to edit it.")
        with delete_tab:
            st.info("Add a record first to delete it.")


user = st.session_state.user
if user is None:
    st.info("Sign in or create an account to open the dashboard and manage records.")
    authentication_screen()
else:
    with st.sidebar:
        st.write(f"Signed in as **{user['username']}**")
        page = st.radio("Page", ["Earthquake dashboard", "My records"])
        if st.button("Sign out"):
            st.session_state.user = None
            st.rerun()
    if page == "Earthquake dashboard":
        earthquake_dashboard()
    else:
        record_manager(user["id"])

connection.close()
