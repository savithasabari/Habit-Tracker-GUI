import tkinter as tk
from tkinter import messagebox, ttk
from datetime import date, timedelta, datetime
import json
import os
from collections import defaultdict
import csv

# ---------- Data ----------
habits = {}
current_category_filter = "All"
search_term = ""

categories = {
    "General": "No specific category",
    "Health": "Fitness, diet, etc.",
    "Work": "Productivity tasks",
    "Personal": "Hobbies, reading",
    "Finance": "Budgeting, saving"
}

category_colors = {
    "General": "#FFFFFF",
    "Health": "#FFEBEE",
    "Work": "#E3F2FD",
    "Personal": "#FFF3E0",
    "Finance": "#E8F5E9"
}

# ---------- Functions ----------
def add_habit():
    habit = habit_entry.get().strip()
    category = category_var.get()
    if habit:
        if habit in habits:
            messagebox.showwarning("Warning", "Habit already exists!")
        else:
            habits[habit] = {"category": category, "streak":0, "last_done":None, "history":[]}
            update_treeview()
            messagebox.showinfo("Success", f"Habit '{habit}' ({category}) added.")
            habit_entry.delete(0, tk.END)
            category_var.set("General")
    else:
        messagebox.showwarning("Warning", "Please enter a habit name.")

def edit_habit():
    selected = tree.selection()
    if not selected: messagebox.showwarning("Warning", "Select a habit to edit!"); return
    item = tree.item(selected[0])
    habit = item['values'][0]
    old_category = habits[habit]["category"]
    
    edit_window = tk.Toplevel(root)
    edit_window.title(f"Edit {habit}"); edit_window.geometry("300x150"); edit_window.transient(root); edit_window.grab_set()
    tk.Label(edit_window, text="New Name:").pack(pady=5)
    new_name_entry = tk.Entry(edit_window, width=30); new_name_entry.insert(0, habit); new_name_entry.pack(pady=5)
    tk.Label(edit_window, text="Category:").pack(pady=5)
    new_category_var = tk.StringVar(value=old_category)
    new_category_combo = ttk.Combobox(edit_window, textvariable=new_category_var, values=list(categories.keys()), state="readonly", width=27)
    new_category_combo.pack(pady=5)

    def save_edit():
        new_name = new_name_entry.get().strip(); new_category = new_category_var.get()
        if new_name and new_name != habit and new_name in habits:
            messagebox.showerror("Error", "New name already exists!"); return
        if new_name:
            if new_name != habit: habits[new_name] = habits.pop(habit)
            habits[new_name]["category"] = new_category
            update_treeview(); messagebox.showinfo("Success", f"Habit updated to '{new_name}' ({new_category}).")
            edit_window.destroy()
    ttk.Button(edit_window, text="Save", command=save_edit).pack(pady=10)

def mark_done():
    selected = tree.selection()
    if not selected: messagebox.showwarning("Warning", "Select a habit first!"); return
    item = tree.item(selected[0]); habit = item['values'][0]
    today = date.today(); last_done = habits[habit]["last_done"]; yesterday = today - timedelta(days=1)
    history = habits[habit]["history"]

    if last_done == today: messagebox.showinfo("Info", f"Habit '{habit}' already marked today."); return
    habits[habit]["streak"] = habits[habit]["streak"]+1 if last_done == yesterday else 1
    habits[habit]["last_done"] = today; history.append(today); history[:] = history[-30:]
    update_treeview(); update_stats()
    messagebox.showinfo("Success", f"Habit '{habit}' marked as done! Streak: {habits[habit]['streak']}")

def delete_habit():
    selected = tree.selection()
    if not selected: messagebox.showwarning("Warning", "Select a habit to delete!"); return
    item = tree.item(selected[0]); habit = item['values'][0]
    if messagebox.askyesno("Confirm", f"Delete '{habit}'?"):
        del habits[habit]; update_treeview(); update_stats(); messagebox.showinfo("Deleted", f"Habit '{habit}' deleted.")

