import sys
sys.path.append(r"D:\python_libs")

import pyperclip
import tkinter as tk
from tkinter import filedialog
import numpy as np
from sklearn.cluster import KMeans
from PIL import Image, ImageTk, ImageDraw
from scipy import ndimage

# UI INIT 
root = tk.Tk()
root.title("ArtistDNA")
root.geometry("900x650")
root.configure(bg="#2b2523")

palette_size = tk.IntVar(value=5)


colors = []
bg_img = None
bw_img = None
colorized_img = None

bg_tk = None
bw_tk = None
colorized_tk = None


title = tk.Label(root, text="ArtistDNA", font=("Segoe UI", 72, "bold"),
                 fg="white", bg="#2b2523")
title.pack(pady=(20, 8))

subtitle = tk.Label(root, text="Палитра + раскраска изображений",
                    font=("Segoe UI", 16), fg="white", bg="#2b2523")
subtitle.pack(pady=(0, 10))


slider_frame = tk.Frame(root, bg="#2b2523")
slider_frame.pack(pady=5)

tk.Label(slider_frame, text="Количество цветов:",
         fg="white", bg="#2b2523", font=("Segoe UI", 11)).pack(side="left")

color_slider = tk.Scale(slider_frame, from_=2, to=12,
                        orient="horizontal",
                        variable=palette_size,
                        bg="#2b2523", fg="white",
                        highlightthickness=0,
                        troughcolor="#5a3d2b")
color_slider.pack(side="left", padx=10)


canvas = tk.Canvas(root, bg="#2b2523", width=900, height=420, highlightthickness=0)
canvas.pack(pady=8)


top_controls = tk.Frame(root, bg="#2b2523")
top_controls.pack(pady=12)

controls = tk.Frame(root, bg="#2b2523")
controls.pack(pady=12)

button_style = {
    "font": ("Segoe UI", 13, "bold"),
    "bg": "#5a3d2b",
    "fg": "white",
    "activebackground": "#7a4d3b",
    "activeforeground": "white",
    "relief": "flat",
    "bd": 0,
    "highlightthickness": 0,
    "padx": 14,
    "pady": 8
}

btn_load = tk.Button(top_controls, text="Загрузить изображение",
                     command=lambda: load_image(), **button_style)
btn_load.pack(ipadx=12, ipady=4)

status_label = tk.Label(root, text="", fg="lightgreen",
                        bg="#2b2523", font=("Segoe UI", 11))
status_label.pack(pady=(0, 6))




def load_image():
    global bg_img

    file_path = filedialog.askopenfilename(
        filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.webp")]
    )
    if not file_path:
        return

    bg_img = Image.open(file_path).convert("RGB")

    extract_colors(bg_img)

    title.config(font=("Segoe UI", 32, "bold"))
    subtitle.config(font=("Segoe UI", 14))

    btn_load.pack_forget()
    top_controls.pack_forget()

    add_buttons()


def load_bw_image():
    global bw_img

    file_path = filedialog.askopenfilename(
        filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.webp")]
    )
    if not file_path:
        return

    bw_img = Image.open(file_path).convert("L")
    status_label.config(text="Ч/Б изображение загружено")

    draw_images()


def extract_colors(image):
    global colors

    num_colors = palette_size.get()

    img_small = image.resize((150, 150))
    arr = np.array(img_small).reshape(-1, 3)

    kmeans = KMeans(n_clusters=num_colors, random_state=42, n_init=10).fit(arr)
    centers = kmeans.cluster_centers_.astype(int)

    colors = [f'#{r:02x}{g:02x}{b:02x}' for r, g, b in centers]

    draw_palette()


def extract_palette_lab(image, n_colors):
    lab_img = np.array(image.convert('LAB'))
    pixels = lab_img.reshape(-1, 3)

    kmeans = KMeans(n_clusters=n_colors, random_state=42, n_init=10)
    kmeans.fit(pixels)

    colors = []
    for center in kmeans.cluster_centers_:
        rgb = Image.fromarray(np.uint8([[center]]), 'LAB').convert('RGB')
        colors.append(np.array(rgb)[0, 0])

    colors.sort(key=lambda c: 0.299*c[0] + 0.587*c[1] + 0.114*c[2])
    return colors


