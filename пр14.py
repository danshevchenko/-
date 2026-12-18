import datetime as dt
import sqlite3
import sys
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

LAB = 14
COLUMNS = ("id","surname","name","group_code","birthday","score","note")
TITLES = ("ID","Прізвище","Ім’я","Група","Дата народження","Бал","Примітка")

class Students:
    def __init__(self, filename):
        self.db=sqlite3.connect(filename)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS groups(code TEXT PRIMARY KEY, specialty TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS students(
            id INTEGER PRIMARY KEY, surname TEXT NOT NULL, name TEXT NOT NULL,
            group_code TEXT NOT NULL REFERENCES groups(code), birthday TEXT NOT NULL,
            score INTEGER NOT NULL DEFAULT 0 CHECK(score BETWEEN 0 AND 100), note TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS achievements(
            id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
            title TEXT NOT NULL, event_date TEXT NOT NULL
        );
        INSERT OR IGNORE INTO groups VALUES ('Ік-52','Інженерія програмного забезпечення'),('Ік-51','Інженерія програмного забезпечення');
        """)
    def list(self, order="id", desc=False, group="", minimum=None, born_since=None):
        order = order if order in COLUMNS else "id"
        where,args=[],[]
        for col,op,value in [("group_code","=",group),("score",">=",minimum),("birthday",">=",born_since)]:
            if value is not None and value!="":
                where.append(f"{col} {op} ?")
                args.append(value)
        condition=" WHERE "+" AND ".join(where) if where else ""
        return self.db.execute(f"SELECT * FROM students{condition} ORDER BY {order} {'DESC' if desc else 'ASC'}, id",args).fetchall()
    def save(self, data, ident=None):
        surname,name,group,birth,score,note=data
        if not surname.strip() or not name.strip(): raise ValueError("Введіть прізвище та ім’я.")
        normalized=(surname.strip(),name.strip(),group,dt.date.fromisoformat(birth).isoformat(),int(score),note)
        with self.db:
            if ident is None:
                return self.db.execute(
                    "INSERT INTO students(surname,name,group_code,birthday,score,note) VALUES (?,?,?,?,?,?)",
                    normalized).lastrowid
            self.db.execute("UPDATE students SET surname=?,name=?,group_code=?,birthday=?,score=?,note=? WHERE id=?",
                            (*normalized,ident))
            return ident
    def delete(self, ident):
        with self.db:self.db.execute("DELETE FROM students WHERE id=?",(ident,))
    def find_id(self, ident):
        return self.db.execute("SELECT * FROM students WHERE id=?",(ident,)).fetchone()
    def find_name(self, term):
        key=term.casefold()
        return [r for r in self.list("surname") if key in (r[1]+" "+r[2]).casefold()]
    def groups(self):
        return dict(self.db.execute("SELECT code,specialty FROM groups ORDER BY code").fetchall())
    def related(self, ident):
        return self.db.execute("SELECT title,event_date FROM achievements WHERE student_id=? ORDER BY event_date",(ident,)).fetchall()

def date_out(s): return dt.date.fromisoformat(s).strftime("%d.%m.%Y")

class App:
    def __init__(self,root,data):
        self.root,self.data=root,data
        self.selected=None
        self.order,self.desc="id",False
        self.cached=[]
        root.title(f"Практичне заняття №{LAB}: Студенти групи")
        root.geometry("1000x680")
        details=ttk.LabelFrame(root,text="Картка студента",padding=8)
        details.pack(fill="x",padx=8,pady=8)
        self.vars=[tk.StringVar() for _ in range(5)]
        self.major=tk.StringVar()
        for i,label in enumerate(TITLES[1:6]):
            row,col=divmod(i,3)
            ttk.Label(details,text=label).grid(row=row,column=col*2,sticky="e",padx=4,pady=3)
            if i==2:
                field=ttk.Combobox(details,textvariable=self.vars[i],values=list(data.groups()),state="readonly",width=16)
                field.bind("<<ComboboxSelected>>",lambda _:self.update_major())
            else: field=ttk.Entry(details,textvariable=self.vars[i],width=20)
            field.grid(row=row,column=col*2+1,sticky="ew")
            details.columnconfigure(col*2+1,weight=1)
        ttk.Label(details,textvariable=self.major).grid(row=2,column=0,columnspan=6,sticky="w")
        ttk.Label(details,text="Примітка").grid(row=3,column=0,sticky="e",padx=4)
        self.note=tk.Text(details,height=2,width=60)
        self.note.grid(row=3,column=1,columnspan=5,sticky="ew")
        bar=ttk.Frame(root)
        bar.pack(fill="x",padx=8,pady=2)
        buttons=[("Перший",lambda:self.move("first")),("Назад",lambda:self.move(-1)),
            ("Далі",lambda:self.move(1)),("Останній",lambda:self.move("last")),
            ("Новий",self.new),("Зберегти",self.save)]
        if LAB==14: buttons += [("Скасувати",self.cancel),("Видалити",self.delete),("Поля",self.schema)]
        for label,fun in buttons:ttk.Button(bar,text=label,command=fun).pack(side="left",padx=2)
        self.group_filter,self.min_filter,self.date_filter,self.search=[tk.StringVar() for _ in range(4)]
        if LAB==14:
            filterbar=ttk.LabelFrame(root,text="Фільтри та пошук",padding=5)
            filterbar.pack(fill="x",padx=8,pady=5)
            for label,v in [("Група",self.group_filter),("Бал від",self.min_filter),("Дата від (РРРР-ММ-ДД)",self.date_filter),("Ім’я або ID",self.search)]:
                ttk.Label(filterbar,text=label).pack(side="left",padx=(5,1))
                ttk.Entry(filterbar,textvariable=v,width=12).pack(side="left")
            for label,fn in [("Фільтр",self.refresh),("Пошук",self.find),("Скинути",self.reset)]:
                ttk.Button(filterbar,text=label,command=fn,width=8).pack(side="left",padx=2)
        self.table=ttk.Treeview(root,columns=COLUMNS,show="headings",selectmode="browse")
        for i,(f,label) in enumerate(zip(COLUMNS,TITLES)):
            self.table.heading(f,text=label,command=(lambda k=f:self.sort(k)) if LAB==14 else "")
            self.table.column(f,width=(48,150,110,87,128,55,240)[i],minwidth=38)
        self.table.pack(fill="both",expand=True,padx=8,pady=6)
        self.table.bind("<<TreeviewSelect>>",self.chosen)
        self.summary=tk.StringVar()
        ttk.Label(root,textvariable=self.summary).pack(anchor="w",padx=10)
        if LAB==14:
            self.child=ttk.Treeview(root,columns=("title","date"),show="headings",height=3)
            self.child.heading("title",text="Пов’язані досягнення")
            self.child.heading("date",text="Дата")
            self.child.pack(fill="x",padx=8,pady=5)
            sub=ttk.Frame(root);sub.pack(fill="x",padx=8)
            self.achievement=tk.StringVar()
            ttk.Entry(sub,textvariable=self.achievement,width=36).pack(side="left")
            ttk.Button(sub,text="Додати досягнення",command=self.add_achievement).pack(side="left",padx=4)
        self.refresh()
        self.new()

    def update_major(self):
        self.major.set("Спеціальність: "+self.data.groups().get(self.vars[2].get(),""))
    def new(self):
        self.selected=None
        self.table.selection_remove(*self.table.selection())
        for v,d in zip(self.vars,("","","Ік-52","2009-01-01","0")):v.set(d)
        self.note.delete("1.0","end")
        self.update_major()
        self.related()
    def populate(self,row):
        self.selected=row[0]
        for v,d in zip(self.vars,row[1:6]):v.set(d)
        self.note.delete("1.0","end")
        self.note.insert("1.0",row[6])
        self.update_major()
        self.related()
    def chosen(self,event=None):
        selection=self.table.selection()
        if selection:
            row=self.data.find_id(int(selection[0]))
            if row:self.populate(row)
    def focus(self,ident):
        key=str(ident)
        if self.table.exists(key):
            self.table.selection_set(key)
            self.table.see(key)
            self.chosen()
    def move(self,direction):
        ids=self.table.get_children()
        if not ids:return
        if direction=="first":index=0
        elif direction=="last":index=len(ids)-1
        else:
            current=ids.index(str(self.selected)) if str(self.selected) in ids else (-1 if direction==1 else len(ids))
            index=max(0,min(len(ids)-1,current+direction))
        self.focus(ids[index])
    def refresh(self):
        try:
            m=self.min_filter.get().strip()
            b=self.date_filter.get().strip()
            rows=self.data.list(self.order,self.desc,self.group_filter.get().strip(),int(m) if m else None,
                                dt.date.fromisoformat(b).isoformat() if b else None)
        except ValueError as error:
            messagebox.showerror("Фільтр",str(error))
            return
        self.display(rows)
    def display(self,rows):
        self.cached=rows
        self.table.delete(*self.table.get_children())
        for row in rows:
            self.table.insert("","end",iid=str(row[0]),values=(*row[:4],date_out(row[4]),*row[5:]))
        self.summary.set(f"Відображено записів: {len(rows)}")
    def save(self):
        try:
            ident=self.data.save([v.get() for v in self.vars]+[self.note.get("1.0","end-1c")],self.selected)
        except (ValueError,sqlite3.Error) as error:
            messagebox.showerror("Збереження",str(error))
            return
        self.refresh()
        self.focus(ident)
    def cancel(self):
        row=self.data.find_id(self.selected) if self.selected is not None else None
        self.populate(row) if row else self.new()
    def delete(self):
        if self.selected is not None and messagebox.askyesno("Видалення","Видалити вибраний запис та пов’язані досягнення?"):
            self.data.delete(self.selected)
            self.refresh()
            self.new()
    def sort(self,key):
        self.desc=not self.desc if self.order==key else False
        self.order=key
        self.refresh()
    def find(self):
        term=self.search.get().strip()
        if not term:
            self.refresh()
            return
        if term.isdecimal():
            row=self.data.find_id(int(term))
            rows=[row] if row else []
        else: rows=self.data.find_name(term)
        self.display(rows)
        if rows:self.focus(rows[0][0])
    def reset(self):
        for v in (self.group_filter,self.min_filter,self.date_filter,self.search):v.set("")
        self.refresh()
    def schema(self):
        entries=self.data.db.execute("PRAGMA table_info(students)").fetchall()
        messagebox.showinfo("Поля таблиці","\n".join(f"{label}: {r[1]} ({r[2]})" for label,r in zip(TITLES,entries)))
    def related(self):
        if LAB!=14:return
        self.child.delete(*self.child.get_children())
        if self.selected is None:return
        for title,date in self.data.related(self.selected):self.child.insert("","end",values=(title,date_out(date)))
    def add_achievement(self):
        title=self.achievement.get().strip()
        if self.selected is None or not title:return
        with self.data.db:
            self.data.db.execute("INSERT INTO achievements(student_id,title,event_date) VALUES(?,?,?)",
                (self.selected,title,dt.date.today().isoformat()))
        self.achievement.set("")
        self.related()

def self_test():
    data=Students(":memory:")
    a=data.save(("Коваль","Ірина","Ік-52","2008-03-05",90,"Приклад"))
    b=data.save(("Бондар","Олег","Ік-51","2008-12-01",61,""))
    assert data.find_id(a)[6]=="Приклад"
    assert [r[0] for r in data.list("score",True,minimum=70)]==[a]
    assert [r[0] for r in data.list(group="Ік-51",born_since="2008-12-01")]==[b]
    assert data.find_name("коВАЛЬ")[0][0]==a
    data.save(("Коваль","Ірина","Ік-52","2008-03-05",96,"Змінено"),a)
    with data.db:
        data.db.execute("INSERT INTO achievements(student_id,title,event_date) VALUES(?,?,?)",(a,"Конкурс","2026-01-08"))
    assert data.related(a)==[("Конкурс","2026-01-08")]
    assert data.find_id(a)[5]==96
    data.delete(a)
    assert data.find_id(a) is None and not data.related(a)
    assert date_out("2008-03-05")=="05.03.2008"
    print("Insert, update, delete, sorting, filters, both lookup modes, date and related records: passed.")

if __name__=="__main__":
    if "--self-test" in sys.argv:self_test()
    else:
        root=tk.Tk()
        data=Students(Path(__file__).resolve().with_name("students.sqlite3"))
        App(root,data)
        root.mainloop()
        data.db.close()