def reset_streak():
    selected = tree.selection()
    if not selected: messagebox.showwarning("Warning", "Select a habit to reset!"); return
    item = tree.item(selected[0]); habit = item['values'][0]
    if messagebox.askyesno("Confirm", f"Reset streak for '{habit}' to 0?"):
        habits[habit]["streak"]=0; update_treeview(); update_stats(); messagebox.showinfo("Reset", f"Streak for '{habit}' reset.")

def view_history():
    selected = tree.selection()
    if not selected: messagebox.showwarning("Warning", "Select a habit to view history!"); return
    item = tree.item(selected[0]); habit = item['values'][0]; history = habits[habit]["history"]
    
    hist_window = tk.Toplevel(root); hist_window.title(f"History for {habit}"); hist_window.geometry("400x300"); hist_window.transient(root); hist_window.grab_set()
    tk.Label(hist_window, text=f"Mark Done Dates (Last 30):", font=("Arial", 12, "bold")).pack(pady=10)
    listbox = tk.Listbox(hist_window, height=15, width=50); listbox.pack(padx=20, fill=tk.BOTH, expand=True)
    if history:
        for d in sorted(history, reverse=True): listbox.insert(tk.END, d.strftime('%Y-%m-%d'))
    else: listbox.insert(tk.END, "No history yet.")

def update_treeview():
    for item in tree.get_children(): tree.delete(item)
    filtered = []
    for h,data in habits.items():
        if search_term and search_term.lower() not in h.lower(): continue
        if current_category_filter != "All" and data["category"] != current_category_filter: continue
        last_str = data["last_done"].strftime('%Y-%m-%d') if data["last_done"] else "Never"
        filtered.append((h,data["streak"],last_str,data["category"],data["last_done"]))
    filtered.sort(key=lambda x: x[1], reverse=True)
    for h,st,last,cat,last_done in filtered:
        tags = ["today"] if last_done==date.today() else [cat+"_tag"]
        tree.insert("", tk.END, values=(h,st,last,cat), tags=tags)
    tree.tag_configure("today", background="#D4EDDA")
    for cat,color in category_colors.items(): tree.tag_configure(cat+"_tag", background=color)

def filter_category(*args):
    global current_category_filter; current_category_filter = category_filter_var.get(); update_treeview()
def search_habits(*args):
    global search_term; search_term = search_entry.get().strip(); update_treeview()

def update_stats():
    total = len(habits); total_streak=sum(d["streak"] for d in habits.values()); avg = total_streak/total if total>0 else 0
    today = date.today(); done_today=sum(1 for d in habits.values() if d["last_done"]==today)
    longest = max((d["streak"] for d in habits.values()), default=0); completion = (done_today/total*100) if total>0 else 0
    stats_text.delete(1.0, tk.END)
    stats_text.insert(tk.END, f"📊 STATISTICS 📊\n\nTotal Habits: {total}\nTotal Streaks: {total_streak} days\nAverage Streak: {avg:.1f} days\nToday's Completion: {completion:.1f}%\nLongest Streak: {longest} days\n\nCategory Breakdown:\n")
    cat_stats=defaultdict(int)
    for d in habits.values(): cat_stats[d["category"]]+=d["streak"]
    for cat,st in sorted(cat_stats.items()): stats_text.insert(tk.END,f"  {cat}: {st} days\n")
    progress_bar['value'] = completion

def save_data():
    data_to_save = {}
    for h,d in habits.items():
        data_to_save[h] = {"category":d["category"], "streak":d["streak"], "last_done":d["last_done"].isoformat() if d["last_done"] else None, "history":[i.isoformat() for i in d["history"]]}
    with open("habits.json","w") as f: json.dump(data_to_save,f,indent=4)

def load_data():
    global habits
    if os.path.exists("habits.json"):
        try:
            with open("habits.json","r") as f:
                loaded=json.load(f); habits.clear()
                for h,d in loaded.items():
                    last_done=datetime.fromisoformat(d["last_done"]).date() if d["last_done"] else None
                    history=[datetime.fromisoformat(i).date() for i in d["history"]] if d["history"] else []
                    habits[h]={"category":d["category"], "streak":d["streak"], "last_done":last_done, "history":history}
            update_treeview(); update_stats()
        except: messagebox.showerror("Load Error","Error loading data. Starting fresh."); habits.clear()

