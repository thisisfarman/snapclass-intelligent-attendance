from src.batabase.config import supabase
import bcrypt
def check_teacher_exists(username):
    response=supabase.table('teachers').select('username').eq('username',username).execute()
    return len(response.data)>0


def hash_pass(pwd):
    return bcrypt.hashpw(pwd.encode(),bcrypt.gensalt()).decode()
def create_teacher(username,password,name):
    data={
        "username":username,
        "password":hash_pass(password),
        "name":name
    }
    response=supabase.table('teachers').insert(data).execute()
    return response.data


def check_pass(pwd,hashed):
    return bcrypt.checkpw(pwd.encode('utf-8'),hashed.encode('utf-8'))
def teacher_login(username,password):
    response=supabase.table('teachers').select("*").eq("username",username).execute()
    if response.data:
        teacher=response.data[0]
        if not isinstance(teacher, dict) or "password" not in teacher:
            return None
        if check_pass(password,teacher['password']):
            return teacher
        
        

def get_all_students():
    response= supabase.table('students').select('*').execute()
    return response.data

def create_student(new_name, face_embedding=None, voice_embedding=None):
    data = {'name': new_name, 'face_embedding':face_embedding, "voice_embedding": voice_embedding}
    response = supabase.table('students').insert(data).execute()
    return response.data

def create_subject(sub_id,sub_name,sub_section,teacher_id):
    data={
        'subject_code':sub_id,
        'name':sub_name,
        'section':sub_section,
        'teacher_id':teacher_id
    }
    response=supabase.table('subject').insert(data).execute()
    return response.data

from typing import Any


def get_teacher_subjects(teacher_id: str) -> list[dict[str, Any]]:
    response = (
        supabase.table("subject")
        .select("*, subject_students(count), attendance_logs(timestamp)")
        .eq("teacher_id", teacher_id)
        .execute()
    )

    raw_subjects = response.data or []
    result: list[dict[str, Any]] = []

    for sub in raw_subjects:
        if not isinstance(sub, dict):
            continue

        item: dict[str, Any] = dict(sub)

        raw_students = item.get("subject_students")
        student_count = 0
        if isinstance(raw_students, list) and raw_students:
            first_student = raw_students[0]
            if isinstance(first_student, dict):
                count_val = first_student.get("count", 0)
                if isinstance(count_val, int):
                    student_count = count_val

        item["total_students"] = student_count

        raw_attendance = item.get("attendance_logs")
        unique_sessions: set[Any] = set()
        if isinstance(raw_attendance, list):
            for log in raw_attendance:
                if isinstance(log, dict) and log.get("timestamp") is not None:
                    unique_sessions.add(log["timestamp"])

        item["total_classes"] = len(unique_sessions)

        item.pop("subject_students", None)
        item.pop("attendance_logs", None)
        result.append(item)

    return result


def enroll_student_to_subject(student_id,subject_id):
    if student_id is None or subject_id is None:
        return None
    data={
        'student_id':student_id,
        'subject_id':subject_id
    }
    response=supabase.table('subject_students').insert(data).execute()
    return response.data

def unenroll_student_from_subject(student_id, subject_id):
    response = (
        supabase.table("subject_students")
        .delete()
        .eq("student_id", student_id)
        .eq("subject_id", subject_id)
        .execute()
    )
    return response.data

def get_student_subject(student_id):
    response = (
        supabase.table("subject_students")
        .select("subject_id, student_id, subjects:subject(*)")
        .eq("student_id", student_id)
        .execute()
    )
    return response.data

def get_student_attendance(student_id):
    response=supabase.table('attendance_logs').select('*').eq('student_id',student_id).execute()
    return response.data


def create_attendance(logs):
    res=supabase.table('attendance_logs').insert(logs).execute()
    return res.data


def attendance_record_of_teacher(teacher_id):
    response=supabase.table('attendance_logs').select('*,subject!inner(*)').eq('subject.teacher_id',teacher_id).execute()
    
    return response.data
