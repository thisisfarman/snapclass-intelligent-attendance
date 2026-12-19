
import streamlit as st
from src.components.create_dialogue import create_subject_dialogue
from ui.base_layout import (
    style_background_dashboard,
    style_base_layout
)
import pandas as pd
from datetime import datetime
from src.components.create_dialogue import voice_attendance_dialogue

from src.batabase.config import supabase
from src.components.create_dialogue import dialogue_attendance_result
from PIL import Image
from src.components.subject_card import subject_card
from src.batabase.db import create_teacher,check_teacher_exists,teacher_login,get_teacher_subjects,attendance_record_of_teacher
from src.components.home_header import header_dashboard
from src.components.footer import footer_dashboard
from src.components.create_dialogue import share_subject_dialog,add_photos_dialogue
def teacher_dashboard():
    teacher_data=st.session_state.teacher_data
    c1, c2 = st.columns(
        2,
        vertical_alignment="center",
        gap="large"
    )
    
    with c1:
        header_dashboard()
    
    with c2:
        st.subheader(f"Welcome,{teacher_data['name']}")
        if st.button(
            'Log out',
            type="secondary",
            key="teacher_login_home_btn"
        ):
            st.session_state['is_logged_in']=False
            del st.session_state.teacher_data
            st.rerun()
    
    st.space()
    st.space()
    
    if 'current_teacher_tab' not in st.session_state:
        st.session_state.current_teacher_tab = 'take_attendance'

    tabl1, tab2, tab3 = st.columns(3)

    with tabl1:
        type1 = 'primary' if st.session_state.current_teacher_tab == 'take_attendance' else 'tertiary'

        if st.button('Take attendance', type=type1, width='stretch'):
            st.session_state.current_teacher_tab = 'take_attendance'
            st.rerun()

    with tab2:
        type2 = 'primary' if st.session_state.current_teacher_tab == 'manage_subjects' else 'tertiary'

        if st.button('Manage subjects', type=type2, width='stretch'):
            st.session_state.current_teacher_tab = 'manage_subjects'
            st.rerun()

    with tab3:
        type3 = 'primary' if st.session_state.current_teacher_tab == 'attendance_records' else 'tertiary'

        if st.button('Attendance records', type=type3, width='stretch'):
            st.session_state.current_teacher_tab = 'attendance_records'
            st.rerun()

    
    st.divider()
    if st.session_state.current_teacher_tab=='take_attendance':
        teacher_tab_take_attendance()
    if st.session_state.current_teacher_tab=='manage_subjects':
        teacher_tab_manage_subjects()    
    if st.session_state.current_teacher_tab=='attendance_records':
        teacher_tab_attendance_records()  
    footer_dashboard()
    

def teacher_tab_manage_subjects():
    teacher_id=st.session_state.teacher_data['teacher_id']
    col1,col2=st.columns(2,gap=2,border=True)
    with col1:
    
        st.header('manage subjects',width='stretch')
    with col2:
        if st.button('Create new subject',width='stretch'):
            create_subject_dialogue(teacher_id)
    # LIST all SUBJECTS
    subjects = get_teacher_subjects(teacher_id)

    if subjects:
        for idx, sub in enumerate(subjects):
            stats = [
                ("👥", "Students", sub.get("total_students", 0)),
                ("🕒", "Classes", sub.get("total_classes", 0)),
            ]

            sub_name = str(sub.get("name", ""))
            sub_code = str(sub.get("subject_code", ""))
            sub_section = str(sub.get("section", ""))

            def make_share_btn(name: str = sub_name, code: str = sub_code, i: int = idx):
                def share_btn():
                    if st.button(
                        f"Share Code: {name}",
                        key=f"share_{code}_{i}",
                        icon=":material/share:",
                    ):
                        share_subject_dialog(name, code)

                return share_btn

            st.space("small")

            subject_card(
                name=sub_name,
                code=sub_code,
                section=sub_section,
                stats=stats,
                footer_callback=make_share_btn(),
            )
    else:
        st.info("NO SUBJECTS FOUND. CREATE ONE ABOVE")

