import json
import random
import string
from pathlib import Path
from datetime import datetime

import streamlit as st

DATABASE = "library.json"


# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------

def load_data():
    if Path(DATABASE).exists():
        with open(DATABASE, "r") as f:
            content = f.read().strip()
            if content:
                return json.loads(content)
    data = {"books": [], "members": []}
    save_data(data)
    return data


def save_data(data):
    with open(DATABASE, "w") as f:
        json.dump(data, f, indent=4, default=str)


def gen_id(prefix="B"):
    random_id = "".join(random.choice(string.ascii_uppercase + string.digits) for _ in range(5))
    return f"{prefix}-{random_id}"


def get_data():
    """Data lives in session_state so it persists across reruns in one session,
    but is loaded fresh from disk the first time."""
    if "data" not in st.session_state:
        st.session_state.data = load_data()
    return st.session_state.data


def persist():
    save_data(st.session_state.data)


# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(page_title="Library Management System", page_icon="📚", layout="wide")

data = get_data()

st.title("📚 Library Management System")

menu = st.sidebar.radio(
    "Menu",
    [
        "Add Book",
        "List Books",
        "Add Member",
        "List Members",
        "Borrow Book",
        "Return Book",
    ],
)

st.sidebar.markdown("---")
st.sidebar.metric("Total Books", len(data["books"]))
st.sidebar.metric("Total Members", len(data["members"]))


# ---------------------------------------------------------------------------
# Add Book
# ---------------------------------------------------------------------------
if menu == "Add Book":
    st.header("Add a New Book")
    with st.form("add_book_form", clear_on_submit=True):
        title = st.text_input("Book Title")
        author = st.text_input("Author Name")
        copies = st.number_input("Number of Copies", min_value=1, step=1, value=1)
        submitted = st.form_submit_button("Add Book")

    if submitted:
        if not title.strip() or not author.strip():
            st.error("Title and author cannot be empty.")
        else:
            book = {
                "id": gen_id("B"),
                "title": title.strip(),
                "author": author.strip(),
                "total_copies": int(copies),
                "available_copies": int(copies),
                "added_on": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            data["books"].append(book)
            persist()
            st.success(f"Book '{title}' added successfully! (ID: {book['id']})")


# ---------------------------------------------------------------------------
# List Books
# ---------------------------------------------------------------------------
elif menu == "List Books":
    st.header("All Books")
    if not data["books"]:
        st.info("No books found.")
    else:
        search = st.text_input("🔍 Search by title or author")
        books = data["books"]
        if search:
            s = search.lower()
            books = [b for b in books if s in b["title"].lower() or s in b["author"].lower()]

        table = [
            {
                "ID": b["id"],
                "Title": b["title"],
                "Author": b["author"],
                "Available / Total": f"{b['available_copies']} / {b['total_copies']}",
                "Added On": b["added_on"],
            }
            for b in books
        ]
        st.dataframe(table, use_container_width=True, hide_index=True)


# ---------------------------------------------------------------------------
# Add Member
# ---------------------------------------------------------------------------
elif menu == "Add Member":
    st.header("Add a New Member")
    with st.form("add_member_form", clear_on_submit=True):
        name = st.text_input("Member Name")
        email = st.text_input("Member Email")
        submitted = st.form_submit_button("Add Member")

    if submitted:
        if not name.strip() or not email.strip():
            st.error("Name and email cannot be empty.")
        else:
            member = {
                "member_id": gen_id("M"),
                "name": name.strip(),
                "email": email.strip(),
                "borrowed": [],
            }
            data["members"].append(member)
            persist()
            st.success(f"Member '{name}' added successfully! (ID: {member['member_id']})")


# ---------------------------------------------------------------------------
# List Members
# ---------------------------------------------------------------------------
elif menu == "List Members":
    st.header("All Members")
    if not data["members"]:
        st.info("No members found.")
    else:
        for m in data["members"]:
            with st.expander(f"{m['name']} ({m['member_id']}) — {m['email']}"):
                if m["borrowed"]:
                    st.write("**Currently borrowed:**")
                    st.table(
                        [
                            {"Book ID": b["book_id"], "Title": b["title"], "Borrowed On": b["borrow_on"]}
                            for b in m["borrowed"]
                        ]
                    )
                else:
                    st.write("No books currently borrowed.")


# ---------------------------------------------------------------------------
# Borrow Book
# ---------------------------------------------------------------------------
elif menu == "Borrow Book":
    st.header("Borrow a Book")

    if not data["members"]:
        st.warning("No members exist yet. Add a member first.")
    elif not data["books"]:
        st.warning("No books exist yet. Add a book first.")
    else:
        member_options = {f"{m['name']} ({m['member_id']})": m["member_id"] for m in data["members"]}
        book_options = {
            f"{b['title']} by {b['author']} ({b['id']}) - {b['available_copies']} available": b["id"]
            for b in data["books"]
        }

        member_label = st.selectbox("Select Member", list(member_options.keys()))
        book_label = st.selectbox("Select Book", list(book_options.keys()))

        if st.button("Borrow Book"):
            member_id = member_options[member_label]
            book_id = book_options[book_label]

            member = next(m for m in data["members"] if m["member_id"] == member_id)
            book = next(b for b in data["books"] if b["id"] == book_id)

            if book["available_copies"] <= 0:
                st.error("Sorry, this book is out of stock!")
            else:
                borrow_entry = {
                    "book_id": book["id"],
                    "title": book["title"],
                    "borrow_on": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                }
                member["borrowed"].append(borrow_entry)
                book["available_copies"] -= 1
                persist()
                st.success(f"'{book['title']}' borrowed by {member['name']} successfully!")


# ---------------------------------------------------------------------------
# Return Book
# ---------------------------------------------------------------------------
elif menu == "Return Book":
    st.header("Return a Book")

    members_with_books = [m for m in data["members"] if m["borrowed"]]

    if not members_with_books:
        st.info("No members currently have borrowed books.")
    else:
        member_options = {f"{m['name']} ({m['member_id']})": m["member_id"] for m in members_with_books}
        member_label = st.selectbox("Select Member", list(member_options.keys()))
        member_id = member_options[member_label]
        member = next(m for m in data["members"] if m["member_id"] == member_id)

        borrow_options = {
            f"{b['title']} ({b['book_id']}) - borrowed on {b['borrow_on']}": i
            for i, b in enumerate(member["borrowed"])
        }
        borrow_label = st.selectbox("Select Book to Return", list(borrow_options.keys()))

        if st.button("Return Book"):
            idx = borrow_options[borrow_label]
            selected = member["borrowed"].pop(idx)

            book = next((bk for bk in data["books"] if bk["id"] == selected["book_id"]), None)
            if book:
                book["available_copies"] += 1

            persist()
            st.success(f"'{selected['title']}' returned successfully!")