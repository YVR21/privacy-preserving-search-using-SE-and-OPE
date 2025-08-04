# gui_range_query.py
import os, tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pandas as pd
from cryptography.fernet import Fernet
from Working_Code_Range_Query import generate_keys, save_keys, encrypt_dataset, ope_encrypt

LAST_PATH_FILE = "last_dataset_path.txt"

def load_uploaded_dataset():
    if not os.path.exists(LAST_PATH_FILE):
        messagebox.showerror(
            "No dataset",
            "Please upload a dataset first (using the Upload UI)."
        )
        return None

    path = open(LAST_PATH_FILE).read().strip()
    ext  = os.path.splitext(path)[1].lower()

    try:
        if ext in ('.xls', '.xlsx'):
            df = pd.read_excel(path)
        else:
            df = pd.read_csv(path)
    except Exception as e:
        messagebox.showerror("Load error", str(e))
        return None

    # — DEBUG: uncomment to see what was loaded —
    # print("Loaded:", path)
    # print(df.dtypes)

    return df

def display_range_query_ui(root):
    df = load_uploaded_dataset()
    if df is None:
        return

    numeric_cols = df.select_dtypes(include='number').columns.tolist()
    if not numeric_cols:
        messagebox.showerror(
            "No numeric columns",
            f"Loaded file has these columns:\n{df.columns.tolist()}\n\n"
            "But none are numeric according to pandas."
        )
        return

    state = {}
    container = ttk.Frame(root, padding=20)
    container.pack(expand=True, fill='both')

    # — Step 1: pick numeric column —
    ttk.Label(container, text="Step 1: Select Numeric Column", font=("Segoe UI", 14)).pack(pady=10)
    colbox = ttk.Combobox(container, values=numeric_cols, state="readonly", width=40)
    colbox.pack(pady=5)
    def pick_col():
        c = colbox.get()
        if not c:
            return messagebox.showerror("Error", "Please pick a column.")
        state['column'] = c
        step2()
    ttk.Button(container, text="OK", command=pick_col).pack(pady=10)

    # — Step 2: enter start of range —
    def step2():
        for w in container.winfo_children(): w.destroy()
        ttk.Label(container, text="Step 2: Enter Start of Range", font=("Segoe UI", 14)).pack(pady=10)
        start_e = ttk.Entry(container, width=40); start_e.pack(pady=5)
        def save_start():
            try:
                state['start'] = int(start_e.get())
            except ValueError:
                return messagebox.showerror("Error", "Enter a valid integer.")
            step3()
        ttk.Button(container, text="OK", command=save_start).pack(pady=10)

    # — Step 3: enter end + run query —
    def step3():
        for w in container.winfo_children(): w.destroy()
        ttk.Label(container, text="Step 3: Enter End of Range", font=("Segoe UI", 14)).pack(pady=10)
        end_e = ttk.Entry(container, width=40); end_e.pack(pady=5)
        def run_query():
            try:
                state['end'] = int(end_e.get())
            except ValueError:
                return messagebox.showerror("Error", "Enter a valid integer.")

            # load/create OPE+Fernet keys
            password = "strong_password"
            (scale, salt), fernet_key = generate_keys(password)
            save_keys((scale, salt), fernet_key)

            # encrypt only once
            fernet = Fernet(fernet_key)
            enc_df = encrypt_dataset(df, (scale, salt), fernet)


            # build mask
            s_enc = ope_encrypt(state['start'], scale, salt)
            e_enc = ope_encrypt(state['end'],   scale, salt)
            mask  = (enc_df[state['column']] >= s_enc) & (enc_df[state['column']] <= e_enc)

            # save outputs
            enc_df[mask].to_csv("encrypted_range_results.csv", index=False)
            df[mask].to_csv("decrypted_range_results.csv", index=False)

            messagebox.showinfo(
                "Success",
                "Encrypted hits → encrypted_range_results.csv\n"
                "Decrypted hits → decrypted_range_results.csv"
            )

        ttk.Button(container, text="OK", command=run_query).pack(pady=10)

    # no need to set title/geometry here if you’re embedded