def teacher_tab_attendance_records():
    
    st.header('Attendance records')
    teacher_id=st.session_state.teacher_data['teacher_id']
    records=attendance_record_of_teacher(teacher_id)
    if not records:
        st.error('No Attendance records')
    data=[]
    for r in records:
        ts=r.get('timestamp')
        data.append({
            'ts_group':ts.split('.')[0] if ts else None,
            'Time':datetime.fromisoformat(ts).strftime('%Y-%m-%d %I:%M%p') if ts else None,
            "Subject":r['subject']['name'],
            'Subject_Code':r['subject']['subject_id'],
            'is_present':bool((r.get('is_present',False)))
        })
    import pandas as pd

    df = pd.DataFrame(data)
    summary = (
        df.groupby(["ts_group", "Time", "Subject", "Subject_Code"])
        .agg(
            present_count=("is_present", "sum"),
            Total_Count=("is_present", "count"),
        )
        .reset_index()
    )
    summary["Attendance Stats"] = (
        "Yes "
        + summary["present_count"].astype(str)
        + " / "
    + summary["Total_Count"].astype(str)
    + " Students"
    )
    display_df = summary.sort_values(by="ts_group", ascending=False)[
        ["Time", "Subject", "Subject_Code", "Attendance Stats"]
    ]
    st.dataframe(display_df, use_container_width=True, hide_index=True)
    
       
    
def teacher_screen():

    style_background_dashboard()
    style_base_layout()

    # c1, c2 = st.columns(
    #     2,
    #     vertical_alignment="center",
    #     gap="large"
    # )

    # with c1:
    #     header_dashboard()

    # with c2:
    #     if st.button(
    #         "GO back Home",
    #         type="secondary",
    #         key="teacher_home_btn"
    #     ):
    #         st.session_state.current_page = "home"
    #         st.rerun()
    # teacher_screen_login()
    st.header("Teacher",text_alignment="center")
    if 'teacher_data' in st.session_state:
        teacher_dashboard()
    elif 'teacher_login_type' not in st.session_state or st.session_state.teacher_login_type=='login':
        teacher_screen_login()
    elif st.session_state.teacher_login_type=='register':
        teacher_screen_register()
        


def register_teacher(teacher_username,teacher_name,teacher_pass,teacher_pass_confirm):
    if not teacher_username or not teacher_name or not teacher_pass_confirm or not teacher_pass:
        return False,'all fields are required'
    if check_teacher_exists(teacher_username):
        return False,'username already exists'
    if  teacher_pass!=teacher_pass_confirm:
        return False,'both passwords doesnt match'
    try:
        create_teacher(teacher_username,teacher_pass,teacher_name)
        return True,'user registered succesfully'
    except Exception as e:
        return False,'Unexpected error'
    
    
    
    
    
    
def login_teacher(teacher_username,teacher_pass):
    if not teacher_username or not teacher_pass:
        return False,'enter username or password'
    
    
    
    if check_teacher_exists(teacher_username)==False:
        return False,'username not exists,please register'
    try:
        teacher=teacher_login(teacher_username,teacher_pass)
        if teacher:
            st.session_state.teacher_data=teacher
            st.session_state.user_role='teacher'
            st.session_state.is_logged_in='True'
            return True,'You are in'
        else:
            return False,'please check password or username'
    except Exception:
        return False,'failed login'
def teacher_screen_login():

    c1, c2 = st.columns(
        2,
        vertical_alignment="center",
        gap="large"
    )

    with c1:
        header_dashboard()

    with c2:
        if st.button(
            "GO back Home",
            type="secondary",
            key="teacher_login_home_btn"
        ):
            st.session_state.current_page = "home"
            st.rerun()

    st.header(
        "Login using your password",
        text_alignment="center"
    )

    st.space()
    st.space()

    teacher_username = st.text_input(
        "Enter username",
        placeholder="thisisfarman"
    )

    teacher_pass = st.text_input(
        "Enter password",
        placeholder="password",
        type="password"
    )

    st.divider()

    btnc1, btnc2 = st.columns(2)

    with btnc1:
        if st.button(
            "Login",
            icon=":material/passkey:",
            shortcut="ctrl+enter",
            width="stretch"
        ):
            success,message=login_teacher(teacher_username,teacher_pass)
            if success:
                st.success(message)
                import time
                time.sleep(2)
                st.rerun()
            else:
                st.error(message)
            
        #    if teacher_login(teacher_username,teacher_pass):
        #        st.toast('welcome back!')
        #        import time
        #        time.sleep(2)
        #        st.rerun()
        #    else:
        #        st.error('please enter correct username and password')

    with btnc2:
       if st.button(
            "Register",
            icon=":material/person_add:",
            width="stretch"
        ):
           st.session_state.teacher_login_type='register'
           

    footer_dashboard()