def export_data():
    if not habits: messagebox.showinfo("Export","No data to export."); return
    filename=f"habits_export_{date.today().isoformat()}.json"
    with open(filename,"w") as f: json.dump({h:{"category":d["category"],"streak":d["streak"],"last_done":d["last_done"].isoformat() if d["last_done"] else None,"history":[i.isoformat() for i in d["history"]]} for h,d in habits.items()},f,indent=4)
    messagebox.showinfo("Export",f"Data exported to {filename}")

def export_stats_csv():
    if not habits: messagebox.showinfo("Export","No data to export."); return
    filename=f"habits_stats_{date.today().isoformat()}.csv"
    with open(filename,"w",newline="") as csvfile:
        writer=csv.writer(csvfile); writer.writerow(["Habit","Category","Streak","Last Done"])
        for h,d in habits.items():
            last_done=d["last_done"].strftime('%Y-%m-%d') if d["last_done"] else "Never"
            writer.writerow([h,d["category"],d["streak"],last_done])
    messagebox.showinfo("Export",f"Statistics exported to {filename}")

def clear_all_data():
    if messagebox.askyesno("Confirm","Clear ALL data? This will delete all habits and cannot be undone."):
        habits.clear(); 
        if os.path.exists("habits.json"): os.remove("habits.json")
        update_treeview(); update_stats(); messagebox.showinfo("Cleared","All data cleared!")

def show_settings():
    settings_text.config(state=tk.NORMAL); settings_text.delete(1.0, tk.END)
    settings_text.insert(tk.END,"Settings & Info\n\n")
    settings_text.insert(tk.END,"• Data is saved automatically to 'habits.json' on exit.\n")
    settings_text.insert(tk.END,"• History tracks up to 30 recent completions per habit.\n")
    settings_text.insert(tk.END,"• Streaks reset if a day is missed.\n")
    settings_text.insert(tk.END,"• You can export habits to JSON or CSV.\n")
    settings_text.config(state=tk.DISABLED)

# ---------- GUI ----------
root=tk.Tk(); root.title("🌿 Advanced Habit Tracker 🌿"); root.geometry("900x700"); root.config(bg="#EAF0F1")
style=ttk.Style(); style.theme_use("default"); style.configure("Treeview",font=("Arial",10)); style.configure("Treeview.Heading",font=("Arial",11,"bold"))

title_label=tk.Label(root,text="🌿 ADVANCED HABIT TRACKER 🌿",font=("Helvetica",24,"bold"),bg="#EAF0F1",fg="#2C3E50"); title_label.pack(pady=10)
notebook=ttk.Notebook(root); notebook.pack(fill=tk.BOTH,expand=True,padx=10,pady=10)

# --- Habits Tab ---
habits_frame=ttk.Frame(notebook); notebook.add(habits_frame,text="📋 Habits")
input_frame=tk.Frame(habits_frame,bg="#EAF0F1"); input_frame.pack(pady=10,fill=tk.X)
tk.Label(input_frame,text="Habit Name:",font=("Arial",12),bg="#EAF0F1").grid(row=0,column=0,padx=5,sticky="w")
habit_entry=tk.Entry(input_frame,width=30,font=("Arial",12),relief="solid",bd=1); habit_entry.grid(row=0,column=1,padx=5,pady=5)
tk.Label(input_frame,text="Category:",font=("Arial",12),bg="#EAF0F1").grid(row=0,column=2,padx=5,sticky="w")
category_var=tk.StringVar(value="General")
category_combo=ttk.Combobox(input_frame,textvariable=category_var,values=list(categories.keys()),state="readonly",width=15); category_combo.grid(row=0,column=3,padx=5,pady=5)
ttk.Button(input_frame,text="➕ Add Habit",command=add_habit).grid(row=0,column=4,padx=10)

