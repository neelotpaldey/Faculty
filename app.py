import streamlit as st
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime

st.set_page_config(page_title="Subject Choice - MCMT", layout="wide")

SHEET_ID = "14PjhVMpB66bALxv4_CPJoKKnxWl9ImXRpQaeCuBesP4"
CHOICES_SHEET = "Choices"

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
st.title("Subject Choice - MCMT SM Campus")
st.write(
    "Pick at most one subject per semester for each university "
    "(maximum 6 in total). Press Submit when done. "
    "You can come back and change your choice later."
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
