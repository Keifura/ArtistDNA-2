import sys
sys.path.append(r"D:\python_libs")

import math
import colorsys

import pyperclip
import tkinter as tk
from tkinter import filedialog
import numpy as np
from sklearn.cluster import KMeans
from PIL import Image, ImageTk, ImageDraw, ImageOps
from scipy import ndimage



#  ДИЗАЙН-СИСТЕМА


BG          = "#0f0f14"   # основной фон
SURFACE     = "#181820"   # карточки
SURFACE_2   = "#22222d"   # кнопки / поля
SURFACE_3   = "#2c2c3a"   # hover / границы
BORDER      = "#2a2a36"

TEXT        = "#f2f2f7"
TEXT_MUTED  = "#8a8a99"

ACCENT      = "#ff8c42"   # оранжевый акцент
ACCENT_H    = "#ffa563"
ACCENT_D    = "#e0742c"

DANGER      = "#ff5c5c"
SUCCESS     = "#7bd88f"

FONT_TITLE  = ("Segoe UI", 44, "bold")
FONT_SUB    = ("Segoe UI", 12)
FONT_BTN    = ("Segoe UI", 10, "bold")
FONT_LABEL  = ("Segoe UI", 10)
FONT_MONO   = ("Consolas", 10)


#  КАСТОМНЫЕ ВИДЖЕТЫ


class ModernButton(tk.Button):
    """Плоская кнопка с hover-эффектом."""
    def __init__(self, parent, text, command=None,
                 accent=False, danger=False, **kwargs):
        if accent:
            bg, hover, fg = ACCENT, ACCENT_H, "#1a1a1a"
        elif danger:
            bg, hover, fg = "#3a2020", "#4d2828", DANGER
        else:
            bg, hover, fg = SURFACE_2, SURFACE_3, TEXT

        super().__init__(
            parent, text=text, command=command,
            font=FONT_BTN, bg=bg, fg=fg,
            activebackground=hover, activeforeground=fg,
            relief="flat", bd=0, highlightthickness=0,
            padx=18, pady=9, cursor="hand2",
            **kwargs
        )
        self._bg, self._hover, self._fg = bg, hover, fg
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _on_enter(self, _):
        self.config(bg=self._hover)

    def _on_leave(self, _):
        self.config(bg=self._bg)


class Card(tk.Frame):
    """Карточка с тонкой границей."""
    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg=SURFACE, highlightthickness=1,
                         highlightbackground=BORDER, **kwargs)

#  ОКОННЫЙ КАРКАС


root = tk.Tk()
root.title("ArtistDNA")
root.geometry("980x760")
root.minsize(900, 700)
root.configure(bg=BG)

palette_size = tk.IntVar(value=5)

colors = []
color_weights = []
bg_img = None
bw_img = None
colorized_img = None

bg_tk = None
bw_tk = None
colorized_tk = None
emotion_win = None
buttons_added = False


# ---------------- Header ----------------

header = tk.Frame(root, bg=BG)
header.pack(fill="x", padx=32, pady=(24, 8))

title = tk.Label(header, text="ArtistDNA", font=FONT_TITLE,
                 fg=TEXT, bg=BG)
title.pack(anchor="w")

subtitle = tk.Label(header, text="Палитра  ·  раскраска  ·  эмоциональный анализ",
                    font=FONT_SUB, fg=TEXT_MUTED, bg=BG)
subtitle.pack(anchor="w", pady=(2, 0))

# разделитель
tk.Frame(root, bg=BORDER, height=1).pack(fill="x", padx=32, pady=(16, 0))


# ---------------- Top controls ----------------

top_controls = tk.Frame(root, bg=BG)
top_controls.pack(fill="x", padx=32, pady=18)

slider_frame = tk.Frame(top_controls, bg=BG)
slider_frame.pack(side="right")

tk.Label(slider_frame, text="Цветов:", fg=TEXT_MUTED, bg=BG,
         font=FONT_LABEL).pack(side="left", padx=(0, 8))

color_slider = tk.Scale(
    slider_frame, from_=2, to=12, orient="horizontal",
    variable=palette_size, showvalue=True,
    bg=BG, fg=ACCENT, troughcolor=SURFACE_2,
    activebackground=ACCENT, highlightthickness=0, bd=0,
    sliderrelief="flat", length=180,
    font=FONT_LABEL, sliderlength=16, width=10
)
color_slider.pack(side="left")

btn_load = ModernButton(top_controls, "  Загрузить изображение",
                        command=lambda: load_image(), accent=True)
btn_load.pack(side="left")


# ---------------- Canvas card ----------------

canvas_card = Card(root)
canvas_card.pack(fill="both", expand=True, padx=32, pady=(0, 16))

