import sqlite3
from datetime import datetime
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from tkinter.font import Font

# ================================
# DATABASE SETUP
# ================================
conn = sqlite3.connect("library.db")
cur = conn.cursor()

cur.executescript("""
CREATE TABLE IF NOT EXISTS books (
    book_id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    year INTEGER,
    available INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS members (
    member_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE
);

CREATE TABLE IF NOT EXISTS borrow (
    borrow_id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER,
    member_id INTEGER,
    borrow_date TEXT,
    return_date TEXT,
    FOREIGN KEY (book_id) REFERENCES books(book_id),
    FOREIGN KEY (member_id) REFERENCES members(member_id)
);
""")
conn.commit()\
# ================================
# RESET AUTO-INCREMENT COUNTER IF EMPTY
# ================================
cur.execute("SELECT COUNT(*) FROM books")
book_count = cur.fetchone()[0]

# If there are no books, reset the auto-increment ID counter
if book_count == 0:
    cur.execute("DELETE FROM sqlite_sequence WHERE name='books'")
    conn.commit()
# ================================
# CRUD FUNCTIONS
# ================================
def add_book():
    title = simpledialog.askstring("Book Title", "Enter book title:")
    author = simpledialog.askstring("Author Name", "Enter author name:")
    year = simpledialog.askinteger("Year", "Enter year of publication:")
    if title and author and year:
        cur.execute("INSERT INTO books (title, author, year) VALUES (?, ?, ?)", (title, author, year))
        conn.commit()
        messagebox.showinfo("Success", f"✅ Book '{title}' added successfully.")
        show_books()

def add_member():
    name = simpledialog.askstring("Member Name", "Enter member name:")
    email = simpledialog.askstring("Member Email", "Enter member email:")
    if name and email:
        try:
            cur.execute("INSERT INTO members (name, email) VALUES (?, ?)", (name, email))
            conn.commit()
            messagebox.showinfo("Success", f"✅ Member '{name}' added successfully.")
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Email already exists!")

def delete_book():
    book_id = simpledialog.askinteger("Delete Book", "Enter Book ID to delete:")
    if book_id:
        cur.execute("SELECT * FROM books WHERE book_id=?", (book_id,))
        result = cur.fetchone()
        if result:
            confirm = messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete book ID {book_id}?")
            if confirm:
                cur.execute("DELETE FROM books WHERE book_id=?", (book_id,))
                conn.commit()
                messagebox.showinfo("Deleted", f"🗑️ Book ID {book_id} deleted successfully.")
                show_books()
        else:
            messagebox.showerror("Error", "❌ Book ID not found.")

def show_books():
    for row in tree.get_children():
        tree.delete(row)
    cur.execute("SELECT * FROM books")
    rows = cur.fetchall()
    for r in rows:
        status = "Available" if r[4] == 1 else "Borrowed"
        tree.insert("", "end", values=(r[0], r[1], r[2], r[3], status))

def borrow_book():
    book_id = simpledialog.askinteger("Borrow Book", "Enter Book ID to borrow:")
    member_id = simpledialog.askinteger("Member ID", "Enter Member ID:")
    if book_id and member_id:
        cur.execute("SELECT available FROM books WHERE book_id=?", (book_id,))
        available = cur.fetchone()
        if available and available[0] == 1:
            cur.execute("UPDATE books SET available=0 WHERE book_id=?", (book_id,))
            cur.execute(
                "INSERT INTO borrow (book_id, member_id, borrow_date) VALUES (?, ?, ?)",
                (book_id, member_id, datetime.now().strftime("%Y-%m-%d"))
            )
            conn.commit()
            messagebox.showinfo("Success", f"📖 Book ID {book_id} borrowed successfully.")
            show_books()
        else:
            messagebox.showerror("Error", "❌ Book is not available for borrowing.")