def teacher_screen_register():

    c1, c2 = st.columns(
        2,
        vertical_alignment="center",
        gap="large"
    )

    with c1:
        header_dashboard()

    with c2:
        if st.button(
            "GO back Home",
            key="teacher_register_home_btn"
        ):
            st.session_state['login_type'] = None
            
            st.rerun()

    st.header(
        "Teacher Registration",
        text_alignment="center"
    )
    st.space()
    st.space()
    
    teacher_username = st.text_input(
        "Enter username",
        placeholder="Mohammed farman Ibrahim"
    )
    teacher_name = st.text_input(
        "Enter name",
        placeholder="thisisfarman"
    )
    
    teacher_pass = st.text_input(
        "Enter password",
        placeholder="password",
        type="password"
    )
    teacher_pass_confirm = st.text_input(
        "confirm your password",
        placeholder="password",
        type="password"
    )
    
    st.divider()
    
    btnc1, btnc2 = st.columns(2)
    
    with btnc1:
        if st.button(
            "register",
            icon=":material/passkey:",
            shortcut="ctrl+enter",
            width="stretch"
        ):
            success,message=register_teacher(teacher_username,teacher_name,teacher_pass,teacher_pass_confirm)
            if success:
                st.success(message)
                import time
                time.sleep(2)
                st.session_state.teacher_login_type='login'
                st.rerun()
            else:
                st.error(message)
            
    
    with btnc2:
        if st.button(
            "login instead",
            icon=":material/person_add:",
            width="stretch"
        ):
            st.session_state.teacher_login_type='login'
    
    footer_dashboard()


def teacher_tab_take_attendance():
    teacher_id = st.session_state.teacher_data['teacher_id']

    if 'attendance_images' not in st.session_state:
        st.session_state.attendance_images = []

    subjects = get_teacher_subjects(teacher_id)
    if not subjects:
        st.warning('You have not created any subjects yet! Please create one to begin')
        return

    subject_options = {
        f"{s['name']}-{s['subject_id']}": s['subject_id'] for s in subjects
    }

    col1, col2 = st.columns((3, 1))
    with col1:
        selected_subject = st.selectbox('Select Subject', options=list(subject_options.keys()))
    with col2:
        if st.button('Add Photos', type="primary", icon=':material/photo_prints:', width="stretch"):
            add_photos_dialogue()

    selected_subject_id = subject_options[selected_subject]
    st.divider()

    if st.session_state.attendance_images:
        st.header('added photos')
        gallery_cols = st.columns(4)
        for idx, img in enumerate(st.session_state.attendance_images):
            with gallery_cols[idx % 4]:
                st.image(img, width="stretch", caption=f"photo :{idx + 1}")

    c1, c2, c3 = st.columns(3)

    with c1:
        if st.button('Clear all photos', width="stretch", type='tertiary', icon=':material/delete:'):
            st.session_state.attendance_images = []
            st.rerun()

    with c2:
        if st.button('Run Face analysis', width="stretch", type='secondary', icon=':material/analytics:'):
            with st.spinner('Deep Scanning class room photos'):
                from src.pipelines.face_pipeline import predict_attendance

                all_detected_ids = {}
                results = []
                attendance_logs = []
                import numpy as np
                for idx, img in enumerate(st.session_state.attendance_images):
                    img_np = np.array(img.convert('RGB'))
                    detected, _, _ = predict_attendance(img_np)

                    if detected:
                        for sid in detected.keys():
                            student_id = int(sid)
                            all_detected_ids.setdefault(student_id, []).append(f"photo {idx + 1}")

                enrolled_res = (
                    supabase.table('subject_students')
                    .select("*,students(*)")
                    .eq('subject_id', selected_subject_id)
                    .execute()
                )
                enrolled_students = enrolled_res.data

                if not enrolled_students:
                    st.warning('No students in this course')
                else:
                    from datetime import datetime
                    current_timeStamp = datetime.now().strftime('%Y-%m-%dT%H:%M:%S')

                    for node in enrolled_students:
                        if isinstance(node, dict):
                            student = node['students']
                            if isinstance(student, dict):
                                student_id = int(str(student['student_id']))
                                sources = all_detected_ids.get(student_id, [])
                                is_present = len(sources) > 0

                                results.append({
                                    'name': student['name'],
                                    'ID': student['student_id'],
                                    'Sources': ','.join(sources) if is_present else '-',
                                    'status': 'Present' if is_present else 'Absent'
                                    })
                                attendance_logs.append({
                                    'student_id': student['student_id'],
                                    'subject_id': selected_subject_id,
                                    'timestamp': current_timeStamp,
                                    'is_present': bool(is_present)
                                })
                    import pandas as pd
                    dialogue_attendance_result(pd.DataFrame(results), attendance_logs)
    with c3:
        if st.button('Use voice attendance', type='primary', width='stretch', icon=':material/mic:'):
            voice_attendance_dialogue(selected_subject_id)