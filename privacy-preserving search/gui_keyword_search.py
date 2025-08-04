import tkinter as tk
from tkinter import ttk, messagebox
import pandas as pd
from base64 import urlsafe_b64encode
from Working_Code_keyword_search_sorting import *

def display_keyword_search_ui(parent):
    password = "strong_password"
    dataset_path = "D:/_STUDIES/SEM-V COMPLETE/CRYPTO/WORKING_CODE_1/code/dataset3.csv"
    gdrive_file_name = "encrypted_dataset_.csv"
    current_data = {}

    container = ttk.Frame(parent, padding=20)
    container.pack(expand=True, fill='both')

    label = ttk.Label(container, text="Step 1: Enter Search Term", font=("Segoe UI", 14))
    label.pack(pady=10)

    entry = ttk.Entry(container, width=40)
    entry.pack(pady=5)

    def step1_ok():
        try:
            if not os.path.exists('salt.bin') or not os.path.exists('encryption_key.bin'):
                salt = os.urandom(16)
                key = generate_key(password, salt)
                save_salt_and_key(salt, key)
            else:
                salt, key = load_salt_and_key()

            # Do not overwrite uploaded file unless needed
            if not os.path.exists('downloaded_encrypted_dataset.csv'):
                encrypt_and_upload_to_dropbox(dataset_path, key, gdrive_file_name)

            encrypted = download_encrypted_dataset_from_dropbox(gdrive_file_name)
            decrypted = decrypt_entire_dataset(encrypted, key)

            search_term = entry.get()
            if not search_term:
                messagebox.showerror("Error", "Search term is empty.")
                return

            search_index = create_searchable_index(key, search_term)
            search_index_encoded = urlsafe_b64encode(search_index).decode()
            matches = search_encrypted_dataset(encrypted, search_index_encoded)

            if matches.empty:
                messagebox.showinfo("Result", "Search term not found.")
                return

            df = decrypt_search_results(matches, key)
            df.to_excel("decrypted_search_results.xlsx", index=False)
            current_data["df"] = decrypted
            current_data["key"] = key
            step2(decrypted)
        except Exception as e:
            messagebox.showerror("Error", str(e))

    ttk.Button(container, text="OK", command=step1_ok).pack(pady=10)

    def step2(decrypted_df):
        for widget in container.winfo_children():
            widget.destroy()
        ttk.Label(container, text="Step 2: Select Column for Sorting", font=("Segoe UI", 14)).pack(pady=10)
        dropdown = ttk.Combobox(container, values=decrypted_df.columns.tolist(), state="readonly", width=40)
        dropdown.pack(pady=5)

        def step2_ok():
            selected_column = dropdown.get()
            current_data["column"] = selected_column
            step3()

        ttk.Button(container, text="OK", command=step2_ok).pack(pady=10)

    def step3():
        for widget in container.winfo_children():
            widget.destroy()
        ttk.Label(container, text="Step 3: Select Order", font=("Segoe UI", 14)).pack(pady=10)
        dropdown = ttk.Combobox(container, values=["asc", "desc"], state="readonly", width=40)
        dropdown.pack(pady=5)

        def sort_ok():
            col = current_data["column"]
            key = current_data["key"]
            df = current_data["df"]
            order = dropdown.get()
            ascending = order == "asc"
            try:
                df[col] = pd.to_numeric(df[col], errors="ignore")
            except:
                pass
            sorted_df = df.sort_values(by=col, ascending=ascending)
            sorted_df.to_excel("sorted_decrypted_dataset.xlsx", index=False)
            messagebox.showinfo("Success", "Sorted file saved.")
        ttk.Button(container, text="OK", command=sort_ok).pack(pady=10)