canvas = tk.Canvas(canvas_card, bg=SURFACE, width=900, height=420,
                   highlightthickness=0)
canvas.pack(fill="both", expand=True, padx=2, pady=2)


# ---------------- Bottom controls ----------------

controls  = tk.Frame(root, bg=BG)
controls.pack(pady=(0, 6))

controls2 = tk.Frame(root, bg=BG)
controls2.pack(pady=(0, 16))


# ---------------- Status bar ----------------

status_frame = tk.Frame(root, bg=BG)
status_frame.pack(fill="x", padx=32, pady=(0, 16))

status_dot = tk.Label(status_frame, text="●", fg=SUCCESS, bg=BG,
                      font=("Segoe UI", 10))
status_dot.pack(side="left", padx=(0, 8))

status_label = tk.Label(status_frame, text="Готов к работе",
                        fg=TEXT_MUTED, bg=BG, font=FONT_LABEL)
status_label.pack(side="left")


def set_status(text, color=TEXT_MUTED):
    status_label.config(text=text, fg=color)


# =========================================================
#  БАЗОВЫЕ ФУНКЦИИ
# =========================================================

def _open_image(path, mode):
    """Открывает файл, учитывает EXIF-поворот и возвращает копию в нужном режиме."""
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im)
        return im.convert(mode)


LOAD_ERRORS = (OSError, ValueError, Image.DecompressionBombError)


def load_image():
    global bg_img, colorized_img

    file_path = filedialog.askopenfilename(
        filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.webp")]
    )
    if not file_path:
        return

    try:
        new_img = _open_image(file_path, "RGB")
    except LOAD_ERRORS as error:
        set_status(f"Ошибка загрузки: {error}", DANGER)
        return

    bg_img = new_img
    colorized_img = None          # старый результат относился к другому изображению
    extract_colors(bg_img)
    draw_images()
    refresh_emotion_window()

    # компактный заголовок после загрузки
    title.config(font=("Segoe UI", 22, "bold"))
    subtitle.config(text="Изображение загружено — работаем с палитрой",
                    fg=TEXT_MUTED)

    # прячем только стартовую кнопку: ползунок количества цветов остаётся
    btn_load.pack_forget()

    add_buttons()
    set_status("Палитра извлечена", SUCCESS)


def load_bw_image():
    global bw_img, colorized_img

    file_path = filedialog.askopenfilename(
        filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.webp")]
    )
    if not file_path:
        return

    try:
        new_img = _open_image(file_path, "L")
    except LOAD_ERRORS as error:
        set_status(f"Ошибка загрузки: {error}", DANGER)
        return

    bw_img = new_img
    colorized_img = None          # результат был построен по другому Ч/Б снимку
    set_status("Ч/Б изображение загружено", SUCCESS)
    draw_images()


def extract_colors(image):
    global colors, color_weights

    num_colors = palette_size.get()

    img_small = image.resize((150, 150))
    arr = np.array(img_small).reshape(-1, 3)

    kmeans = KMeans(n_clusters=num_colors, random_state=42, n_init=10).fit(arr)
    centers = np.clip(np.rint(kmeans.cluster_centers_), 0, 255).astype(int)

    counts = np.bincount(kmeans.labels_, minlength=num_colors).astype(float)
    weights = counts / max(counts.sum(), 1.0)

    order = np.argsort([0.299 * r + 0.587 * g + 0.114 * b for r, g, b in centers])
    centers = centers[order]
    weights = weights[order]

    colors = [f'#{r:02x}{g:02x}{b:02x}' for r, g, b in centers]
    color_weights = [float(w) for w in weights]

    draw_palette()


def adaptive_colorize(bw_img, palette):
    """Раскрашивает Ч/Б изображение: яркость пикселя плавно переводится в цвет
    палитры (палитра отсортирована от тёмного к светлому).
    palette — список (R, G, B) в диапазоне 0..255."""
    pal = np.asarray(palette, dtype=np.float32)
    n_colors = len(pal)
    if n_colors == 0:
        raise ValueError("Палитра пуста")

    gray = np.asarray(bw_img.convert("L"), dtype=np.float32) / 255.0

    if n_colors == 1:
        colored = np.empty(gray.shape + (3,), dtype=np.float32)
        colored[:] = pal[0]
    else:
        # линейная интерполяция между двумя соседними цветами палитры
        pos = gray * (n_colors - 1)
        idx = np.minimum(pos.astype(np.int32), n_colors - 2)
        frac = (pos - idx)[..., np.newaxis]
        colored = pal[idx] * (1.0 - frac) + pal[idx + 1] * frac

    details = gray - ndimage.gaussian_filter(gray, sigma=1)
    colored += details[..., np.newaxis] * 40.0
    np.clip(colored, 0, 255, out=colored)

    return Image.fromarray(np.rint(colored).astype(np.uint8))


