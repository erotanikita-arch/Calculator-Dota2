"""Калькулятор в стиле Dota 2. Запуск: python calculator.py"""
import ast
import math
import operator
import re
import tkinter as tk
from pathlib import Path

WIDTH, HEIGHT = 400, 600

# Цвета: пепел, кровь и золото
STONE = (18, 12, 12)
BLOOD = (112, 20, 12)
EMBER = (214, 72, 14)
GOLD = "#c9a24e"
GOLD_LIGHT = "#ffd97a"
TEXT = "#f7e7c4"
ERROR = "#ff6a3d"
FONT = "Georgia"

# Картинка фона должна лежать рядом со скриптом
BG_IMAGE = Path(__file__).with_name("background.png")

OPERATIONS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


def calculate(expression):
    """Безопасный подсчёт без eval()."""
    # 25% превращается в (25/100)
    expression = re.sub(r"((?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?)%", r"(\1/100)", expression)

    def walk(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATIONS:
            return OPERATIONS[type(node.op)](walk(node.left), walk(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -walk(node.operand)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.UAdd):
            return walk(node.operand)
        raise ValueError("Недопустимое выражение")

    result = walk(ast.parse(expression, mode="eval").body)
    if not math.isfinite(result):
        raise OverflowError
    return f"{result + 0.0:.12g}"


def pretty(text):
    return text.replace("*", "×").replace("/", "÷").replace("-", "−")


class Calculator:
    def __init__(self, root):
        self.expr = ""
        self.done = False  # только что нажали "="
        self.buttons = []  # (x1, y1, x2, y2, клавиша, рамка)
        self.hovered = None

        root.title("Калькулятор Dota 2")
        root.resizable(False, False)
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT,
                                highlightthickness=0, bg="#120c0c")
        self.canvas.pack()

        if BG_IMAGE.exists():
            self.image = tk.PhotoImage(file=str(BG_IMAGE))
        else:
            self.image = tk.PhotoImage(width=WIDTH, height=HEIGHT)
            self.image.put("#%02x%02x%02x" % STONE, to=(0, 0, WIDTH, HEIGHT))
        self.canvas.create_image(0, 0, image=self.image, anchor="nw")

        self.draw_display()
        self.draw_buttons()
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<Motion>", self.on_motion)
        self.canvas.bind("<Leave>", self.on_motion)
        root.bind("<Key>", self.on_key)

    # ---------- Оформление ----------
    def shade(self, x1, y1, x2, y2, color, alpha):
        """Полупрозрачная плашка: смешивает цвет с пикселями фона."""
        x2 = min(x2, self.image.width())
        y2 = min(y2, self.image.height())
        for y in range(y1, y2):
            row = []
            for x in range(x1, x2):
                pixel = self.image.get(x, y)
                row.append("#%02x%02x%02x" % tuple(
                    int(p * (1 - alpha) + c * alpha) for p, c in zip(pixel, color)))
            self.image.put("{" + " ".join(row) + "}", to=(x1, y))

    def draw_display(self):
        self.shade(14, 14, WIDTH - 14, 106, STONE, 0.72)
        self.canvas.create_rectangle(14, 14, WIDTH - 14, 106, outline=GOLD, width=2)
        self.canvas.create_rectangle(19, 19, WIDTH - 19, 101, outline="#6b1a10")
        self.history = self.canvas.create_text(
            WIDTH - 30, 38, anchor="e", fill=GOLD, font=(FONT, 11))
        self.display = self.canvas.create_text(
            WIDTH - 30, 74, anchor="e", fill=TEXT, text="0", font=(FONT, 32, "bold"))

    def draw_buttons(self):
        rows = [
            ["C", "⌫", "%", "÷"],
            ["7", "8", "9", "×"],
            ["4", "5", "6", "−"],
            ["1", "2", "3", "+"],
            ["0", ".", "(", ")"],
            ["="],
        ]
        gap, height, top = 6, 48, 270  # выше кнопок видно лицо персонажа
        for row_number, row in enumerate(rows):
            width = (WIDTH - 28 - gap * (len(row) - 1)) // len(row)
            y = top + row_number * (height + gap)
            for column, label in enumerate(row):
                x = 14 + column * (width + gap)
                self.make_button(x, y, width, height, label)

    def make_button(self, x, y, w, h, label):
        if label == "=":
            color, alpha = EMBER, 0.75
        elif label in ("C", "⌫", "÷", "×", "−", "+", "%"):
            color, alpha = BLOOD, 0.68
        else:
            color, alpha = STONE, 0.58

        self.shade(x, y, x + w, y + h, color, alpha)
        frame = self.canvas.create_rectangle(x, y, x + w, y + h, outline=GOLD)
        cx, cy = x + w / 2, y + h / 2
        self.canvas.create_text(cx + 2, cy + 2, text=label, fill="black",
                                font=(FONT, 19, "bold"))
        self.canvas.create_text(cx, cy, text=label, fill=TEXT, font=(FONT, 19, "bold"))

        key = {"÷": "/", "×": "*", "−": "-"}.get(label, label)
        self.buttons.append((x, y, x + w, y + h, key, frame))

    def button_at(self, x, y):
        for button in self.buttons:
            if button[0] <= x <= button[2] and button[1] <= y <= button[3]:
                return button
        return None

    def on_click(self, event):
        button = self.button_at(event.x, event.y)
        if button:
            self.press(button[4])

    def on_motion(self, event):
        button = self.button_at(event.x, event.y)
        if button == self.hovered:
            return
        if self.hovered:
            self.canvas.itemconfig(self.hovered[5], outline=GOLD, width=1)
        if button:
            self.canvas.itemconfig(button[5], outline=GOLD_LIGHT, width=3)
        self.canvas.config(cursor="hand2" if button else "")
        self.hovered = button

    # ---------- Логика ----------
    def press(self, key):
        message = None
        if self.done:
            # после "=" цифра начинает новый пример, а знак продолжает старый
            if key in "0123456789.(":
                self.expr = ""
            self.done = False
            self.canvas.itemconfig(self.history, text="")

        if key == "C":
            self.expr = ""
            self.canvas.itemconfig(self.history, text="")
        elif key == "⌫":
            self.expr = self.expr[:-1]
        elif key == "=":
            if self.expr:
                try:
                    result = calculate(self.expr)
                    self.canvas.itemconfig(self.history, text=pretty(self.expr)[-32:] + " =")
                    self.expr, self.done = result, True
                except ZeroDivisionError:
                    message = "На ноль делить нельзя"
                except OverflowError:
                    message = "Слишком большое число"
                except (SyntaxError, ValueError, RecursionError):
                    message = "Проверьте пример"
        elif len(self.expr) < 100:
            self.add(key)

        self.refresh(message)

    def add(self, key):
        number = re.search(r"[\d.]*$", self.expr).group()
        if key.isdigit():
            if number == "0":
                self.expr = self.expr[:-1]
            self.expr += key
        elif key == ".":
            if "." not in number:
                self.expr += "." if number else "0."
        elif key in "+-*/":
            if key == "-" and (not self.expr or self.expr[-1] in "*/("):
                self.expr += key
            else:
                base = self.expr.rstrip("+-*/")
                if base and base[-1] != "(":
                    self.expr = base + key
        else:  # скобки и процент
            self.expr += key

    def refresh(self, message=None):
        text = message or pretty(self.expr) or "0"
        if len(text) > 18:
            size = 16
        elif len(text) > 11:
            size = 22
        else:
            size = 32
        if len(text) > 24:
            text = "…" + text[-23:]
        self.canvas.itemconfig(self.display, text=text, font=(FONT, size, "bold"),
                               fill=ERROR if message else TEXT)

    def on_key(self, event):
        if event.keysym in ("Return", "KP_Enter"):
            self.press("=")
        elif event.keysym == "BackSpace":
            self.press("⌫")
        elif event.keysym in ("Escape", "Delete"):
            self.press("C")
        elif event.char and event.char in "0123456789.,+-*/()%=":
            self.press("." if event.char == "," else event.char)


if __name__ == "__main__":
    window = tk.Tk()
    Calculator(window)
    window.mainloop()
