import streamlit as st
import sqlite3
from datetime import datetime, timedelta

# Database utilities
DB_PATH = 'attendance_streamlit.db'

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS students (
        roll_no TEXT PRIMARY KEY,
        name TEXT NOT NULL
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        roll_no TEXT,
        subject TEXT,
        date TEXT,
        status TEXT,
        FOREIGN KEY (roll_no) REFERENCES students(roll_no)
    )""")
    # Insert defaults if empty
    if cur.execute('SELECT COUNT(*) FROM students').fetchone()[0] == 0:
        students = [
            ("23705A3301", "Madhu"), ("23705A3302", "Kiran"), ("23705A3303", "Sai"),
            ("23705A3304", "Chenna"), ("23705A3305", "Mani"), ("23705A3306", "Suri"),
            ("23705A3307", "Babu"), ("23705A3308", "Vinay"), ("23705A3309", "Vishnu"),
            ("23705A3310", "Don")
        ]
        cur.executemany("INSERT INTO students (roll_no, name) VALUES (?, ?)", students)
    conn.commit()
    return conn, cur

def get_students(cur):
    cur.execute("SELECT roll_no, name FROM students ORDER BY roll_no")
    return cur.fetchall()

def add_student(cur, conn, roll_no, name):
    try:
        cur.execute("INSERT INTO students (roll_no, name) VALUES (?, ?)", (roll_no, name))
        conn.commit()
        return True, "Student added!"
    except sqlite3.IntegrityError:
        return False, "Roll number already exists!"

def remove_student(cur, conn, roll_no):
    cur.execute("DELETE FROM attendance WHERE roll_no = ?", (roll_no,))
    cur.execute("DELETE FROM students WHERE roll_no = ?", (roll_no,))
    conn.commit()

def mark_attendance(cur, conn, present_rolls, absent_rolls, subject, date):
    all_rolls = set(present_rolls) | set(absent_rolls)
    for roll in all_rolls:
        if roll in present_rolls:
            status = "Present"
        else:
            status = "Absent"
        cur.execute("INSERT INTO attendance (roll_no, subject, date, status) VALUES (?, ?, ?, ?)",
                    (roll, subject, date, status))
    conn.commit()

def fetch_attendance(cur, roll_no=None, subject=None, date=None):
    q = "SELECT roll_no, subject, date, status FROM attendance WHERE 1=1"
    params = []
    if roll_no:
        q += " AND roll_no=?"
        params.append(roll_no)
    if subject:
        q += " AND subject=?"
        params.append(subject)
    if date:
        q += " AND date=?"
        params.append(date)
    q += " ORDER BY date DESC"
    cur.execute(q, params)
    return cur.fetchall()

subjects = [
  "Deep Learning", "Cloud Computing", "Software Management",
  "Disaster Management", "Cyber Security", "Human Values",
  "Mobile Application Development"
]

# Streamlit App
st.set_page_config(page_title='Attendance System', layout="wide")
st.title("📋 Streamlit Attendance Management System")

conn, cur = init_db()
students = get_students(cur)
roll_map = {roll: name for roll, name in students}

# Sidebar - Student Management
st.sidebar.header("👥 Student Management")
if st.sidebar.button("➕ Add Student"):
    with st.sidebar.form("add_student_form", clear_on_submit=True):
        roll = st.text_input("Roll No (e.g. 23705A3311)").upper()
        name = st.text_input("Name")
        submitted = st.form_submit_button("Add Student")
        if submitted and roll and name:
            ok, msg = add_student(cur, conn, roll, name.title())
            st.success(msg) if ok else st.error(msg)

if st.sidebar.button("📋 View All Students"):
    st.sidebar.write("**List of Students:**")
    for roll, name in students:
        st.sidebar.write(f"- {roll}: {name}")

selected_remove = st.sidebar.selectbox("Select to Remove", ["--Select--"] + [f"{roll} - {name}" for roll, name in students])
if st.sidebar.button("➖ Remove Student"):
    if selected_remove != "--Select--":
        roll = selected_remove.split(" - ")[0]
        remove_student(cur, conn, roll)
        st.sidebar.success(f"Removed {selected_remove}")

# Main Area: Attendance Marking
st.header("📅 Take Attendance")
col1, col2, col3 = st.columns(3)
with col1:
    subject = st.selectbox("Subject", subjects)
with col2:
    date = st.text_input("Date (YYYY-MM-DD)", value=datetime.now().strftime("%Y-%m-%d"))
with col3:
    if st.button("Today"): date = datetime.now().strftime("%Y-%m-%d")
    if st.button("Yesterday"): date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

student_choices = [f"{roll} - {name}" for roll, name in students]

st.subheader("✅ Select PRESENT Students:")
present_students = st.multiselect("Mark Present", student_choices, key="present_multiselect")
present_rolls = [x.split(" - ")[0] for x in present_students]

st.subheader("❌ Select ABSENT Students:")
absent_students = st.multiselect("Mark Absent", student_choices, key="absent_multiselect")
absent_rolls = [x.split(" - ")[0] for x in absent_students]

if st.button("Submit Attendance"):
    # Ensure no overlap
    present_set = set(present_rolls)
    absent_set = set(absent_rolls)
    both = present_set & absent_set
    if both:
        st.error("A student cannot be both present and absent! Remove overlap.")
    else:
        mark_attendance(cur, conn, present_rolls, absent_rolls, subject, date)
        st.success("Attendance recorded!")

# Reports
st.header("📊 Attendance Reports")
with st.expander("🔍 View By Student"):
    stu = st.selectbox("Select Student", ["--Select--"] + student_choices, key="rptstu")
    if stu != "--Select--":
        roll = stu.split(" - ")[0]
        recs = fetch_attendance(cur, roll_no=roll)
        st.write(f"**Attendance details for {stu}:**")
        st.table(recs)

with st.expander("🔍 View By Date/Subject"):
    filt_subject = st.selectbox("Subject Filter", ["--All--"] + subjects, key="rptsbj")
    filt_date = st.text_input("Date Filter (YYYY-MM-DD) [opt]", "")
    results = fetch_attendance(cur, subject=filt_subject if filt_subject != "--All--" else None, date=filt_date if filt_date else None)
    if results: st.table(results)
    else: st.info("No records found.")

st.info("All features run locally. For new machines, copy this file with the .db!")

# Optionally: Add a download link for the database for migration
import os
if os.path.exists(DB_PATH):
    with open(DB_PATH,'rb') as f: st.download_button("Download Attendance Database", f, file_name=DB_PATH)
