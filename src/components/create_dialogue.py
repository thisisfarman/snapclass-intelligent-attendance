import streamlit as st
from src.batabase.db import create_subject
import segno
import io
from src.batabase.config import supabase

import pandas as pd
@st.dialog('Create new subject')
def create_subject_dialogue(teacher_id):
    st.write('Enter the details for new subject')
    sub_id=st.text_input('Subject Code' ,placeholder='CS101')
    sub_name=st.text_input('Subject name',placeholder='CSE')
    sub_section=st.text_input('Section',placeholder='A')
    if st.button('create subject now',type='primary',width='stretch'):
        if sub_id and sub_name and sub_section:
            try:
                create_subject(sub_id,sub_name,sub_section,teacher_id)
                st.toast('Subject created successfully')
                st.rerun()
            except Exception as e:
                st.error(f"Error: {str(e)}")
                
        else:
            st.warning('Please fill all the fields')
            
@st.dialog('Share class link')       
def share_subject_dialog(subject_nsme,subject_code):
    app_domain='snapclass-intelligence.streamlit.app'
    join_url=f"{app_domain}?join-code={subject_code}"
    st.header('Scan to Join')
    qr=segno.make(join_url)
    out=io.BytesIO()
    qr.save(out,kind='png',scale=16,border=True)
    col1,col2=st.columns(2)
    with col1:
        st.markdown('### copy link')
        st.code(join_url,language='text')
        st.code(subject_code,language='text')
        st.info('Copy This link to share on Watsapp or Email')
    with col2:
        st.markdown('### Scan QR')
        st.image(out.getvalue(),use_container_width=True,caption='Qr Code for class joining')
        
@st.dialog('Enroll dialogue')     
def enroll_dialoue():
    st.write('Enter the subject code provided by the teacher to enroll ')
    join_code=st.text_input('Subject Code',placeholder='Eg:CS101')
    if st.button('Enroll now',type='primary',width='stretch'):
        if join_code:
            res=supabase.table('subject').select('subject_id,name,subject_code').eq('subject_code',join_code).execute()
            if res.data and isinstance(res.data[0],dict):
                subject=res.data[0]
                subject_id=subject.get('subject_id')
                student_id=st.session_state.student_data['student_id']
                check=supabase.table('subject_students').select('*').eq('student_id',student_id).eq('subject_id',subject['subject_id']).execute()
                if check.data:
                    st.warning('You are already enrolled')
                else:
                    try:
                        enroll_student_to_subject(student_id,subject_id)
                        st.success('Student enrolled successfully')
                        import time
                        time.sleep(3)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error occured {e}")
        else:
            st.warning('Enter the join Code')
            
            
def enroll_student_to_subject(student_id,subject_id):
    data={
        'student_id':student_id,
        'subject_id':subject_id
    }
    response=supabase.table('subject_students').insert(data).execute()
    return response.data

@st.dialog('quick enroll')
def auto_enroll(join_code):
    student_id=st.session_state.student_data['student_id']
    res=supabase.table('subject').select('subject_id,name').eq('subject_code',join_code).execute()
    if not res.data:
        st.error('Subject code  not found')
        if st.button('close'):
            st.query_params.clear()
            st.rerun()
            
    subject=res.data[0]
    if isinstance(subject,dict):
        check=supabase.table('subject_students').select('*').eq('subject_id',subject.get('subject_id')).eq('student_id',student_id).execute()
        if check.data:
            st.info('You are already enrolled')
            st.query_params.clear()
            st.rerun()
            return
    if isinstance(subject,dict):
        st.markdown(f'Would you like to enroll in **{subject.get('name')}**?')
        col1,col2=st.columns(2)
        with col1:
            if st.button('No thanks'):
                st.query_params.clear()
                st.rerun()
                
        with col2:
            if st.button('Yes enroll now',type='primary',width='stretch'):
                enroll_student_to_subject(student_id,subject.get('subject_id'))
                st.query_params.clear()
                st.rerun()
                import time
                time.sleep(3)
                st.rerun()
                
                
