"""Entry point: defines the navigation menu (so the first page is called 'Home')."""
import streamlit as st

st.set_page_config(page_title="Kenya Maternal & Child Health", page_icon="🇰🇪", layout="wide")

pages = [
    st.Page("home.py", title="Home", icon="🏠", default=True),
    st.Page("pages/1_Map_Explorer.py", title="Map Explorer", icon="🗺️"),
    st.Page("pages/2_Who_Is_Left_Behind.py", title="Who Is Left Behind", icon="👩‍👧"),
    st.Page("pages/3_Living_Conditions.py", title="Living Conditions", icon="🏘️"),
    st.Page("pages/4_Models_A_vs_B.py", title="Models: A vs B", icon="🤖"),
    st.Page("pages/5_County_Groups.py", title="County Groups", icon="🧩"),
    st.Page("pages/6_Child_Health.py", title="Child Health", icon="👶"),
    st.Page("pages/7_Recommendations.py", title="Recommendations", icon="📌"),
]
st.navigation(pages).run()
