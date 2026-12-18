import colorsys
import math
import random
import sys
import tkinter as tk
from tkinter import ttk

def astroid(cx, cy, size, count=361):
    return [(cx + size * math.cos(t)**3, cy - size * math.sin(t)**3)
            for t in (math.tau * i / (count - 1) for i in range(count))]

class Graphics:
    def __init__(self, root):
        self.root = root
        root.title("Практичне заняття №12. Базова графіка")
        root.geometry("920x600")
        self.tabs = ttk.Notebook(root)
        self.tabs.pack(fill="both", expand=True)
        self.canvases, self.bars = [], []
        for label in ("Піксель і перо", "Фігури", "Стилі ліній", "Синусоїди", "Мультиплікація", "Перо і пензель"):
            page = ttk.Frame(self.tabs)
            self.tabs.add(page, text=label)
            bar = ttk.Frame(page, padding=5)
            bar.pack(fill="x")
            c = tk.Canvas(page, width=880, height=475, bg="white")
            c.pack(fill="both", expand=True, padx=5, pady=5)
            self.bars.append(bar)
            self.canvases.append(c)
        self.mode = tk.StringVar(value="Точки")
        for label, f in (("Піксель", lambda:self.curve(False)), ("Перо", lambda:self.curve(True)), ("Очистити", self.clear_mouse)):
            ttk.Button(self.bars[0], text=label, command=f).pack(side="left")
        for m in ("Точки","Відрізки"):
            ttk.Radiobutton(self.bars[0], text=m, value=m, variable=self.mode, command=self.reset_mouse).pack(side="left")
        self.last = None
        self.canvases[0].bind("<Button-1>", self.mouse)
        self.pos, self.direction, self.phase, self.timer = 70, 1, 0, None
        ttk.Button(self.bars[4], text="Пуск / Стоп", command=self.toggle).pack(side="left")
        self.shape = self.combo(5, "Дія", ["Прямокутник","Еліпс","Текст","Заливка"])
        self.fill = self.combo(5, "Пензель", ["Суцільний","Хрест","Діагональний","Вертикальний"])
        self.pen = self.combo(5, "Перо", ["Копіювати","XOR","NOT XOR"])
        self.paint_items = {}
        ttk.Button(self.bars[5], text="Очистити", command=self.clear_paint).pack(side="left", padx=6)
        self.canvases[5].bind("<Button-1>", self.paint)
        for idx, fn in [(1,self.figures), (2,self.lines), (3,self.waves), (4,self.person)]:
            self.canvases[idx].bind("<Configure>", lambda _, f=fn:f())
        root.protocol("WM_DELETE_WINDOW", self.quit)

    def combo(self, i, label, options):
        ttk.Label(self.bars[i], text=label).pack(side="left", padx=(6,2))
        c = ttk.Combobox(self.bars[i], values=options, width=15, state="readonly")
        c.current(0)
        c.pack(side="left")
        return c

    def reset_mouse(self): self.last = None
    def clear_mouse(self):
        self.canvases[0].delete("all")
        self.reset_mouse()

    def curve(self, pen):
        c = self.canvases[0]
        cx, cy = c.winfo_width()/2, c.winfo_height()/2
        pts = astroid(cx, cy, 150 if pen else 100)
        c.delete("pen" if pen else "pixels")
        if pen:
            c.create_line(*sum((list(p) for p in pts), []), width=2, fill="#234d87", tags="pen")
        else:
            for x,y in pts:
                c.create_rectangle(x,y,x+1,y+1, fill="#b22335", outline="", tags="pixels")

    def mouse(self, e):
        c = self.canvases[0]
        if self.mode.get() == "Відрізки" and self.last:
            c.create_line(*self.last, e.x, e.y, fill="#202020", width=2)
        else:
            c.create_oval(e.x-2,e.y-2,e.x+2,e.y+2,fill="#202020")
        self.last = (e.x,e.y)

    def figures(self):
        c = self.canvases[1]
        c.delete("all")
        c.create_line(35,60,215,60,width=3)
        c.create_rectangle(35,100,215,215,fill="#dbeafe",outline="#1d4ed8",width=2)
        c.create_oval(260,100,440,215,fill="#dcfce7",outline="#15803d",width=2)
        c.create_polygon(515,215,590,95,665,215,fill="#fee2e2",outline="#b91c1c",width=2)
        c.create_arc(35,250,215,385,start=10,extent=140,style="arc",width=3)
        c.create_arc(260,250,440,385,start=30,extent=100,fill="#fef3c7",width=2)
        coords = [510,270,530,250,650,250,670,270,670,365,650,385,530,385,510,365]
        c.create_polygon(*coords,smooth=True,fill="#ede9fe",outline="#6d28d9",width=3)
        for x,y,t in [(125,240,"Прямокутник"),(350,240,"Еліпс"),(590,240,"Багатокутник"),(125,410,"Дуга"),(350,410,"Сектор"),(590,410,"Округлений прямокутник")]:
            c.create_text(x,y,text=t)

    def lines(self):
        c = self.canvases[2]
        c.delete("all")
        styles = [("Суцільна",None),("Штрихова",(12,5)),("Пунктирна",(2,5)),
                  ("Штрих-пунктирна",(12,4,2,4)),("Подвійна точка",(12,4,2,4,2,4)),
                  ("Довгий штрих",(24,8)),("Короткий штрих",(5,4))]
        for i,(name,dash) in enumerate(styles):
            y=36+52*i
            c.create_text(15,y,text=name,anchor="w")
            c.create_line(182,y,max(320,c.winfo_width()-32),y,fill="#244f83",width=2+i%3,dash=dash)

    def waves(self):
        c = self.canvases[3]
        c.delete("all")
        w,h=c.winfo_width(),c.winfo_height()
        if w<100 or h<100: return
        for i,scale in enumerate((1,2)):
            left=i*w/2+28
            right=(i+1)*w/2-15
            mid=h/2
            c.create_line(left,mid,right,mid,arrow="last")
            c.create_line(left,h-35,left,35,arrow="last")
            pts=[]
            for j in range(361):
                t=4*math.pi*j/360
                pts.extend([left+(right-left)*j/360,mid-0.30*h*math.sin(scale*t)])
            c.create_line(*pts,fill=("#1d4ed8","#b91c1c")[i],width=2)
            c.create_text((left+right)/2,18,text=f"y = sin({'' if scale==1 else '2'}x)")
    def person(self):
        c=self.canvases[4]
        c.delete("all")
        y=max(155,c.winfo_height()-45)
        x=self.pos
        c.create_line(0,y,c.winfo_width(),y,fill="#344d39",width=3)
        c.create_oval(x-14,y-115,x+14,y-87,outline="#222",width=3)
        c.create_line(x,y-87,x,y-39,width=3)
        offset=16 if self.phase else -16
        for d in (-1,1):
            c.create_line(x,y-77,x+d*24,y-62+d*offset/2,width=3)
            c.create_line(x,y-39,x+d*12,y-17,x+d*23,y-4+d*offset/3,width=3)
    def tick(self):
        end=max(80,self.canvases[4].winfo_width()-35)
        self.pos+=self.direction*14
        if self.pos>=end or self.pos<=35:
            self.direction*=-1
            self.pos=min(end,max(35,self.pos))
        self.phase=1-self.phase
        self.person()
        self.timer=self.root.after(145,self.tick)
    def toggle(self):
        if self.timer is None: self.tick()
        else:
            self.root.after_cancel(self.timer)
            self.timer=None

    def clear_paint(self):
        c=self.canvases[5]
        c.delete("all")
        c.configure(bg="white")
        self.paint_items.clear()

    def paint(self,e):
        c=self.canvases[5]
        action=self.shape.current()
        x,y=e.x,e.y
        if action==3:
            ids=c.find_overlapping(x,y,x,y)
            if ids and c.type(ids[-1]) in ("oval","rectangle"):
                c.itemconfigure(ids[-1],fill="#ffc6b8")
            else: c.configure(bg="#ffded7" if c["bg"]=="white" else "white")
            return
        key=(action,x//24,y//24)
        selected=self.pen.current()
        if selected and key in self.paint_items:
            c.delete(self.paint_items.pop(key))
            return
        a,b=random.randint(30,95),random.randint(25,85)
        rgb=colorsys.hsv_to_rgb(random.random(),.36,.88)
        color="#%02x%02x%02x"%tuple(int(v*255) for v in rgb)
        if selected==2: color="#%02x%02x%02x"%tuple(255-int(v*255) for v in rgb)
        stipple=("", "gray25","gray50","gray75")[self.fill.current()]
        if action==2:
            item=c.create_text(x,y,text="Базова графіка",anchor="nw",fill="#264d75")
        else:
            draw=c.create_rectangle if action==0 else c.create_oval
            item=draw(x,y,x+a,y+b,fill=color,stipple=stipple,outline="#24384a",width=2)
        if selected:self.paint_items[key]=item

    def quit(self):
        if self.timer is not None:self.root.after_cancel(self.timer)
        self.root.destroy()

if __name__=="__main__":
    root=tk.Tk()
    app=Graphics(root)
    if "--self-test" in sys.argv:
        root.update_idletasks()
        assert len(app.tabs.tabs())==6
        assert math.dist(astroid(0,0,10)[0],astroid(0,0,10)[-1])<1e-9
        app.curve(False)
        app.curve(True)
        assert app.canvases[0].find_withtag("pen") and len(app.canvases[0].find_withtag("pixels"))==361
        app.toggle()
        assert app.timer is not None and app.pos!=70
        app.toggle()
        assert app.timer is None
        print("Six tabs, astroid, pixel and pen drawing, animation start/stop: passed.")
        app.quit()
    else: root.mainloop()

