import streamlit as st
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime

st.set_page_config(page_title="Subject Allotment - MCMT", layout="wide")

SHEET_ID = "14PjhVMpB66bALxv4_CPJoKKnxWl9ImXRpQaeCuBesP4"
CHOICES_SHEET = "Choices"
ALLOT_SHEET = "Allotment"

FACULTY = [
    "Neelotpal Sir",
    "Shakshi Maam",
    "Mrigank Sir",
    "Sanjay Sir",
    "Ravi Bhushan Sir",
    "Ashutosh Sir",
    "Abhijit Sir",
]

NONE_OPTION = "-- Not choosing --"

# Edit these lists to add the remaining subjects (theory + labs).
SUBJECTS = {
    "MGKVP": {
        "Sem II": [
            "BCA-S106T - C Programming",
            "BCA-S107 - Digital Electronics & Computer Organization",
            "BCA-S108 - Organization Behaviour",
            "BCA-S109 - Financial Accounting & Management",
            "BCA-S110 - Mathematics II",
        ],
        "Sem IV": [
            "BCA-S206T - Computer Graphics & Multimedia Application",
            "BCA-S207 - Operating System",
            "BCA-S208 - Software Engineering",
            "BCA-S209 - Optimization Techniques",
            "BCA-S210 - Mathematics-III",
        ],
        "Sem VI": [
            "BCA-S307 - Computer Network Security",
            "BCA-S308 - Information System: Analysis Design & Implementation",
            "BCA-S309 - E-Commerce",
            "BCA-S310 - Knowledge Management",
        ],
    },
    "VBSPU": {
        "Sem II": [
            "BMI201 - Digital Electronics",
            "BMI202 - Discrete Mathematics",
            "BMI203 - Data Structure",
            "BMI204 - Professional Communication",
            "BMI205 - Information Systems",
            "BMI251 - Data Structure Lab",
        ],
        "Sem IV": [
            "BMI401 - Java Programming",
            "BMI402 - DBMS",
            "BMI403 - Operating Systems",
            "BMI404 - Technical Communication",
            "BMI405 - Indian Tradition, Culture and Society",
        ],
        "Sem VI": [
            "BCA-601 - Data Communication & Computer Networks",
            "BCA-602 - E-Commerce",
            "BCA-603 - Multimedia System",
            "BCA-P61 - BCA Project II",
        ],
    },
}

# One slot = one university + one semester. Each faculty picks at most one per slot.
SLOTS = []
SLOT_SUBJECTS = {}
for university in SUBJECTS:
    for sem in SUBJECTS[university]:
        slot = university + " | " + sem
        SLOTS.append(slot)
        SLOT_SUBJECTS[slot] = SUBJECTS[university][sem]

HEADERS = ["Faculty"] + SLOTS + ["Updated At"]


# ---------------------------------------------------------------- Google Sheet
@st.cache_resource
def get_spreadsheet():
    scopes = ["https://www.googleapis.com/auth/spreadsheets"]
    info = dict(st.secrets["gcp_service_account"])
    creds = Credentials.from_service_account_info(info, scopes=scopes)
    client = gspread.authorize(creds)
    return client.open_by_key(SHEET_ID)


def get_worksheet(name):
    book = get_spreadsheet()
    try:
        ws = book.worksheet(name)
    except gspread.WorksheetNotFound:
        ws = book.add_worksheet(title=name, rows=50, cols=len(HEADERS))
        ws.append_row(HEADERS)
    return ws


def load_rows(sheet_name):
    """Returns {faculty: {slot: subject, 'Updated At': text}}"""
    ws = get_worksheet(sheet_name)
    records = ws.get_all_records()
    data = {}
    for record in records:
        name = str(record.get("Faculty", "")).strip()
        if name == "":
            continue
        row = {}
        for slot in SLOTS:
            row[slot] = str(record.get(slot, "")).strip()
        row["Updated At"] = str(record.get("Updated At", ""))
        data[name] = row
    return data


def save_row(sheet_name, faculty, picks):
    ws = get_worksheet(sheet_name)
    now = datetime.now().strftime("%d-%m-%Y %H:%M")
    row = [faculty]
    for slot in SLOTS:
        row.append(picks.get(slot, ""))
    row.append(now)

    names = ws.col_values(1)
    if faculty in names:
        row_number = names.index(faculty) + 1
        ws.update(values=[row], range_name="A" + str(row_number))
    else:
        ws.append_row(row)


