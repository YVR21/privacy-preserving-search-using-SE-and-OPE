# gui_upload.py
import os, tkinter as tk
from tkinter import ttk, filedialog, messagebox
import shutil
from Working_Code_keyword_search_sorting import generate_key, save_salt_and_key, encrypt_and_upload_to_dropbox

LAST_PATH_FILE = "last_dataset_path.txt"

def display_upload_ui(parent):
    frame = ttk.Frame(parent, padding=20)
    frame.pack(expand=True, fill='both')

    ttk.Label(frame, text="Upload Dataset to Dropbox", font=("Segoe UI", 14)).pack(pady=10)

    def browse_file():
        path = filedialog.askopenfilename(
            filetypes=[("Data files", "*.csv *.xlsx *.xls")]
        )
        if not path:
            return
        upload_dataset(path)

    def upload_dataset(path):
        try:
            password = "strong_password"
            salt = os.urandom(16)
            key = generate_key(password, salt)
            save_salt_and_key(salt, key)
            encrypt_and_upload_to_dropbox(path, key, "encrypted_dataset_.csv")

            # --- record the exact file the user chose ---
            with open(LAST_PATH_FILE, "w") as f:
                f.write(path)

            messagebox.showinfo(
                "Success",
                "File uploaded and encrypted successfully.\n"
                f"I’ll use this file for subsequent queries:\n{path}"
            )
        except Exception as e:
            messagebox.showerror("Error", str(e))

    ttk.Button(frame, text="Browse Data File", command=browse_file).pack(pady=20)
