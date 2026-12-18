import ast
import math
from abc import ABC, abstractmethod

class Expression(ABC):
    @abstractmethod
    def value(self, variables): pass
    @abstractmethod
    def derivative(self, name): pass

class Number(Expression):
    def __init__(self, n): self.n = n
    def value(self, variables): return self.n
    def derivative(self, name): return Number(0)
    def __str__(self): return str(self.n)

class Variable(Expression):
    def __init__(self, name): self.name = name
    def value(self, variables): return variables[self.name]
    def derivative(self, name): return Number(int(self.name == name))
    def __str__(self): return self.name

def zero(x): return isinstance(x, Number) and x.n == 0
def one(x): return isinstance(x, Number) and x.n == 1

def binary(op, l, r):
    if op == "+" and zero(l): return r
    if op in "+-" and zero(r): return l
    if op == "*" and (zero(l) or zero(r)): return Number(0)
    if op == "*" and one(l): return r
    if op == "*" and one(r): return l
    if op == "/" and one(r): return l
    if op == "^" and one(r): return l
    if isinstance(l, Number) and isinstance(r, Number):
        return Number(Binary(op, l, r).value({}))
    return Binary(op, l, r)

class Binary(Expression):
    def __init__(self, op, left, right):
        self.op, self.left, self.right = op, left, right
    def value(self, variables):
        a, b = self.left.value(variables), self.right.value(variables)
        if self.op == "+": return a + b
        if self.op == "-": return a - b
        if self.op == "*": return a * b
        if self.op == "/": return a / b
        return math.pow(a, b)
    def derivative(self, name):
        l, r = self.left, self.right
        dl, dr = l.derivative(name), r.derivative(name)
        op = self.op
        if op in "+-": return binary(op, dl, dr)
        if op == "*": return binary("+", binary("*", dl, r), binary("*", l, dr))
        if op == "/":
            return binary("/", binary("-", binary("*", dl, r), binary("*", l, dr)), binary("^", r, Number(2)))
        if isinstance(r, Number):
            if r.n == 0 or zero(dl): return Number(0)
            if r.n == 1: return dl
            return binary("*", binary("*", r, binary("^", l, Number(r.n - 1))), dl)
        return binary("*", self, binary("+", binary("*", dr, Log(l)), binary("/", binary("*", r, dl), l)))
    def __str__(self): return f"({self.left} {self.op} {self.right})"

class Function(Expression):
    def __init__(self, arg): self.arg = arg
    def __str__(self): return f"{self.name}({self.arg})"

class Sin(Function):
    name = "sin"
    def value(self, variables): return math.sin(self.arg.value(variables))
    def derivative(self, name): return binary("*", Cos(self.arg), self.arg.derivative(name))

class Cos(Function):
    name = "cos"
    def value(self, variables): return math.cos(self.arg.value(variables))
    def derivative(self, name):
        return binary("*", binary("*", Number(-1), Sin(self.arg)), self.arg.derivative(name))

class Log(Function):
    name = "ln"
    def value(self, variables): return math.log(self.arg.value(variables))
    def derivative(self, name): return binary("/", self.arg.derivative(name), self.arg)