def adaptive_colorize(bw_img, palette):
    bw_np = np.array(bw_img.convert('L'))
    h, w = bw_np.shape

    normalized = bw_np / 255.0
    normalized += np.random.normal(0, 0.01, (h, w))
    normalized = np.clip(normalized, 0, 1)

    colored = np.zeros((h, w, 3))
    n_colors = len(palette)

    for i in range(n_colors):
        lower = i / n_colors
        upper = (i + 1.5) / n_colors

        mask = (normalized >= lower) & (normalized < upper)
        weight = (normalized[mask] - lower) / (upper - lower)

        if i < n_colors - 1:
            for c in range(3):
                colored[mask, c] = palette[i][c] * (1-weight) + palette[i+1][c] * weight
        else:
            colored[mask] = palette[i]

    details = normalized - ndimage.gaussian_filter(normalized, sigma=1)
    colored = np.clip(colored + details[:, :, np.newaxis]*40, 0, 255)

    return Image.fromarray(colored.astype('uint8'))


def colorize_image():
    global colorized_img

    if bg_img is None or bw_img is None:
        status_label.config(text="Загрузи оба изображения!")
        return

    n = palette_size.get()
    palette = extract_palette_lab(bg_img, n)

    colorized_img = adaptive_colorize(bw_img, palette)

    draw_images()


def draw_images():
    canvas.delete("img")

    y = 20

    # ЧБ
    if bw_img:
        img = bw_img.copy()
        img.thumbnail((300, 200))

        global bw_tk
        bw_tk = ImageTk.PhotoImage(img)

        canvas.create_image(50, y, anchor="nw", image=bw_tk, tags="img")
        y += 220

    # Цветное
    if colorized_img:
        img = colorized_img.copy()
        img.thumbnail((300, 200))

        global colorized_tk
        colorized_tk = ImageTk.PhotoImage(img)

        canvas.create_image(50, y, anchor="nw", image=colorized_tk, tags="img")


def draw_palette():
    canvas.delete("palette")

    start_x = 400
    start_y = 20

    box_w = 100
    box_h = 40

    max_rows = 6  # сколько в колонке

    for i, c in enumerate(colors):
        col = i // max_rows
        row = i % max_rows

        x = start_x + col * 180
        y = start_y + row * 50

        rect = canvas.create_rectangle(x, y, x + box_w, y + box_h,
                                       fill=c, outline="", tags="palette")

        text = canvas.create_text(x + 140, y + box_h//2,
                                  text=c, fill="white",
                                  font=("Segoe UI", 12),
                                  tags="palette")

        canvas.tag_bind(rect, "<Button-1>", lambda e, col=c: copy_to_clipboard(col))
        canvas.tag_bind(text, "<Button-1>", lambda e, col=c: copy_to_clipboard(col))


def copy_to_clipboard(color):
    pyperclip.copy(color)
    status_label.config(text=f"Скопировано: {color}")
    root.after(1500, lambda: status_label.config(text=""))


def save_palette_as_image():
    if not colors:
        return

    w, h = 1200, 400
    img = Image.new("RGB", (w, h), "white")
    draw = ImageDraw.Draw(img)

    step = w // len(colors)

    for i, c in enumerate(colors):
        draw.rectangle([i*step, 0, (i+1)*step, h], fill=c)

    path = filedialog.asksaveasfilename(defaultextension=".png")
    if path:
        img.save(path)


def save_colorized():
    if not colorized_img:
        return

    path = filedialog.asksaveasfilename(defaultextension=".png")
    if path:
        colorized_img.save(path)


def add_buttons():
    tk.Button(controls, text="Загрузить изображение",
              command=load_image, **button_style).pack(side="left", padx=5)

    tk.Button(controls, text="Загрузить Ч/Б",
              command=load_bw_image, **button_style).pack(side="left", padx=5)

    tk.Button(controls, text="Раскрасить",
              command=colorize_image, **button_style).pack(side="left", padx=5)

    tk.Button(controls, text="Сохранить палитру",
              command=save_palette_as_image, **button_style).pack(side="left", padx=5)

    tk.Button(controls, text="Сохранить результат",
              command=save_colorized, **button_style).pack(side="left", padx=5)


def update_palette(*args):
    if bg_img:
        extract_colors(bg_img)


palette_size.trace("w", update_palette)

root.mainloop()