search_frame=tk.Frame(habits_frame,bg="#EAF0F1"); search_frame.pack(pady=5,fill=tk.X)
tk.Label(search_frame,text="Search:",font=("Arial",10),bg="#EAF0F1").pack(side=tk.LEFT,padx=5)
search_entry=tk.Entry(search_frame,width=20,font=("Arial",10)); search_entry.pack(side=tk.LEFT,padx=5); search_entry.bind('<KeyRelease>',search_habits)
tk.Label(search_frame,text="Filter Category:",font=("Arial",10),bg="#EAF0F1").pack(side=tk.LEFT,padx=(20,5))
category_filter_var=tk.StringVar(value="All")
category_filter_combo=ttk.Combobox(search_frame,textvariable=category_filter_var,values=["All"]+list(categories.keys()),state="readonly",width=15); category_filter_combo.pack(side=tk.LEFT,padx=5); category_filter_combo.bind('<<ComboboxSelected>>',filter_category)

columns=("Habit","Streak","Last Done","Category"); tree=ttk.Treeview(habits_frame,columns=columns,show="headings",height=15)
for col in columns: tree.heading(col,text=col); tree.column(col,width=200,anchor=tk.W)
scrollbar=ttk.Scrollbar(habits_frame,orient=tk.VERTICAL,command=tree.yview); tree.configure(yscrollcommand=scrollbar.set)
tree.pack(side=tk.LEFT,fill=tk.BOTH,expand=True,padx=(0,5),pady=10); scrollbar.pack(side=tk.RIGHT,fill=tk.Y,pady=10)

buttons_frame=tk.Frame(habits_frame,bg="#EAF0F1"); buttons_frame.pack(pady=10)
ttk.Button(buttons_frame,text="✅ Mark Done",command=mark_done).grid(row=0,column=0,padx=5)
ttk.Button(buttons_frame,text="✏️ Edit",command=edit_habit).grid(row=0,column=1,padx=5)
ttk.Button(buttons_frame,text="🗑 Delete",command=delete_habit).grid(row=0,column=2,padx=5)
ttk.Button(buttons_frame,text="🔄 Reset Streak",command=reset_streak).grid(row=0,column=3,padx=5)
ttk.Button(buttons_frame,text="📜 View History",command=view_history).grid(row=0,column=4,padx=5)

# --- Statistics Tab ---
stats_frame=tk.Frame(notebook); notebook.add(stats_frame,text="📊 Statistics")
stats_text=tk.Text(stats_frame,wrap=tk.WORD,font=("Arial",11),height=20,width=80,bg="#F8F9FA",relief="flat"); stats_scrollbar=ttk.Scrollbar(stats_frame,orient=tk.VERTICAL,command=stats_text.yview); stats_text.configure(yscrollcommand=stats_scrollbar.set)
stats_text.pack(side=tk.LEFT,fill=tk.BOTH,expand=True,padx=10,pady=10); stats_scrollbar.pack(side=tk.RIGHT,fill=tk.Y,pady=10)
progress_label=tk.Label(stats_frame,text="Today's Progress:",font=("Arial",11,"bold")); progress_label.pack(pady=(10,0))
progress_bar=ttk.Progressbar(stats_frame,length=300,maximum=100); progress_bar.pack(pady=5)

# --- Settings Tab ---
settings_frame=tk.Frame(notebook); notebook.add(settings_frame,text="⚙️ Settings")
settings_text=tk.Text(settings_frame,wrap=tk.WORD,font=("Arial",11),height=20,width=80,bg="#F8F9FA",relief="flat",state=tk.DISABLED); settings_text.pack(fill=tk.BOTH,expand=True,padx=20,pady=10)
ttk.Button(settings_frame,text="💾 Export JSON",command=export_data).pack(pady=5)
ttk.Button(settings_frame,text="📊 Export CSV",command=export_stats_csv).pack(pady=5)
ttk.Button(settings_frame,text="🧹 Clear All Data",command=clear_all_data).pack(pady=5)
ttk.Button(settings_frame,text="ℹ️ Show Info",command=show_settings).pack(pady=5)

# ---------- Run ----------
load_data()
root.protocol("WM_DELETE_WINDOW", lambda: (save_data(), root.destroy()))
root.mainloop()