def colorize_image():
    global colorized_img

    if bg_img is None or bw_img is None:
        set_status("Загрузите оба изображения", DANGER)
        return

    # используем ту же палитру, что показана на экране
    palette = [tuple(round(v * 255) for v in hex_to_rgb01(c)) for c in colors]

    try:
        colorized_img = adaptive_colorize(bw_img, palette)
    except (MemoryError, ValueError) as error:
        set_status(f"Ошибка раскраски: {error}", DANGER)
        return

    draw_images()
    set_status("Раскраска выполнена", SUCCESS)


# =========================================================
#  ОТРИСОВКА
# =========================================================

def draw_images():
    canvas.delete("img")

    y = 24

    if bw_img:
        img = bw_img.copy()
        img.thumbnail((300, 200))

        global bw_tk
        bw_tk = ImageTk.PhotoImage(img)

        canvas.create_text(50, y - 10, anchor="nw", text="Ч/Б",
                           fill=TEXT_MUTED, font=FONT_LABEL, tags="img")

        canvas.create_image(50, y + 8, anchor="nw",
                            image=bw_tk, tags="img")
        y += 220

    if colorized_img:
        img = colorized_img.copy()
        img.thumbnail((300, 200))

        global colorized_tk
        colorized_tk = ImageTk.PhotoImage(img)

        canvas.create_text(50, y - 10, anchor="nw", text="Результат",
                           fill=TEXT_MUTED, font=FONT_LABEL, tags="img")

        canvas.create_image(50, y + 8, anchor="nw",
                            image=colorized_tk, tags="img")


def draw_palette():
    canvas.delete("palette")

    if not colors:
        return

    start_x = 420
    start_y = 30

    box_w = 90
    box_h = 42
    row_gap = 54
    col_gap = 180
    max_rows = 6

    # заголовок
    canvas.create_text(start_x, start_y - 4, anchor="nw",
                       text="ПАЛИТРА", fill=TEXT_MUTED,
                       font=("Segoe UI", 9, "bold"), tags="palette")

    for i, c in enumerate(colors):
        col = i // max_rows
        row = i % max_rows

        x = start_x + col * col_gap
        y = start_y + 22 + row * row_gap

        # цветной прямоугольник
        rect = canvas.create_rectangle(x, y, x + box_w, y + box_h,
                                       fill=c, outline=BORDER,
                                       width=1, tags="palette")

        # hex-подпись
        text = canvas.create_text(x + box_w + 12, y + box_h // 2,
                                  anchor="w",
                                  text=c.upper(),
                                  fill=TEXT,
                                  font=("Consolas", 10),
                                  tags="palette")

        # доля
        w = color_weights[i] if i < len(color_weights) else 0
        canvas.create_text(x + box_w + 12, y + box_h // 2 + 16,
                           anchor="w",
                           text=f"{int(round(w*100))}%",
                           fill=TEXT_MUTED,
                           font=("Segoe UI", 8),
                           tags="palette")

        canvas.tag_bind(rect, "<Button-1>", lambda e, col=c: copy_to_clipboard(col))
        canvas.tag_bind(text, "<Button-1>", lambda e, col=c: copy_to_clipboard(col))


def copy_to_clipboard(color):
    try:
        pyperclip.copy(color)
    except pyperclip.PyperclipException as error:
        set_status(f"Буфер обмена недоступен: {error}", DANGER)
        return
    set_status(f"Скопировано: {color.upper()}", SUCCESS)
    root.after(1500, lambda: set_status(""))


def save_palette_as_image():
    if not colors:
        set_status("Нет палитры для сохранения", DANGER)
        return

    w, h = 1200, 400
    img = Image.new("RGB", (w, h), "white")
    draw = ImageDraw.Draw(img)

    n = len(colors)
    for i, c in enumerate(colors):
        x0 = round(i * w / n)
        x1 = round((i + 1) * w / n) - 1      # границы без перекрытия и без зазора
        draw.rectangle([x0, 0, x1, h], fill=c)

    path = filedialog.asksaveasfilename(defaultextension=".png")
    if path:
        try:
            img.save(path)
        except (OSError, ValueError) as error:
            set_status(f"Ошибка сохранения: {error}", DANGER)
            return
        set_status("Палитра сохранена", SUCCESS)


def save_colorized():
    if colorized_img is None:
        set_status("Нет результата для сохранения", DANGER)
        return

    path = filedialog.asksaveasfilename(defaultextension=".png")
    if path:
        try:
            colorized_img.save(path)
        except (OSError, ValueError) as error:
            set_status(f"Ошибка сохранения: {error}", DANGER)
            return
        set_status("Результат сохранён", SUCCESS)