# ---------------------------------------------------------------- Faculty page
def faculty_page():
    st.header("Faculty - Choose Your Subjects")
    st.write(
        "Pick at most one subject per semester for each university "
        "(maximum 6 in total). Press Submit when done. "
        "You can come back and change your choice before the HOD allots subjects."
    )

    faculty = st.selectbox("Your name", FACULTY)
    old_choices = load_rows(CHOICES_SHEET).get(faculty, {})

    with st.form("choice_form"):
        picks = {}
        columns = st.columns(3)
        for index, slot in enumerate(SLOTS):
            options = [NONE_OPTION] + SLOT_SUBJECTS[slot]
            old_value = old_choices.get(slot, "")
            if old_value in options:
                default_index = options.index(old_value)
            else:
                default_index = 0
            column = columns[index % 3]
            picks[slot] = column.selectbox(slot, options, index=default_index)

        submitted = st.form_submit_button("Submit", type="primary")

    if submitted:
        to_save = {}
        for slot in SLOTS:
            if picks[slot] == NONE_OPTION:
                to_save[slot] = ""
            else:
                to_save[slot] = picks[slot]
        save_row(CHOICES_SHEET, faculty, to_save)
        count = len([v for v in to_save.values() if v != ""])
        st.success("Saved. You have chosen " + str(count) + " subject(s).")

    if old_choices.get("Updated At", "") != "":
        st.caption("Last submitted: " + old_choices["Updated At"])


# ---------------------------------------------------------------- HOD page
def hod_page():
    st.header("HOD Panel")

    password = st.sidebar.text_input("HOD password", type="password")
    if password != st.secrets["hod_password"]:
        st.info("Enter the HOD password in the sidebar.")
        return

    choices = load_rows(CHOICES_SHEET)
    allotted = load_rows(ALLOT_SHEET)

    tab_choices, tab_subject, tab_allot = st.tabs(
        ["Faculty choices", "Subject-wise view", "Allot subjects"]
    )

    # ---- Tab 1: what each faculty chose
    with tab_choices:
        rows = []
        for name in FACULTY:
            row = {"Faculty": name}
            saved = choices.get(name)
            for slot in SLOTS:
                if saved is None:
                    row[slot] = ""
                else:
                    row[slot] = saved[slot]
            if saved is None:
                row["Status"] = "Pending"
            else:
                row["Status"] = "Submitted"
            rows.append(row)
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

        pending = [r["Faculty"] for r in rows if r["Status"] == "Pending"]
        if len(pending) > 0:
            st.warning("Not submitted yet: " + ", ".join(pending))
        else:
            st.success("All faculty have submitted.")

    # ---- Tab 2: who wants which subject (shows clashes)
    with tab_subject:
        for slot in SLOTS:
            st.subheader(slot)
            rows = []
            for subject in SLOT_SUBJECTS[slot]:
                wanted_by = []
                for name in FACULTY:
                    if name in choices and choices[name][slot] == subject:
                        wanted_by.append(name)
                if len(wanted_by) > 1:
                    note = "Clash"
                elif len(wanted_by) == 0:
                    note = "Nobody"
                else:
                    note = "OK"
                rows.append(
                    {
                        "Subject": subject,
                        "Chosen by": ", ".join(wanted_by),
                        "Count": len(wanted_by),
                        "Note": note,
                    }
                )
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    # ---- Tab 3: final allotment
    with tab_allot:
        st.write(
            "The table starts with faculty choices. Change any cell to allot "
            "a different subject, then press Save Allotment."
        )

        rows = []
        for name in FACULTY:
            row = {"Faculty": name}
            for slot in SLOTS:
                if name in allotted:
                    row[slot] = allotted[name][slot]
                elif name in choices:
                    row[slot] = choices[name][slot]
                else:
                    row[slot] = ""
            rows.append(row)
        table = pd.DataFrame(rows)

        config = {}
        for slot in SLOTS:
            config[slot] = st.column_config.SelectboxColumn(
                slot, options=[""] + SLOT_SUBJECTS[slot]
            )

        edited = st.data_editor(
            table,
            column_config=config,
            disabled=["Faculty"],
            hide_index=True,
            use_container_width=True,
            key="allot_editor",
        )

        problems = []
        for slot in SLOTS:
            filled = edited[edited[slot] != ""][slot]
            repeated = filled[filled.duplicated()].unique()
            for subject in repeated:
                problems.append(subject + " is given to more than one faculty")
        for message in problems:
            st.warning(message)

        if st.button("Save Allotment", type="primary"):
            for index in range(len(edited)):
                name = edited.iloc[index]["Faculty"]
                picks = {}
                for slot in SLOTS:
                    picks[slot] = edited.iloc[index][slot]
                save_row(ALLOT_SHEET, name, picks)
            st.success("Allotment saved to the Allotment sheet.")


# ---------------------------------------------------------------- Main
st.title("Subject Allotment - MCMT SM Campus")
page = st.sidebar.radio("Go to", ["Faculty", "HOD"])

if page == "Faculty":
    faculty_page()
else:
    hod_page()
