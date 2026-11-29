"""EagleRadar web app (Streamlit).

uv run streamlit run src/eagleradar/app.py
"""

import streamlit as st

from eagleradar.ui.layout import USER_KEY, footer, header, setup_page

# Bis der Login fertig ist: Demo-Personen wie im Mockup, eine pro Rolle
DEMO_USERS = {
    "einsatz": {"name": "Tom Becker", "role": "einsatz", "org": "Feuerwehr"},
    "analyse": {"name": "Mira Lehmann", "role": "analyse", "org": ""},
}
st.session_state.setdefault(USER_KEY, DEMO_USERS["einsatz"])

setup_page()
header(active="karte")

if st.session_state[USER_KEY] is None:
    st.subheader("Du bist abgemeldet")
    st.caption("Die Login-Seite folgt. Bis dahin mit einem Demo-Profil anmelden:")
    with st.container(horizontal=True):
        if st.button(":material/local_fire_department: Als Einsatzkraft", type="primary"):
            st.session_state[USER_KEY] = DEMO_USERS["einsatz"]
            st.rerun()
        if st.button(":material/bar_chart: Als Analyst:in"):
            st.session_state[USER_KEY] = DEMO_USERS["analyse"]
            st.rerun()

footer()
