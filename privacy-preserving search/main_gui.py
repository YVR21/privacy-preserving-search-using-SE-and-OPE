import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from gui_upload import display_upload_ui
from gui_keyword_search import display_keyword_search_ui
from gui_range_query import display_range_query_ui

def main():
    root = tk.Tk()
    root.title("Encrypted Dataset GUI")
    root.geometry("1000x600")
    root.configure(bg="#1E1E2F")

    style = ttk.Style()
    style.configure("TButton", font=("Segoe UI", 12), padding=10)
    style.configure("TLabel", background="#1E1E2F", foreground="white", font=("Segoe UI", 16, "bold"))
    style.configure("TFrame", background="#1E1E2F")

    container = ttk.Frame(root)
    container.pack(fill="both", expand=True)

    sidebar = ttk.Frame(container, width=200)
    sidebar.pack(side="left", fill="y")
    sidebar.configure(style="TFrame")

    content_frame = ttk.Frame(container)
    content_frame.pack(side="right", fill="both", expand=True)

    def clear_content():
        for widget in content_frame.winfo_children():
            widget.destroy()

    def show_upload():
        clear_content()
        display_upload_ui(content_frame)

    def show_keyword_search():
        clear_content()
        display_keyword_search_ui(content_frame)

    def show_range_query():
        clear_content()
        display_range_query_ui(content_frame)

    def exit_app():
        root.destroy()

    ttk.Label(sidebar, text="MENU", font=("Segoe UI", 14, "bold")).pack(pady=20)
    ttk.Button(sidebar, text="⬆️ Upload Dataset", command=show_upload).pack(pady=10, fill="x")
    ttk.Button(sidebar, text="🔍 Keyword Search", command=show_keyword_search).pack(pady=10, fill="x")
    ttk.Button(sidebar, text="📊 Range Query", command=show_range_query).pack(pady=10, fill="x")
    ttk.Button(sidebar, text="❌ Exit", command=exit_app).pack(pady=10, fill="x")

    root.mainloop()

if __name__ == "__main__":
    main()