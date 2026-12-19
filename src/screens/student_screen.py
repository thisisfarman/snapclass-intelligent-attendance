
import time
import numpy as np
from PIL import Image
import streamlit as st

from src.components.subject_card import subject_card
from src.components.create_dialogue import enroll_dialoue
from src.batabase.db import (
    create_student,
    get_all_students,
    get_student_attendance,
    get_student_subject,
    unenroll_student_from_subject,
)
from src.components.footer import footer_dashboard
from src.components.home_header import header_dashboard

from src.pipelines.face_pipeline import (
    get_face_embeddings,
    predict_attendance,
    train_classifier,
)
from src.pipelines.voice_pipeline import get_voice_embedding

from ui.base_layout import (
    style_background_dashboard,
    style_base_layout,
)


def student_dashboard():

    st.header("hello")

    student_data = st.session_state.student_data
    student_id = student_data['student_id']

    # HEADER
    c1, c2 = st.columns(2, vertical_alignment='center', gap='xxlarge')

    with c1:
        header_dashboard()

    with c2:
        st.subheader(f"Welcome, {student_data['name']}")

        if st.button(
            "Logout",
            type='secondary',
            key='loginbackbtn',
            shortcut="control+backspace"
        ):
            st.session_state['is_logged_in'] = False
            del st.session_state.student_data
            st.rerun()

    st.space()

    # ENROLLED SUBJECTS HEADER
    c1, c2 = st.columns(2)

    with c1:
        st.header('Your Enrolled Subjects')

    with c2:
        if st.button(
            'Enroll in Subject',
            type='primary',
            width='stretch'
        ):
            enroll_dialoue()

    st.divider()

    # FETCH DATA
    with st.spinner('Loading your enrolled subjects..'):
        subjects = get_student_subject(student_id) or []
        logs = get_student_attendance(student_id) or []

    # STEP 1: CALCULATE ATTENDANCE STATISTICS
    stats_map = {}

    for log in logs:

        if not isinstance(log, dict):
            continue

        sid = log.get('subject_id')

        if sid not in stats_map:
            stats_map[sid] = {
                "total": 0,
                "attended": 0
            }

        stats_map[sid]['total'] += 1

        if log.get('is_present'):
            stats_map[sid]['attended'] += 1

    # STEP 2: RENDER ENROLLED SUBJECTS
    if not subjects:

        st.info("You haven't enrolled in any subjects yet!")

    else:

        cols = st.columns(2)

        for i, sub_node in enumerate(subjects):

            if not isinstance(sub_node, dict):
                continue

            sub = sub_node.get("subjects")

            if not isinstance(sub, dict):
                continue

            sid = sub.get("subject_id")

            if sid is None:
                continue

            stats = stats_map.get(
                sid,
                {
                    "total": 0,
                    "attended": 0
                }
            )

            sub_name = str(sub.get("name", "subject"))
            sub_code = str(sub.get("subject_code", ""))
            sub_section = str(sub.get("section", ""))

            # UNENROLL BUTTON
            def unenroll_button(
                current_sid=sid,
                current_sub_name=sub_name
            ):

                if st.button(
                    "Unenroll from this course",
                    type="tertiary",
                    width="stretch",
                    icon=":material/delete_forever:",
                    key=f"unenroll_{current_sid}",
                ):

                    unenroll_student_from_subject(
                        student_id,
                        current_sid
                    )

                    st.success(
                        f"Unenrolled from {current_sub_name} successfully"
                    )

                    st.rerun()

            # SUBJECT CARD
            with cols[i % 2]:

                subject_card(
                    name=sub_name,
                    code=sub_code,
                    section=sub_section,
                    stats=[
                        ("📅", "Total", stats["total"]),
                        ("✅", "Attended", stats["attended"]),
                    ],
                    footer_callback=unenroll_button,
                )

    footer_dashboard()


def student_screen():

    style_background_dashboard()
    style_base_layout()

    # CHECK EXISTING STUDENT SESSION
    if "student_data" in st.session_state:
        student_dashboard()
        return

    if "show_registration" not in st.session_state:
        st.session_state.show_registration = False

    # HEADER
    c1, c2 = st.columns(2, vertical_alignment="center", gap="xxlarge")

    with c1:
        header_dashboard()

    with c2:

        if st.button(
            "Go back to Home",
            type="secondary",
            key="loginbackbtn",
            shortcut="control+backspace",
        ):

            st.session_state["login_type"] = None
            st.session_state.show_registration = False
            st.rerun()

    st.header("Login using FaceID", text_alignment="center")

    st.space()
    st.space()

    # FACE RECOGNITION
    photo_source = st.camera_input(
        "Position your face in the center"
    )

    if photo_source is not None:

        img = np.array(Image.open(photo_source))

        with st.spinner("AI is scanning.."):

            detected, all_ids, num_faces = predict_attendance(img)

            if num_faces == 0:

                st.warning("Face not found!")

            elif num_faces > 1:

                st.warning("Multiple faces found")

            else:

                if detected:

                    student_id = list(detected.keys())[0]

                    all_students = get_all_students()

                    student = next(
                        (
                            s
                            for s in all_students
                            if isinstance(s, dict)
                            and s.get("student_id") == student_id
                        ),
                        None,
                    )

                    if student:

                        st.session_state.is_logged_in = True
                        st.session_state.user_role = "student"
                        st.session_state.student_data = student
                        st.session_state.show_registration = False

                        st.toast(f"Welcome Back {student['name']}")

                        time.sleep(1)
                        st.rerun()

                else:

                    st.info(
                        "Face not recognized! You might be a new student!"
                    )

                    st.session_state.show_registration = True

    # NEW STUDENT REGISTRATION
    if st.session_state.show_registration:

        with st.container(border=True):

            st.header("Register new Profile")

            new_name = st.text_input(
                "Enter your name",
                placeholder="E.g. Farman Ibrahim"
            )

            st.subheader("Optional : Voice Enrollment")

            st.info("Enroll for voice-only attendance")

            audio_data = None

            try:

                audio_data = st.audio_input(
                    "Record a short phrase like I am present, My name is Farman."
                )

            except Exception:

                st.error("Audio Data failed!")

            if st.button("Create Account", type="primary"):

                if not new_name:

                    st.warning("Please enter your name!")

                elif photo_source is None:

                    st.error("Photo not found. Please capture a photo first.")

                else:

                    with st.spinner("Creating profile.."):

                        photo_source.seek(0)

                        img = np.array(Image.open(photo_source))

                        encodings = get_face_embeddings(img)

                        if encodings:

                            face_emb = encodings[0].tolist()

                            voice_emb = None

                            if audio_data is not None:

                                audio_data.seek(0)

                                voice_emb = get_voice_embedding(
                                    audio_data.read()
                                )

                            response_data = create_student(
                                new_name,
                                face_embedding=face_emb,
                                voice_embedding=voice_emb,
                            )

                            if response_data:

                                train_classifier()

                                st.session_state.is_logged_in = True
                                st.session_state.user_role = "student"

                                st.session_state.student_data = response_data[0]

                                st.session_state.show_registration = False

                                st.toast(
                                    f"Profile Created! Hi {new_name}!"
                                )

                                time.sleep(1)
                                st.rerun()

                        else:

                            st.error(
                                "Couldn't capture your facial features for registration"
                            )

    footer_dashboard()