@st.dialog('Capture or Upload photo')
def add_photos_dialogue():
    st.write('Add Classroom photos to scan for attendance')
    if 'photos_tap' not in st.session_state:
        st.session_state.photo_tab='camera'
    t1,t2=st.columns(2)
    with t1:
        type_camera='primary' if st.session_state.photo_tab=='camera' else 'tertiary'
        
        if st.button('camera',type=type_camera,width='stretch'):
            st.session_state.photo_tab='camera'
        
    with t1:
            type_upload='primary' if st.session_state.photo_tab=='upload' else 'tertiary'
            
            if st.button('Upload Photos',type=type_upload,width='stretch'):
                st.session_state.photo_tab='upload'
                
    if st.session_state.photo_tab=='camera':
        cam_photo=st.camera_input('Take SnapShot',key='dialog_cam')
        if cam_photo:
            from PIL import Image
            st.session_state.attendance_images.append(Image.open(cam_photo))
            st.toast('photo captured succesfully') 
            st.rerun()
            
    if st.session_state.photo_tab=='upload':
        upload_photo=st.file_uploader('Choose image files',type=['png','jpg','jpeg'],accept_multiple_files=True)
        if upload_photo:
            for f in upload_photo:
                from PIL import Image
                st.session_state.attendance_images.append(Image.open(f))
            st.toast('Photo Uploaded succesfully')
            st.rerun()
    st.divider()
    if st.button('Done',type='primary',width='stretch'):
        st.rerun()
        
  
from src.batabase.db import create_attendance      
        
@st.dialog('Attendance reports')
def dialogue_attendance_result(df,logs):
    st.write('Please review before confirming')
    st.dataframe(df,hide_index=True,width='stretch')
    col1,col2=st.columns(2)
    with col1:
        if st.button('Discard',width='stretch'):
            st.session_state.attendance_images=[]
            st.rerun()
    with col2:
        if st.button('Confirm and save',type='primary'):
            try:
                create_attendance(logs)
                st.toast('Attendance taken')
                st.session_state.attendance_images=[]
                st.rerun()
                
            except Exception as e:
                st.error('Sync failed')
def show_attendance_result(df,logs):
    st.write('Please review before confirming')
    st.dataframe(df,hide_index=True,width='stretch')
    col1,col2=st.columns(2)
    with col1:
        if st.button('Discard',width='stretch'):
            st.session_state.voice_attendance_results=None
            st.rerun()
    with col2:
        if st.button('Confirm and save',type='primary'):
            try:
                create_attendance(logs)
                st.toast('Attendance taken')
                st.session_state.voice_attendance_results=None
                st.rerun()
                
            except Exception as e:
                st.error('Sync failed')          
from datetime import datetime
import pandas as pd
import streamlit as st
from src.pipelines.voice_pipeline import process_bulk_audio


@st.dialog('Voice Attendance')
def voice_attendance_dialogue(selected_subject):
    st.write('Record audio of students saying "I am present". Then AI will recognize.')
    audio_data = st.audio_input('Record classroom audio')

    if st.button('Analyze audio'):
        if audio_data is None:
            st.warning('Please record audio first.')
            return

        with st.spinner('Processing Audio Data'):
            enrolled_res = (
                supabase.table('subject_students')
                .select('*,students(*)')
                .eq('subject_id', selected_subject)
                .execute()
            )
            enrolled_students = enrolled_res.data or []
            if not enrolled_students:
                st.warning('No students are enrolled in this course')
                return

            candidate_dict = {
                s['students']['student_id']: s['students']['voice_embedding']
                for s in enrolled_students
                if isinstance(s, dict)
                and isinstance(s.get('students'), dict)
                and s['students'].get('voice_embedding') is not None
            }
            if not candidate_dict:
                st.error('No enrolled students have voice profiles registered')
                return

            audio_bytes = audio_data.read()
            detected_scores = process_bulk_audio(audio_bytes, candidate_dict)

            
            all_detected_ids = detected_scores if isinstance(detected_scores, dict) else {}

            current_timestamp = datetime.now().strftime('%Y-%m-%dT%H:%M:%S')
            results = []
            attendance_logs = []

            for node in enrolled_students:
                if isinstance(node, dict):
                    student = node.get('students')
                    if not isinstance(student, dict):
                        continue

                    student_id = student['student_id']
                    score = float(detected_scores.get(student_id, 0.0))
                    is_present = score > 0

                    results.append({
                        'name': student['name'],
                        'ID': student_id,
                        'Confidence': f'{score:.2f}' if is_present else '-',
                        'status': 'Present' if is_present else 'Absent',
                    })
                    attendance_logs.append({
                        'student_id': student_id,
                        'subject_id': selected_subject,
                        'timestamp': current_timestamp,
                        'is_present': bool(is_present),
                    })
            st.session_state.voice_attendance_results=(pd.DataFrame(results),attendance_logs)
            
    if st.session_state.get('voice_attendance_results'):
        st.divider()
        df_results,logs=st.session_state.voice_attendance_results
        show_attendance_result(df_results,logs)
        
        
            

            