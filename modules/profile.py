
import streamlit as st
from datetime import datetime


def show_profile():

    st.markdown("## 👤 Student Profile")
    st.write("Manage your personal learning information.")

    # Default profile information
    if "student_profile" not in st.session_state:
        st.session_state.student_profile = {
            "picture": None,
            "university": "",
            "subjects": "",
            "goals": "",
            "created_at": datetime.now().strftime("%d %B %Y")
        }

    profile = st.session_state.student_profile

    st.markdown("### Profile Information")

    picture = st.file_uploader(
        "Profile Picture (Optional)",
        type=["png", "jpg", "jpeg"]
    )

    university = st.text_input(
        "University / College (Optional)",
        value=profile["university"]
    )

    subjects = st.text_input(
        "Favourite Subjects (Optional)",
        value=profile["subjects"]
    )

    goals = st.text_area(
        "Learning Goals (Optional)",
        value=profile["goals"]
    )

    st.caption(
        f"Account Created: {profile['created_at']}"
    )

    if st.button("💾 Save Profile"):
        profile["university"] = university
        profile["subjects"] = subjects
        profile["goals"] = goals

        if picture is not None:
            profile["picture"] = picture.getvalue()

        st.success("Profile saved successfully!")

    if profile["picture"]:
        st.image(profile["picture"], width=130)