def add_buttons():
    global buttons_added
    if buttons_added:
        return
    buttons_added = True

    ModernButton(controls, "Загрузить изображение",
                 command=load_image).pack(side="left", padx=4)
    ModernButton(controls, "Загрузить Ч/Б",
                 command=load_bw_image).pack(side="left", padx=4)
    ModernButton(controls, "Раскрасить",
                 command=colorize_image, accent=True).pack(side="left", padx=4)

    ModernButton(controls2, "Сохранить палитру",
                 command=save_palette_as_image).pack(side="left", padx=4)
    ModernButton(controls2, "Сохранить результат",
                 command=save_colorized).pack(side="left", padx=4)
    ModernButton(controls2, "Эмоциональный анализ",
                 command=open_emotion_analysis).pack(side="left", padx=4)


_palette_job = None


def refresh_emotion_window():
    """Перерисовывает окно эмоционального анализа, если оно открыто."""
    if emotion_win is not None and emotion_win.winfo_exists():
        open_emotion_analysis()


def _apply_palette_change():
    global _palette_job
    _palette_job = None
    if bg_img is not None:
        extract_colors(bg_img)
        refresh_emotion_window()


def update_palette(*args):
    """Пересчёт палитры с задержкой, чтобы не запускать KMeans на каждый шаг ползунка."""
    global _palette_job
    if _palette_job is not None:
        root.after_cancel(_palette_job)
    _palette_job = root.after(250, _apply_palette_change)


# =========================================================
#  ЭМОЦИОНАЛЬНЫЙ АНАЛИЗ
# =========================================================

EMOTIONS = ["Радость", "Энергия", "Страсть", "Нежность",
            "Гармония", "Спокойствие", "Грусть", "Власть / гордость"]

EMOTION_COLORS = {
    "Радость": "#ffd93d", "Энергия": "#ff8c42",
    "Страсть": "#e63946", "Нежность": "#ff9ec4",
    "Гармония": "#8ac926", "Спокойствие": "#4cc9a0",
    "Грусть": "#5b7fbd", "Власть / гордость": "#9d6bd6",
}

EMOTION_MEANING = {
    "Радость": "позитивная валентность и высокое возбуждение",
    "Энергия": "высокое возбуждение и выраженность цвета",
    "Страсть": "высокое возбуждение; ассоциация может быть позитивной или негативной",
    "Нежность": "мягкость, привязанность и позитивная валентность",
    "Гармония": "пользовательская эстетическая категория, не базовая эмоция",
    "Спокойствие": "низкое возбуждение и относительно позитивная валентность",
    "Грусть": "негативная валентность и низкое/умеренное возбуждение",
    "Власть / гордость": "ассоциация с властью и гордостью; зависит от контекста",
}

# Пики hue — эвристические ассоциации приложения, а не универсальные
# психологические закономерности. Красный допускает позитивную и негативную трактовку.
HUE_AFFINITY = {
    "Радость": [(55, 1.00, 28), (40, 0.60, 20)],
    "Энергия": [(25, 1.00, 22), (5, 0.70, 18), (45, 0.45, 24)],
    "Страсть": [(355, 1.00, 24), (0, 0.90, 20)],
    "Нежность": [(330, 1.00, 24), (305, 0.45, 20)],
    "Гармония": [(110, 1.00, 38), (140, 0.60, 28)],
    "Спокойствие": [(200, 1.00, 34), (170, 0.70, 26)],
    "Грусть": [(228, 1.00, 26), (252, 0.60, 20)],
    "Власть / гордость": [(275, 1.00, 26), (300, 0.50, 20)],
}


def hex_to_rgb01(hex_color):
    if not isinstance(hex_color, str):
        raise ValueError("Цвет должен быть строкой")
    hex_color = hex_color.strip().lstrip('#')
    if len(hex_color) != 6:
        raise ValueError("Ожидается HEX-цвет формата RRGGBB")
    try:
        return tuple(int(hex_color[i:i+2], 16) / 255.0 for i in (0, 2, 4))
    except ValueError:
        raise ValueError(f"Некорректный HEX-цвет: {hex_color!r}") from None


def normalize_weights(weights, n):
    """Нормализует веса: отрицательные, NaN и inf обнуляются ДО вычисления суммы.
    Если пригодных весов нет — возвращает равные."""
    uniform = [1.0 / n] * n
    if weights is None or len(weights) != n:
        return uniform
    clean = []
    for w in weights:
        try:
            w = float(w)
        except (TypeError, ValueError):
            w = 0.0
        clean.append(w if math.isfinite(w) and w > 0 else 0.0)
    total = sum(clean)
    if total <= 0:
        return uniform
    return [w / total for w in clean]


