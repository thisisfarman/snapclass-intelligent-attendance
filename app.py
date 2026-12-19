
import streamlit as st

from src.screens.home_screen import home_screen
from src.screens.student_screen import student_screen
from src.screens.teacher_screen import teacher_screen
from src.components.create_dialogue import auto_enroll
from ui.base_layout import style_base_layout


def main():

    st.set_page_config(
        page_title='SnapClass Making Attendance Faster using Ai',
        page_icon='https://i.ibb.co/YTYGn5qV/logo.png'
    )
    if "login_type" not in st.session_state:
        st.session_state["login_type"] = None

    
    style_base_layout()

    
    join_code = st.query_params.get("join-code")

   
    if join_code:

        if st.session_state.get("login_type") != "student":
            st.session_state["login_type"] = "student"

        if (
            st.session_state.get("is_logged_in")
            and st.session_state.get("user_role") == "student"
        ):
            auto_enroll(join_code)

    
    match st.session_state.get("login_type"):

        case "teacher":
            teacher_screen()

        case "student":
            student_screen()

        case _:
            home_screen()


if __name__ == "__main__":
    main()
