import os
import io
import pandas as pd
import streamlit as st

import assign

st.set_page_config(page_title="Exam Room Finder", page_icon="🎓")
st.title("🎓 Exam Room Finder")

# Optional: set an admin password with the env var ADMIN_PASSWORD
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

tab_lookup, tab_admin = st.tabs(["Find my room", "Admin"])

# ---------------- Lookup ----------------
with tab_lookup:
    saved = assign.load_saved()
    if saved is None:
        st.info("No assignment has been made yet.")
    else:
        st.write("Enter your student number **or** your name.")
        with st.form("lookup"):
            number = st.text_input("Student number")
            name = st.text_input("Student name")
            go = st.form_submit_button("Find my room")
        if go:
            if not number.strip() and not name.strip():
                st.warning("Please fill in at least one field.")
            else:
                found = assign.lookup(saved, number, name)
                if found.empty:
                    st.error("No student found. Check the spelling or number.")
                elif len(found) == 1:
                    r = found.iloc[0]
                    st.success(f"{r['name']} ({r['number']}) → **{r['room']}**")
                else:
                    st.warning("Several students match. Please enter your student number.")
                    st.dataframe(found[["number", "name", "room"]], hide_index=True)

# ---------------- Admin ----------------
with tab_admin:
    if ADMIN_PASSWORD and st.text_input("Admin password", type="password") != ADMIN_PASSWORD:
        st.info("Enter the admin password.")
        st.stop()

    st.subheader("1. Student list")
    up = st.file_uploader("Excel file (.xlsx) with student number and name columns", type=["xlsx", "xls"])

    st.subheader("2. Classrooms")
    rooms_df = st.data_editor(
        pd.DataFrame({"Classroom": ["A101", "A102", "B201"], "Capacity": [30, 30, 40]}),
        num_rows="dynamic",
        hide_index=True,
    )

    existing = assign.load_saved()
    overwrite_ok = True
    if existing is not None:
        st.warning("An assignment already exists. Re-assigning will replace it.")
        overwrite_ok = st.checkbox("Yes, replace the existing assignment")

    if st.button("Assign randomly and save", type="primary", disabled=not overwrite_ok):
        if up is None:
            st.error("Please upload the student Excel file.")
        else:
            try:
                students = assign.load_students(up)
                rooms = list(zip(rooms_df["Classroom"].fillna(""), rooms_df["Capacity"].fillna(0)))
                result = assign.assign_rooms(students, rooms)
                assign.save(result)
                st.success(f"Assigned {len(result)} students and saved.")
            except Exception as e:
                st.error(str(e))

    current = assign.load_saved()
    if current is not None:
        st.subheader("Current assignment")
        st.dataframe(current.groupby("room").size().rename("students"))
        st.dataframe(current, hide_index=True)
        buf = io.BytesIO()
        current.to_excel(buf, index=False)
        st.download_button("Download as Excel", buf.getvalue(), "room_assignments.xlsx")