def _level(value, low, mid, high):
    if value < 0.35:
        return low
    if value < 0.65:
        return mid
    return high


def rgb_to_lab(hex_color):
    """Конвертирует HEX/RGB в CIELAB (белая точка D65), без сторонних библиотек."""
    rgb = hex_to_rgb01(hex_color)

    def linearize(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = [linearize(c) for c in rgb]
    x = (0.4124564*r + 0.3575761*g + 0.1804375*b) / 0.95047
    y = (0.2126729*r + 0.7151522*g + 0.0721750*b) / 1.00000
    z = (0.0193339*r + 0.1191920*g + 0.9503041*b) / 1.08883

    def f(t):
        delta = 6 / 29
        return t ** (1/3) if t > delta**3 else t / (3 * delta**2) + 4 / 29

    fx, fy, fz = f(x), f(y), f(z)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def pair_harmony(color1, color2):
    """CHA для пары по заданным формулам Ou & Luo; возвращает исходный балл."""
    L1, a1, b1 = rgb_to_lab(color1)
    L2, a2, b2 = rgb_to_lab(color2)
    C1, C2 = math.hypot(a1, b1), math.hypot(a2, b2)

    delta_c = abs(C1 - C2)
    delta_l = abs(L1 - L2)
    delta_h_sq = max(0.0, (a1-a2)**2 + (b1-b2)**2 - delta_c**2)
    delta_h = math.sqrt(delta_h_sq)

    ch_delta_h = -0.7 * math.tanh(-0.7 + 0.04 * delta_h)
    ch_delta_c = -0.3 * math.tanh(-1.1 + 0.05 * delta_c)
    ch_delta_l = 0.4 * math.tanh(-0.8 + 0.05 * delta_l)
    ch_lsum = 0.3 + 0.6 * math.tanh(-4.2 + 0.028 * (L1 + L2))
    return ch_delta_h + ch_delta_c + ch_delta_l + ch_lsum


# Линейное отображение среднего CHA в шкалу интерфейса 0..1.
# Это нормализованный индекс, а не вероятность и не измеренная характеристика.
CHA_OFFSET = 1.3
CHA_SPAN = 3.29


def palette_harmony(palette, weights=None):
    """Возвращает (индекс 0..1, пары с исходным CHA, исходный средний CHA)."""
    n = len(palette)
    if n < 2:
        return 1.0, [], None

    weights = normalize_weights(weights, n)

    pair_rows = []
    weighted_sum = 0.0
    weight_sum = 0.0
    for i in range(n):
        for j in range(i + 1, n):
            pair_weight = weights[i] * weights[j]
            cha = pair_harmony(palette[i], palette[j])
            weighted_sum += pair_weight * cha
            weight_sum += pair_weight
            pair_rows.append({
                "colors": (palette[i], palette[j]),
                "cha": cha,
                "weight": pair_weight,
            })

    if weight_sum > 1e-12:
        raw = weighted_sum / weight_sum
    else:
        # все пары с нулевым весом (значим только один цвет) — простое среднее
        raw = sum(row["cha"] for row in pair_rows) / len(pair_rows)

    score = max(0.0, min(1.0, (raw + CHA_OFFSET) / CHA_SPAN))
    return score, sorted(pair_rows, key=lambda row: row["cha"]), raw


def color_emotion_profile(hex_color):
    r, g, b = hex_to_rgb01(hex_color)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    hue = h * 360.0
    L, a, lab_b = rgb_to_lab(hex_color)

    # Отдельная обработка ахроматических цветов: у них нет осмысленного hue.
    if s < 0.08:
        if v >= 0.88:       # белый / почти белый
            valence, arousal, power = 0.72, 0.20, 0.25
            prof = {e: 0.05 for e in EMOTIONS}
            prof["Спокойствие"] = 0.75
        elif v <= 0.20:     # чёрный / почти чёрный
            valence, arousal, power = 0.20, 0.78, 0.75
            prof = {e: 0.05 for e in EMOTIONS}
            prof["Страсть"] = 0.45
            prof["Власть / гордость"] = 0.65
            prof["Грусть"] = 0.35
        else:               # серый
            valence, arousal, power = 0.32, 0.22, 0.25
            prof = {e: 0.05 for e in EMOTIONS}
            prof["Грусть"] = 0.65
            prof["Спокойствие"] = 0.35
        return prof, s, v, hue, (valence, arousal, power)

    prof = {}
    for emo, peaks in HUE_AFFINITY.items():
        acc = 0.0
        for center, amp, sigma in peaks:
            d = abs(hue - center) % 360
            d = min(d, 360 - d)
            acc += amp * math.exp(-(d / sigma) ** 2)
        prof[emo] = acc

    for emo in prof:
        if emo in ("Спокойствие", "Гармония", "Грусть"):
            prof[emo] *= 0.35 + 0.65 * s
        else:
            prof[emo] *= 0.10 + 0.90 * s

    for emo in ("Власть / гордость", "Грусть"):
        prof[emo] *= 1.35 - 0.85 * v
    for emo in ("Радость", "Нежность", "Энергия", "Страсть"):
        prof[emo] *= 0.35 + 0.95 * v

    # Эвристические непрерывные оценки 0..1 по характеристикам цвета.
    # Это не индивидуальный прогноз эмоций и не готовая шкала из обзора.
    valence = max(0.0, min(1.0, 0.50 + 0.22*(v-0.5)*2 + 0.12*(s-0.5)*2))
    arousal = max(0.0, min(1.0, 0.15 + 0.55*s + 0.25*v))
    power = max(0.0, min(1.0, 0.15 + 0.50*s + 0.20*(1-v)))
    # Красный оттенок допускает и негативную высоковозбуждённую трактовку.
    if hue <= 18 or hue >= 345:
        prof["Страсть"] = max(prof["Страсть"], 0.55 * s)
        arousal = min(1.0, arousal + 0.12*s)
        power = min(1.0, power + 0.10*s)

    return prof, s, v, hue, (valence, arousal, power)


def analyze_palette(palette, weights=None):
    n = len(palette)
    if n == 0:
        raise ValueError("Палитра пуста")
    weights = normalize_weights(weights, n)

    totals = {e: 0.0 for e in EMOTIONS}
    sats, vals, hues, lums = [], [], [], []
    valences, arousals, powers = [], [], []

    for col, w in zip(palette, weights):
        prof, s, v, hue, axes = color_emotion_profile(col)
        m = max(prof.values()) or 1.0
        for emo in EMOTIONS:
            totals[emo] += w * (prof[emo] / m)

        r, g, b = hex_to_rgb01(col)
        sats.append(s)
        vals.append(v)
        hues.append(hue)
        lums.append(0.299*r + 0.587*g + 0.114*b)
        valences.append(axes[0])
        arousals.append(axes[1])
        powers.append(axes[2])

    mx = max(totals.values()) or 1.0
    scores = {e: totals[e] / mx for e in EMOTIONS}

    # Для ахроматических цветов hue не определён; при оценке теплоты
    # используем нейтральное значение 0.5 вместо фиктивного красного hue.
    warmth = sum(w * (0.5 + 0.5 * math.cos(math.radians(hue - 30)))
                 if s >= 0.08 else w * 0.5
                 for w, hue, s in zip(weights, hues, sats))
    saturation = sum(w*s for w, s in zip(weights, sats))
    brightness = sum(w*v for w, v in zip(weights, vals))
    valence = sum(w*x for w, x in zip(weights, valences))
    arousal = sum(w*x for w, x in zip(weights, arousals))
    power = sum(w*x for w, x in zip(weights, powers))

    lum_mean = sum(w*l for w, l in zip(weights, lums))
    lum_var = sum(w*(l-lum_mean)**2 for w, l in zip(weights, lums))
    contrast = min(1.0, math.sqrt(lum_var) / 0.35)

    harmony, harmony_pairs, harmony_raw = palette_harmony(palette, weights)

    metrics = [
        ("Теплота", warmth, _level(warmth, "холодная", "нейтральная", "тёплая")),
        ("Насыщенность", saturation, _level(saturation, "приглушённая", "умеренная", "насыщенная")),
        ("Светлота", brightness, _level(brightness, "тёмная", "средняя", "светлая")),
        ("Контраст", contrast, _level(contrast, "мягкий", "средний", "высокий")),
        ("Гармония CHA", harmony, _level(harmony, "низкая", "умеренная", "высокая")),
        ("Валентность", valence, _level(valence, "негативная", "нейтральная", "позитивная")),
        ("Возбуждение", arousal, _level(arousal, "низкое", "умеренное", "высокое")),
        ("Власть", power, _level(power, "низкая", "умеренная", "высокая")),
    ]

    top = sorted(scores.items(), key=lambda kv: -kv[1])
    warm_txt = "тёплое" if warmth > 0.6 else ("холодное" if warmth < 0.4 else "нейтральное")
    bright_txt = "светлое" if brightness > 0.65 else ("тёмное" if brightness < 0.35 else "уравновешенное")
    mood = f"{warm_txt}, {bright_txt} настроение с ведущей ассоциацией «{top[0][0]}»"

    interp = [
        f"Ведущая ассоциация — «{top[0][0].lower()}» ({int(round(top[0][1]*100))}%): {EMOTION_MEANING[top[0][0]]}.",
        f"Оси палитры: валентность {valence:.2f}, возбуждение {arousal:.2f}, власть {power:.2f} (эвристические оценки 0–1).",
    ]
    if top[1][1] > 0.45:
        interp.append(f"Заметный вклад вносит «{top[1][0].lower()}» — {EMOTION_MEANING[top[1][0]]}.")
    else:
        interp.append("Остальные ассоциации выражены слабее.")
    if warmth > 0.62:
        interp.append("Тёплый баланс оттенков может создавать ощущение уюта и близости.")
    elif warmth < 0.38:
        interp.append("Холодный баланс оттенков может восприниматься как сдержанный или дистанцированный.")
    else:
        interp.append("Баланс тёплых и холодных оттенков выглядит относительно нейтральным.")
    if contrast > 0.66:
        interp.append("Высокий контраст усиливает визуальную выразительность и акценты.")
    elif contrast < 0.34:
        interp.append("Низкий контраст создаёт более мягкое визуальное впечатление.")
    interp.append("Эмоциональные результаты описывают возможные культурные ассоциации цветов, а не измеряют эмоциональное состояние человека.")

    return {
        "colors": list(palette), "weights": list(weights), "scores": scores,
        "metrics": metrics, "warmth": warmth, "brightness": brightness,
        "contrast": contrast, "harmony": harmony, "harmony_raw": harmony_raw,
        "harmony_pairs": harmony_pairs,
        "valence": valence, "arousal": arousal, "power": power,
        "mood": mood, "interpretation": interp,
    }


def build_report(res):
    top = sorted(res["scores"].items(), key=lambda kv: -kv[1])

    lines = []
    lines.append("ЭМОЦИОНАЛЬНЫЙ ПРОФИЛЬ ПАЛИТРЫ")
    lines.append("Примечание: это вероятностные ассоциации цветов, а не измерение эмоций человека.")
    lines.append("")
    lines.append("Ведущие эмоции:")
    for name, val in top[:3]:
        lines.append(f"  • {name:<16} {int(round(val * 100)):>3}%   {EMOTION_MEANING[name]}")
    lines.append("")
    lines.append("Общее настроение: " + res["mood"])
    lines.append("")
    lines.append("Характеристики палитры:")
    for name, val, desc in res["metrics"]:
        lines.append(f"  • {name:<14} {int(round(val * 100)):>3}%   ({desc})")
    lines.append("")
    lines.append("Оси эмоциональной ассоциации (эвристические оценки 0–1):")
    lines.append(f"  • Валентность    {res['valence']:.2f}")
    lines.append(f"  • Возбуждение    {res['arousal']:.2f}")
    lines.append(f"  • Власть         {res['power']:.2f}")
    pairs = res.get("harmony_pairs", [])
    if pairs:
        lines.append("")
        lines.append("Пары цветов по модели CHA (Ou & Luo):")
        lines.append(f"  • Средний CHA (исходный): {res['harmony_raw']:.3f}; "
                     "«Гармония» в характеристиках — нормализованный индекс 0–100%")
        lines.append(f"  • Наибольший CHA: {pairs[-1]['colors'][0]} + {pairs[-1]['colors'][1]} ({pairs[-1]['cha']:.3f})")
        lines.append(f"  • Наименьший CHA: {pairs[0]['colors'][0]} + {pairs[0]['colors'][1]} ({pairs[0]['cha']:.3f})")
    lines.append("")
    lines.append("Интерпретация:")
    for p in res["interpretation"]:
        lines.append("  " + p)
    return "\n".join(lines)


# --------- отрисовка эмоционального окна ---------

def draw_palette_strip(cv, res):
    x0, y0, h = 30, 20, 46
    total_w = 820

    ws = res["weights"]          # реальные доли, без искусственного минимума
    k = total_w / sum(ws)

    x = x0
    for col, w in zip(res["colors"], ws):
        wpx = w * k
        gap = min(3, wpx * 0.3)
        if wpx > 0:
            cv.create_rectangle(x, y0, x + wpx - gap, y0 + h,
                                fill=col, outline="")
        x += wpx

    cv.create_text(x0, y0 + h + 12, anchor="w",
                   text="Палитра · ширина блока — доля цвета на изображении",
                   fill=TEXT_MUTED, font=("Segoe UI", 9))


def draw_emotion_bars(cv, res):
    y0 = 110
    label_x = 30
    bar_x = 200
    bar_w = 600

    for i, emo in enumerate(EMOTIONS):
        y = y0 + i * 38

        cv.create_text(label_x, y + 11, anchor="w", text=emo,
                       fill=TEXT, font=("Segoe UI", 12))

        cv.create_rectangle(bar_x, y, bar_x + bar_w, y + 22,
                            fill=SURFACE_2, outline="")

        val = max(0.0, min(1.0, res["scores"][emo]))
        if val > 0:
            cv.create_rectangle(bar_x, y, bar_x + bar_w * val, y + 22,
                                fill=EMOTION_COLORS[emo], outline="")

        cv.create_text(bar_x + bar_w + 14, y + 11, anchor="w",
                       text=f"{int(round(val * 100))}%",
                       fill=TEXT, font=("Segoe UI", 11, "bold"))


def draw_metrics(cv, res):
    cv.create_text(30, 425, anchor="w", text="ХАРАКТЕРИСТИКИ ПАЛИТРЫ",
                   fill=TEXT_MUTED, font=("Segoe UI", 9, "bold"))

    for i, (name, val, desc) in enumerate(res["metrics"]):
        col, row = divmod(i, 4)          # 8 характеристик: 4 + 4

        lx = 30 + col * 420
        bx = 150 + col * 420
        y = 450 + row * 30

        cv.create_text(lx, y + 9, anchor="w", text=name,
                       fill=TEXT, font=("Segoe UI", 11))

        cv.create_rectangle(bx, y, bx + 180, y + 18,
                            fill=SURFACE_2, outline="")

        v = max(0.0, min(1.0, val))
        cv.create_rectangle(bx, y, bx + 180 * v, y + 18,
                            fill=ACCENT, outline="")

        cv.create_text(bx + 190, y + 9, anchor="w",
                       text=f"{int(round(v * 100))}% · {desc}",
                       fill=TEXT_MUTED, font=("Segoe UI", 9))


def copy_report(report):
    try:
        pyperclip.copy(report)
    except pyperclip.PyperclipException as error:
        set_status(f"Буфер обмена недоступен: {error}", DANGER)
        return
    set_status("Отчёт скопирован в буфер обмена", SUCCESS)
    root.after(1800, lambda: set_status("Готов к работе"))


def save_report(report):
    path = filedialog.asksaveasfilename(defaultextension=".txt",
                                        filetypes=[("Text", "*.txt")])
    if path:
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(report)
        except OSError as error:
            set_status(f"Ошибка сохранения: {error}", DANGER)
            return
        set_status("Отчёт сохранён", SUCCESS)
        root.after(1800, lambda: set_status("Готов к работе"))


def open_emotion_analysis():
    global emotion_win

    if not colors:
        set_status("Сначала загрузите изображение", DANGER)
        return

    res = analyze_palette(colors, color_weights)

    if emotion_win is not None and emotion_win.winfo_exists():
        emotion_win.destroy()

    win = tk.Toplevel(root)
    emotion_win = win
    win.title("ArtistDNA — Эмоциональный анализ палитры")
    win.geometry(f"900x{min(900, win.winfo_screenheight() - 80)}")
    win.minsize(900, 600)
    win.configure(bg=BG)

    report = build_report(res)

    # header
    head = tk.Frame(win, bg=BG)
    head.pack(fill="x", padx=30, pady=(24, 0))

    tk.Label(head, text="Эмоциональный анализ",
             font=("Segoe UI", 22, "bold"),
             fg=TEXT, bg=BG).pack(anchor="w")

    tk.Label(head, text="Психология цвета · ассоциации и метрика гармонии CIELAB",
             font=("Segoe UI", 11),
             fg=TEXT_MUTED, bg=BG).pack(anchor="w", pady=(2, 0))

    tk.Frame(win, bg=BORDER, height=1).pack(fill="x", padx=30, pady=(14, 0))

    # кнопки и отчёт закрепляются снизу первыми, чтобы не пропадать на низких экранах
    btns = tk.Frame(win, bg=BG)
    btns.pack(side="bottom", pady=(0, 20))

    ModernButton(btns, "Копировать отчёт",
                 command=lambda: copy_report(report)).pack(side="left", padx=6)
    ModernButton(btns, "Сохранить отчёт",
                 command=lambda: save_report(report), accent=True).pack(side="left", padx=6)

    text_box = tk.Text(win, height=7, bg=SURFACE, fg=TEXT,
                       font=FONT_MONO, relief="flat", wrap="word",
                       bd=0, highlightthickness=1,
                       highlightbackground=BORDER,
                       padx=14, pady=12, insertbackground=ACCENT)
    text_box.pack(side="bottom", fill="x", padx=30, pady=(6, 12))
    text_box.insert("1.0", report)
    text_box.config(state="disabled")

    cv = tk.Canvas(win, bg=BG, width=860, height=570,
                   highlightthickness=0)
    cv.pack(pady=10)

    draw_palette_strip(cv, res)
    draw_emotion_bars(cv, res)
    draw_metrics(cv, res)


# =========================================================
#  ЗАПУСК
# =========================================================

palette_size.trace_add("write", update_palette)

root.mainloop()