def parse(source):
    if len(source) > 250: raise ValueError("Вираз задовгий.")
    root = ast.parse(source.strip().replace("^", "**"), mode="eval")
    ops = {ast.Add:"+", ast.Sub:"-", ast.Mult:"*", ast.Div:"/", ast.Pow:"^"}
    funcs = {"sin":Sin, "cos":Cos, "ln":Log}
    def build(n):
        if isinstance(n, ast.Constant) and type(n.value) in (float, int): return Number(n.value)
        if isinstance(n, ast.Name):
            if n.id in ("x", "y"): return Variable(n.id)
            if n.id == "pi": return Number(math.pi)
        if isinstance(n, ast.BinOp) and type(n.op) in ops:
            return Binary(ops[type(n.op)], build(n.left), build(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
            val = build(n.operand)
            return val if isinstance(n.op, ast.UAdd) else Binary("*", Number(-1), val)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in funcs and len(n.args) == 1 and not n.keywords:
            return funcs[n.func.id](build(n.args[0]))
        raise ValueError("Допустимі числа, x, y, pi, +, -, *, /, ^, sin, cos і ln.")
    return build(root.body)

def values(x_text, y_text, f_text):
    x = parse(x_text).value({})
    y = parse(y_text).value({"x":x})
    tree = parse(f_text)
    return x, y, tree, {"x":x, "y":y}

import sys
import tkinter as tk
from tkinter import ttk, messagebox

LAB = 11

class App:
    def __init__(self, root):
        root.title(f"Практичне заняття №{LAB}: інтерпретатор виразів")
        root.geometry("720x530")
        fields = ttk.Frame(root, padding=12)
        fields.pack(fill="x")
        self.items = []
        defs = ("2+1", "4", "x^3 + sin(x)" if LAB == 11 else "x*y+2")
        for i, (label, default) in enumerate(zip(("x =", "y =", "f(x, y) ="), defs)):
            ttk.Label(fields, text=label).grid(row=i, column=0, sticky="e", padx=4, pady=3)
            entry = ttk.Entry(fields)
            entry.insert(0, default)
            entry.grid(row=i, column=1, sticky="ew", padx=4)
            self.items.append(entry)
        fields.columnconfigure(1, weight=1)
        ttk.Label(fields, text="Десяткові знаки:").grid(row=3, column=0)
        self.prec = ttk.Combobox(fields, values=tuple(range(9)), state="readonly", width=5)
        self.prec.set("2")
        self.prec.grid(row=3, column=1, sticky="w", padx=4, pady=4)
        self.prec.bind("<<ComboboxSelected>>", lambda _: self.run())
        self.order = ttk.Spinbox(fields, from_=1, to=8, width=6)
        self.order.set(3)
        if LAB == 11:
            ttk.Label(fields, text="Порядок похідної:").grid(row=4, column=0)
            self.order.grid(row=4, column=1, sticky="w", padx=4)
        bar = ttk.Frame(root)
        bar.pack()
        ttk.Button(bar, text="Обчислити", command=self.run).pack(side="left", padx=4)
        ttk.Button(bar, text="Дерево 3 × 4 + 2", command=self.example).pack(side="left", padx=4)
        self.text = tk.Text(root, wrap="word", height=14)
        self.text.pack(fill="both", expand=True, padx=12, pady=12)
    def show(self, s):
        self.text.delete("1.0", "end")
        self.text.insert("1.0", s)
    def example(self):
        p, m = Binary("*", Number(3), Number(4)), Number(2)
        a = Binary("+", p, m)
        self.show(f"Ліва гілка: {p} = {p.value({})}\nПрава гілка: {m} = {m.value({})}\nКорінь: {a} = {a.value({})}")
    def run(self):
        try:
            x, y, tree, env = values(*(e.get() for e in self.items))
            p = int(self.prec.get())
            out = [f"x = {x:.{p}f}", f"y = {y:.{p}f}", f"f = {tree.value(env):.{p}f}", f"Дерево: {tree}"]
            if LAB == 11:
                n = int(self.order.get())
                if not 1 <= n <= 8: raise ValueError("Порядок похідної: від 1 до 8.")
                for order in range(1, n + 1):
                    tree = tree.derivative("x")
                    out.append(f"Похідна {order}: {tree} = {tree.value(env):.{p}f}")
            self.show("\n".join(out))
        except (ValueError, ArithmeticError, KeyError, SyntaxError, RecursionError) as error:
            messagebox.showerror("Некоректні дані", str(error))

def self_test():
    x, y, expr, env = values("2+1", "4", "x*y+2")
    assert (x, y, expr.value(env)) == (3, 4, 14)
    assert parse("3*4+2").value({}) == 14
    assert parse("2^3^2").value({}) == 512
    for bad in ["abs(1)", "[1]", "z"]:
        try: parse(bad)
        except ValueError: pass
        else: raise AssertionError(bad)
    if LAB == 11:
        expr = parse("x^3 + sin(x)")
        for want in [1, 0, 5]:
            expr = expr.derivative("x")
            assert abs(expr.value({"x":0}) - want) < 1e-9
        expr = parse("cos(2*x)")
        assert abs(expr.derivative("x").derivative("x").value({"x":0})+4) < 1e-9
    print(f"Practical {LAB}: checks passed.")

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        root = tk.Tk()
        App(root)
        root.mainloop()

