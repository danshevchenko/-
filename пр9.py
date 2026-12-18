import csv
import math
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import sys

class Tabulation:
    @staticmethod
    def calculate(start, end, step):
        if not all(math.isfinite(v) for v in (start, end, step)):
            raise ValueError("Межі й крок мають бути скінченними.")
        if step <= 0 or end < start:
            raise ValueError("Крок має бути додатним, а ліва межа не більшою за праву.")
        interval = (end - start) / step
        if not math.isfinite(interval) or interval >= 5000:
            raise ValueError("Зменште інтервал або збільште крок (до 5000 точок).")
        n = math.floor(interval + 1e-10) + 1
        result = []
        for i in range(n):
            x = min(end, start + step * i)
            result.append((x, math.sin(x) + 1, math.cos(x)))
        return result

class App:
    def __init__(self, root):
        self.root = root
        root.title("Табулювання функції")
        root.geometry("780x720")
        root.minsize(550, 600)
        icon = tk.PhotoImage(width=20, height=20)
        icon.put("#245c9e", to=(0, 0, 20, 20))
        for i in range(3, 17):
            y = int(10 + 5 * math.sin(i / 2))
            icon.put("#ffffff", to=(i, y, i + 1, y + 2))
        root.iconphoto(True, icon)
        self.icon = icon
        self.values = []
        self.summary = tk.StringVar(value="Введіть межі та крок.")
        ttk.Label(root, text="y = sin(x) + 1", font=("Segoe UI", 16, "bold")).pack(pady=8)
        inputs = ttk.Frame(root)
        inputs.pack(fill="x", padx=12)
        self.entries = []
        for label, value in zip(("Ліва межа", "Права межа", "Крок"), ("0", "6.28", "0.25")):
            ttk.Label(inputs, text=label).pack(side="left", padx=(0, 4))
            field = ttk.Entry(inputs, width=10)
            field.insert(0, value)
            field.pack(side="left", padx=(0, 12))
            self.entries.append(field)
        box = ttk.LabelFrame(root, text="Виведення")
        box.pack(fill="x", padx=12, pady=8)
        self.flags = []
        for label, checked in (("На екран", True), ("У масив", True), ("У файл", False), ("Похідна", False)):
            var = tk.BooleanVar(value=checked)
            self.flags.append(var)
            widget = ttk.Checkbutton(box, text=label, variable=var)
            widget.pack(side="left", padx=6)
            widget.bind("<Button-3>", lambda e: self.flag_menu.tk_popup(e.x_root, e.y_root))
        box.bind("<Button-3>", lambda e: self.flag_menu.tk_popup(e.x_root, e.y_root))
        ttk.Button(root, text="Протабулювати і побудувати графік", command=self.run).pack()
        ttk.Label(root, textvariable=self.summary, wraplength=640).pack(pady=5)
        area = ttk.Frame(root)
        area.pack(fill="both", expand=True, padx=12)
        self.output = tk.Text(area, height=10, wrap="none", font=("Consolas", 10))
        self.output.grid(row=0, column=0, sticky="nsew")
        sy = ttk.Scrollbar(area, command=self.output.yview)
        sx = ttk.Scrollbar(area, orient="horizontal", command=self.output.xview)
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        self.output.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        area.rowconfigure(0, weight=1)
        area.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(root, height=240, bg="white", highlightthickness=1)
        self.canvas.pack(fill="x", padx=12, pady=12)
        self.rows = []
        self.canvas.bind("<Configure>", lambda e: self.draw())
        menu = tk.Menu(root)
        calc = tk.Menu(menu, tearoff=False)
        calc.add_command(label="Протабулювати", command=self.run)
        calc.add_command(label="Очистити поле виведення", command=self.clear)
        calc.add_separator()
        calc.add_command(label="Вийти", command=root.destroy)
        menu.add_cascade(label="Обчислення", menu=calc)
        root.config(menu=menu)
        self.context = tk.Menu(root, tearoff=False)
        self.context.add_command(label="Очистити поле виведення", command=self.clear)
        self.context.add_command(label="Вийти", command=root.destroy)
        root.bind("<Button-3>", lambda e: self.context.tk_popup(e.x_root, e.y_root))
        self.flag_menu = tk.Menu(root, tearoff=False)
        for label, mode in (("Зняти всі прапорці", 0), ("Встановити всі прапорці", 1), ("Встановити інверсивно", 2)):
            self.flag_menu.add_command(label=label, command=lambda m=mode: self.set_flags(m))
        def flag_popup(e):
            self.flag_menu.tk_popup(e.x_root, e.y_root)
            return "break"
        for widget in [box, *box.winfo_children()]:
            widget.bind("<Button-3>", flag_popup)

    def set_flags(self, mode):
        for var in self.flags:
            var.set(not var.get() if mode == 2 else bool(mode))

    def clear(self):
        self.output.delete("1.0", "end")

    def run(self):
        try:
            args = [float(e.get().replace(",", ".")) for e in self.entries]
            rows = Tabulation.calculate(*args)
        except ValueError as exc:
            messagebox.showerror("Помилка", str(exc))
            return
        screen, to_array, to_file, derivative = [v.get() for v in self.flags]
        self.rows = rows
        ys = [y for _, y, _ in rows]
        self.values = ys.copy() if to_array else []
        self.summary.set(f"Точок: {len(rows)}. Мінімум: {min(ys):.6f}. Максимум: {max(ys):.6f}. "
                         f"0,5 < y < 1: {sum(0.5 < y < 1 for y in self.values) if to_array else 'масив вимкнено'}.")
        self.clear()
        if screen:
            head = "x           y" + ("          y'" if derivative else "")
            lines = [head] + [f"{x:10.5f}  {y:10.5f}" + (f"  {d:10.5f}" if derivative else "") for x,y,d in rows]
            self.output.insert("1.0", "\n".join(lines))
        self.draw()
        if to_file:
            path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
            if path:
                try:
                    with open(path, "w", encoding="utf-8-sig", newline="") as file:
                        writer = csv.writer(file, delimiter=";")
                        writer.writerow(["x", "y", "y'"] if derivative else ["x", "y"])
                        writer.writerows(rows if derivative else [r[:2] for r in rows])
                except OSError as exc:
                    messagebox.showerror("Не вдалося зберегти", str(exc))

    def draw(self):
        c = self.canvas
        c.delete("all")
        if not self.rows:
            return
        w, h = c.winfo_width(), c.winfo_height()
        left, right, top, bottom = 48, w - 17, 25, h - 34
        if right <= left or bottom <= top:
            return
        c.create_rectangle(left, top, right, bottom, outline="#8794a4")
        c.create_text(w / 2, 12, text="Графік y = sin(x) + 1")
        c.create_text(w / 2, h - 13, text="Аргумент x, радіани")
        a, b = self.rows[0][0], self.rows[-1][0]
        points = []
        for x, y, _ in self.rows:
            px = (left + right) / 2 if a == b else left + (x - a) / (b - a) * (right - left)
            points.extend([px, bottom - y / 2 * (bottom - top)])
        if len(points) > 2:
            c.create_line(*points, width=2, fill="#245c9e")
        else:
            px, py = points
            c.create_oval(px-2, py-2, px+2, py+2, fill="#245c9e")
        for y in (0, 1, 2):
            py = bottom - y / 2 * (bottom - top)
            c.create_text(left - 9, py, text=str(y), anchor="e")

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        r = Tabulation.calculate(0, 2 * math.pi, math.pi / 2)
        assert len(r) == 5
        assert all(abs(row[1] - y) < 1e-10 for row, y in zip(r, [1, 2, 1, 0, 1]))
        assert all(abs(row[2] - d) < 1e-10 for row, d in zip(r, [1, 0, -1, 0, 1]))
        assert len(Tabulation.calculate(2, 2, 0.1)) == 1
        try:
            Tabulation.calculate(0, 1, 0)
        except ValueError:
            pass
        else:
            raise AssertionError("Zero step accepted")
        print("4 checks passed: values, derivatives, one point, zero step.")
    else:
        root = tk.Tk()
        App(root)
        root.mainloop()

