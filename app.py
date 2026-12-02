import json
import requests
import streamlit as st
from datetime import datetime

st.set_page_config(page_title="Subject Choice - MCMT", layout="wide")

SCRIPT_URL = "https://script.google.com/macros/s/AKfycbyqiO0p83ANBw461Ad0NB2v3MkUv6YG-j1YJuSBQwJ6krtSK9d7vj-JhKMMJLCl6oKpeg/exec"

FACULTY = [
    "Neelotpal Sir",
    "Shakshi Maam",
    "Mrigank Sir",
    "Sanjay Sir",
    "Ravi Bhushan Sir",
    "Ashutosh Sir",
    "Abhijit Sir",
    "Rahul Sir"
]

NONE_OPTION = "-- Not choosing --"
DEFAULT_COLOR = "#ffd966"

# Edit these lists to add the remaining subjects (theory + labs).
SUBJECTS = {
    "MGKVP": {
        "Sem II": [
            "BCA-S106T - C Programming",
            "BCA-S107 - Digital Electronics & Computer Organization",
            "BCA-S108 - Organization Behaviour",
            "BCA-S109 - Financial Accounting & Management",
            "BCA-S110-E1 - Discrete Mathematics",
        ],
        "Sem IV": [
            "BCA-S206T - Computer Graphics & Multimedia Application",
            "BCA-S207 - Operating System",
            "BCA-S208 - Software Engineering",
            "BCA-S209 - Optimization Techniques",
            "BCA-S210-E1 - Graph Theory & Combinatorics",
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

HEADERS = ["Faculty"] + SLOTS + ["Updated At", "Color"]


def load_old_choices(faculty):
    """Returns the saved choices of one faculty as {column name: value}"""
    try:
        response = requests.get(SCRIPT_URL, timeout=30)
        values = response.json()
    except Exception:
        st.warning("Could not read old choices. You can still submit new ones.")
        return {}

    if len(values) < 2:
        return {}

    # every submission is a new row, so look from the newest row backwards
    headers = values[0]
    newest_first = values[1:][::-1]
    for row in newest_first:
        if str(row[0]).strip() == faculty:
            record = {}
            for index in range(len(headers)):
                record[headers[index]] = str(row[index])
            return record
    return {}


def save_choices(faculty, picks, color):
    now = datetime.now().strftime("%d-%m-%Y %H:%M")
    row = [faculty]
    for slot in SLOTS:
        row.append(picks[slot])
    row.append(now)
    row.append(color)

    body = json.dumps({"headers": HEADERS, "row": row, "color": color})
    try:
        response = requests.post(SCRIPT_URL, data=body, timeout=30)
        return response.text.strip()
    except Exception:
        return ""


st.title("Subject Choice - MCMT SM Campus")
st.write(
    "Pick at most one subject per semester for each university "
    "(maximum 6 in total). Choose your colour, then press Submit. "
    "Your row in the Excel sheet will use that colour. "
    "You can come back and change your choice later."
)

faculty = st.selectbox("Your name", FACULTY)
old_choices = load_old_choices(faculty)

old_color = old_choices.get("Color", "")
if len(old_color) != 7 or not old_color.startswith("#"):
    old_color = DEFAULT_COLOR

with st.form("choice_form"):
    color = st.color_picker("Your colour", old_color)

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

    reply = save_choices(faculty, to_save, color)
    if reply.startswith("ok"):
        count = len([v for v in to_save.values() if v != ""])
        st.success("Saved. You have chosen " + str(count) + " subject(s).")
        st.caption("Script reply: " + reply)
    else:
        st.error("Could not save. Please try again or tell the HOD.")

if old_choices.get("Updated At", "") != "":
    st.caption("Last submitted: " + old_choices["Updated At"])
