import hashlib
import json
import os

import streamlit as st
from supabase import Client, create_client

from src.screens.database.config import SUPABASE_KEY, SUPABASE_URL, supabase

def get_admin_supabase() -> Client:
    service_role_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not service_role_key:
        service_role_key = st.secrets.get("SUPABASE_SERVICE_ROLE_KEY")
    if not service_role_key:
        raise RuntimeError(
            "Privileged database access requires SUPABASE_SERVICE_ROLE_KEY. "
            "Configure it in Streamlit secrets or the server environment."
        )
    if service_role_key == SUPABASE_KEY or service_role_key.startswith(
        "sb_publishable_"
    ):
        raise RuntimeError(
            "SUPABASE_SERVICE_ROLE_KEY contains a publishable/anon key. "
            "Set it to the server-side secret/service_role key from Supabase."
        )

    return create_client(SUPABASE_URL, service_role_key)


def check_teacher_exists(username):
    response = (
        supabase.table("teachers")
        .select("username")
        .eq("username", username)
        .execute()
    )
    return len(response.data) > 0


def create_teacher(username, password, name):
    response = supabase.table("teachers").insert({
        "username": username,
        "password": password,
        "name": name,
    }).execute()
    return response


def teacher_login(username, password):
    response = (
        supabase.table("teachers")
        .select("*")
        .eq("username", username)
        .eq("password", password)
        .execute()
    )
    if response.data:
        return response.data[0]
    return None


def get_all_students():
    response = supabase.table("students").select("*").execute()
    return response.data


def get_students_signature():
    response = (
        supabase.table("students")
        .select("student_id, updated_at")
        .execute()
    )
    students = sorted(
        (row["student_id"], row["updated_at"])
        for row in response.data
    )
    serialized_students = json.dumps(students, separators=(",", ":"))
    return hashlib.sha256(serialized_students.encode("utf-8")).hexdigest()


def create_student(name, face_embedding=None, voice_embedding=None):
    data = {
        "name": name,
        "face_embedding": face_embedding,
        "voice_embedding": voice_embedding,
    }
    response = supabase.table("students").insert(data).execute()
    return response.data[0] if response.data else None

def create_subject(teacher_id, subject_code, name, section):
    data = {
        "teacher_in": teacher_id,
        "subject_code": subject_code,
        "name": name,
        "section": section,
    }
    response = get_admin_supabase().table("subjects").insert(data).execute()
    return response.data

def get_subject_by_code(subject_code):
    response = (
        get_admin_supabase()
        .table("subjects")
        .select("subject_id, name, subject_code")
        .eq("subject_code", subject_code)
        .limit(1)
        .execute()
    )
    return response.data[0] if response.data else None

def get_teacher_subjects(teacher_id):
    teacher_data = st.session_state.get("teacher_data")
    if not teacher_data or teacher_data.get("teacher_id") != teacher_id:
        raise PermissionError("You must be logged in as this teacher to view subjects.")

    response = (
        get_admin_supabase()
        .table("subjects")
        .select("*, subject_student(count), attendance_logs(timestamp)")
        .eq("teacher_in", teacher_id)
        .execute()
    )
    subjects = response.data

    for sub in subjects:
        sub['total_students'] = sub.get("subject_student", [{}])[0].get("count", 0) if sub.get("subject_student") else 0
        attendance = sub.get("attendance_logs", [])
        unique_sessions = len(set(log['timestamp'] for log in attendance))
        sub['total_classes'] = unique_sessions
        sub.pop('subject_student', None)
        sub.pop('attendance_logs', None)

    return subjects


def get_subject_students(teacher_id, subject_id):
    teacher_data = st.session_state.get("teacher_data")
    if not teacher_data or teacher_data.get("teacher_id") != teacher_id:
        raise PermissionError("You must be logged in as this teacher to view enrolled students.")

    admin_supabase = get_admin_supabase()
    subject = (
        admin_supabase.table("subjects")
        .select("subject_id")
        .eq("subject_id", subject_id)
        .eq("teacher_in", teacher_id)
        .limit(1)
        .execute()
    )
    if not subject.data:
        raise PermissionError("You can only view students in your own subjects.")

    enrollments = (
        admin_supabase.table("subject_student")
        .select("student_id")
        .eq("subject_id", subject_id)
        .execute()
    )
    student_ids = [row["student_id"] for row in enrollments.data]
    if not student_ids:
        return []

    students = (
        admin_supabase.table("students")
        .select("*")
        .in_("student_id", student_ids)
        .execute()
    )
    return students.data


def _require_current_student(student_id):
    student_data = st.session_state.get("student_data")
    if not student_data or student_data.get("student_id") != student_id:
        raise PermissionError("You must be logged in as this student to manage enrollments.")


def enroll_student_to_subject(student_id, subject_id):
    _require_current_student(student_id)
    admin_supabase = get_admin_supabase()
    existing = (
        admin_supabase.table("subject_student")
        .select("student_id")
        .eq("student_id", student_id)
        .eq("subject_id", subject_id)
        .limit(1)
        .execute()
    )
    if existing.data:
        return False

    data = {'student_id': student_id, "subject_id": subject_id}
    response = admin_supabase.table('subject_student').insert(data).execute()
    return bool(response.data)

def unenroll_student_to_subject(student_id, subject_id):
    _require_current_student(student_id)
    response = (
        get_admin_supabase()
        .table("subject_student")
        .delete()
        .eq("student_id", student_id)
        .eq("subject_id", subject_id)
        .execute()
    )
    return response.data

def get_students_subjects(student_id):
    _require_current_student(student_id)
    response = (
        get_admin_supabase()
        .table("subject_student")
        .select("*, subjects(*)")
        .eq("student_id", student_id)
        .execute()
    )
    return response.data

def get_students_attendance(student_id):
    _require_current_student(student_id)
    response = (
        get_admin_supabase()
        .table("attendance_logs")
        .select("*, subjects(*)")
        .eq("student_id", student_id)
        .execute()
    )
    return response.data

def create_attendance(logs):
    teacher_data = st.session_state.get("teacher_data")
    if not teacher_data:
        raise PermissionError("You must be logged in as a teacher to record attendance.")
    if not logs:
        raise ValueError("Attendance records are required.")

    subject_ids = {log.get("subject_id") for log in logs}
    if len(subject_ids) != 1 or None in subject_ids:
        raise ValueError("Attendance records must belong to exactly one subject.")
    subject_id = next(iter(subject_ids))
    teacher_id = teacher_data.get("teacher_id")

    admin_supabase = get_admin_supabase()
    subject = (
        admin_supabase.table("subjects")
        .select("subject_id")
        .eq("subject_id", subject_id)
        .eq("teacher_in", teacher_id)
        .limit(1)
        .execute()
    )
    if not subject.data:
        raise PermissionError("You can only record attendance for your own subjects.")

    enrollments = (
        admin_supabase.table("subject_student")
        .select("student_id")
        .eq("subject_id", subject_id)
        .execute()
    )
    enrolled_ids = {row["student_id"] for row in enrollments.data}
    if any(log.get("student_id") not in enrolled_ids for log in logs):
        raise ValueError("Attendance records can only include enrolled students.")

    response = admin_supabase.table("attendance_logs").insert(logs).execute()
    return response.data

def get_attendence_for_teacher(teacher_id):
    response = supabase.table("attendance_logs").select("*, subjects(*)").eq("subjects.teacher_in", teacher_id).execute()
    return response.data