def return_book():
    book_id = simpledialog.askinteger("Return Book", "Enter Book ID to return:")
    if book_id:
        cur.execute("SELECT available FROM books WHERE book_id=?", (book_id,))
        available = cur.fetchone()
        if available and available[0] == 0:
            cur.execute("UPDATE books SET available=1 WHERE book_id=?", (book_id,))
            cur.execute(
                "UPDATE borrow SET return_date=? WHERE book_id=? AND return_date IS NULL",
                (datetime.now().strftime("%Y-%m-%d"), book_id)
            )
            conn.commit()
            messagebox.showinfo("Success", f"✅ Book ID {book_id} returned successfully.")
            show_books()
        else:
            messagebox.showerror("Error", "⚠️ Book is not currently borrowed.")

def show_borrowed_books():
    borrow_window = tk.Toplevel(root)
    borrow_window.title("Borrowed Books")
    borrow_window.geometry("750x400")
    style = ttk.Style()
    style.configure("Borrow.Treeview", rowheight=25, font=("Helvetica", 11), background="#ECF0F1", foreground="black")
    style.map("Borrow.Treeview", background=[("selected", "#3498DB")])
    borrow_tree = ttk.Treeview(borrow_window, columns=("ID","Book","Member","Borrowed","Status"), show='headings', style="Borrow.Treeview")
    borrow_tree.heading("ID", text="Borrow ID")
    borrow_tree.heading("Book", text="Book")
    borrow_tree.heading("Member", text="Member")
    borrow_tree.heading("Borrowed", text="Borrow Date")
    borrow_tree.heading("Status", text="Status")
    borrow_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    cur.execute("""
        SELECT b.borrow_id, bk.title, m.name, b.borrow_date, b.return_date
        FROM borrow b
        JOIN books bk ON b.book_id = bk.book_id
        JOIN members m ON b.member_id = m.member_id
    """)
    rows = cur.fetchall()
    for i, r in enumerate(rows):
        status = "Returned" if r[4] else "Borrowed"
        borrow_tree.insert("", "end", values=(r[0], r[1], r[2], r[3], status), tags=('evenrow',) if i%2==0 else ('oddrow',))
    
    borrow_tree.tag_configure('evenrow', background="#ECF0F1")
    borrow_tree.tag_configure('oddrow', background="#BDC3C7")

# ================================
# GUI SETUP
# ================================
root = tk.Tk()
root.title("📚 Library Management System")
root.geometry("900x400")
root.configure(bg="#34495E")

# Fonts
header_font = Font(family="Helvetica", size=18, weight="bold")
btn_font = Font(family="Helvetica", size=12, weight="bold")

# Header
title_label = tk.Label(root, text="📚 Library Management System", bg="#34495E", fg="white", font=header_font)
title_label.pack(pady=15)

# Frame for Buttons
frame = tk.Frame(root, bg="#34495E")
frame.pack(pady=10)

# Function for 3D hover effect
def on_enter(e):
    e.widget['bg'] = '#2980B9'

def on_leave(e):
    e.widget['bg'] = '#3498DB'
# Buttons with hover
buttons = [
    ("Add Book", add_book),
    ("Add Member", add_member),
    ("Borrow Book", borrow_book),
    ("Return Book", return_book),
    ("Delete Book", delete_book),
    ("Borrowed Books", show_borrowed_books)
]
for i, (text, func) in enumerate(buttons):
    btn = tk.Button(frame, text=text, command=func, width=13, height=2,
                    bg="#3498DB", fg="white", relief="raised", bd=6, font=btn_font,
                    activebackground="#2980B9", activeforeground="white")
    btn.grid(row=0, column=i, padx=10, pady=5)
    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)

# Treeview for Books
style = ttk.Style()
style.theme_use("clam")
style.configure("Treeview", background="#ECF0F1", foreground="black", rowheight=25, fieldbackground="#ECF0F1", font=("Helvetica", 11))
style.map('Treeview', background=[('selected', '#3498DB')])

tree = ttk.Treeview(root, columns=("ID","Title","Author","Year","Status"), show='headings')
tree.heading("ID", text="Book ID")
tree.heading("Title", text="Title")
tree.heading("Author", text="Author")
tree.heading("Year", text="Year")
tree.heading("Status", text="Status")
tree.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
tree.tag_configure('oddrow', background="#ECF0F1")
tree.tag_configure('evenrow', background="#BDC3C7")
show_books()
root.mainloop()
conn.close()
