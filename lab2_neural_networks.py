import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import numpy as np
from PIL import Image, ImageDraw, ImageTk

GRID_SIZE = 4  # Сітка 4x4 = 16 ознак
NUM_FEATURES = GRID_SIZE * GRID_SIZE

# ДОПОМІЖНІ ФУНКЦІЇ ОБРОБКИ ЗОБРАЖЕНЬ ТА ОЗНАК
def generate_sample_images():
    """Створює папку sample_images із тестовими картинками 3 класів (Хрест, Квадрат, Коло) + зашумлений."""
    os.makedirs("sample_images", exist_ok=True)
    size = 120

    # Клас A: Хрест (+)
    img_cross = Image.new("L", (size, size), 255)
    d = ImageDraw.Draw(img_cross)
    d.rectangle([50, 15, 70, 105], fill=0)
    d.rectangle([15, 50, 105, 70], fill=0)
    img_cross.save("sample_images/classA_cross.png")

    # Клас B: Квадрат (рамка)
    img_square = Image.new("L", (size, size), 255)
    d = ImageDraw.Draw(img_square)
    d.rectangle([20, 20, 100, 100], outline=0, width=16)
    img_square.save("sample_images/classB_square.png")

    # Клас C: Діагональ (/)
    img_diag = Image.new("L", (size, size), 255)
    d = ImageDraw.Draw(img_diag)
    d.line([15, 105, 105, 15], fill=0, width=18)
    img_diag.save("sample_images/classC_diag.png")

    # Невідомий / зашумлений образ (Хрест із шумом)
    img_noisy = img_cross.copy()
    d = ImageDraw.Draw(img_noisy)
    d.rectangle([15, 15, 32, 32], fill=0)
    d.rectangle([85, 85, 102, 102], fill=0)
    img_noisy.save("sample_images/unknown_noisy_cross.png")


def extract_features(image_path: str):
    """
    Обчислює:
    1) Абсолютний вектор ознак (кількість чорних пікселів у кожній комірці сітки GRID_SIZE x GRID_SIZE).
    2) Нормований вектор ознак (частка чорних пікселів [0..1], а також біполярний вектор {-1, +1}).
    """
    img = Image.open(image_path).convert("L").resize((80, 80))
    arr = np.array(img)
    binary_pixels = (arr < 128).astype(int) 

    cell_h = 80 // GRID_SIZE
    cell_w = 80 // GRID_SIZE
    max_pixels_in_cell = cell_h * cell_w

    abs_vec = []
    for r in range(GRID_SIZE):
        for c in range(GRID_SIZE):
            block = binary_pixels[r * cell_h:(r + 1) * cell_h, c * cell_w:(c + 1) * cell_w]
            abs_vec.append(int(np.sum(block)))

    abs_vec = np.array(abs_vec, dtype=float)
    # Нормування на [0, 1] (ділення на максимум або площу комірки)
    norm_vec = np.round(abs_vec / max_pixels_in_cell, 3)
    # Бінаризація в {-1, +1} (поріг 0.25 заповнення комірки)
    bipolar_vec = np.where(norm_vec >= 0.25, 1, -1)

    return img, abs_vec, norm_vec, bipolar_vec

# ДОДАТОК
class NeuralNetworksLabApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Лабораторна робота №2 — Перцептрон Розенблата, Мережі Хопфілда та Хеммінга")
        self.geometry("1120x740")

        generate_sample_images()

        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        self.tab1 = ttk.Frame(notebook)
        self.tab2 = ttk.Frame(notebook)

        notebook.add(self.tab1, text="1. Перцептрон Розенблата (2 класи)")
        notebook.add(self.tab2, text="2. Мережі Хопфілда та Хеммінга (3 класи)")

        self._build_perceptron_tab()
        self._build_hopfield_hamming_tab()

    # ВКЛАДКА 1: ПЕРЦЕПТРОН РОЗЕНБЛАТА
    def _build_perceptron_tab(self):
        self.p_weights = np.round(np.random.uniform(0.05, 0.3, NUM_FEATURES), 3)
        self.p_bias = 0.2
        self.p_lr = 0.1
        self.p_step = 0
        self.p_history = []
        self.current_norm_vec = None
        self.current_last_y = None
        self.photo_p = None

        top_frame = ttk.LabelFrame(self.tab1, text="Налаштування перцептрона та завантаження образу")
        top_frame.pack(fill=tk.X, padx=10, pady=6)

        ttk.Button(top_frame, text="Ініціалізувати випадкові ваги (0..1)", command=self.p_init_weights).pack(side=tk.LEFT, padx=6, pady=6)

        ttk.Label(top_frame, text="Крок навчання r:").pack(side=tk.LEFT, padx=(10, 2))
        self.entry_lr = ttk.Entry(top_frame, width=6)
        self.entry_lr.insert(0, "0.1")
        self.entry_lr.pack(side=tk.LEFT, padx=2)

        ttk.Label(top_frame, text="Поріг b:").pack(side=tk.LEFT, padx=(10, 2))
        self.entry_bias = ttk.Entry(top_frame, width=6)
        self.entry_bias.insert(0, "0.2")
        self.entry_bias.pack(side=tk.LEFT, padx=2)

        ttk.Button(top_frame, text="Завантажити образ із файлу...", command=self.p_load_image).pack(side=tk.LEFT, padx=12)

        mid_frame = ttk.Frame(self.tab1)
        mid_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=4)

        # Ліва панель: графічне відображення + кнопки вчителя
        left_panel = ttk.LabelFrame(mid_frame, text="Поточний образ та навчання з учителем")
        left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))

        self.canvas_p = tk.Canvas(left_panel, width=160, height=160, bg="white", relief=tk.SUNKEN, borderwidth=1)
        self.canvas_p.pack(pady=10, padx=20)

        self.lbl_p_class = ttk.Label(left_panel, text="Результат класифікації: —", font=("Arial", 10, "bold"))
        self.lbl_p_class.pack(pady=6)

        ttk.Button(left_panel, text="Обчислити вихід y(t)", command=self.p_classify).pack(fill=tk.X, padx=12, pady=4)

        teacher_box = ttk.LabelFrame(left_panel, text="Режим навчання з учителем")
        teacher_box.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(teacher_box, text="Бажаний клас d(t):").pack(pady=2)
        self.desired_var = tk.IntVar(value=1)
        ttk.Radiobutton(teacher_box, text="Клас A (d = +1)", variable=self.desired_var, value=1).pack(anchor=tk.W, padx=10)
        ttk.Radiobutton(teacher_box, text="Клас B (d = -1)", variable=self.desired_var, value=-1).pack(anchor=tk.W, padx=10)

        ttk.Button(teacher_box, text="Підтвердити / Скоригувати ваги", command=self.p_train_step).pack(fill=tk.X, padx=8, pady=6)

        # Права панель: лог векторів ознак, ваг і збіжності
        right_panel = ttk.LabelFrame(mid_frame, text="Вектори ознак, стан ваг W та протокол збіжності")
        right_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.txt_p_log = tk.Text(right_panel, wrap=tk.WORD, font=("Consolas", 9))
        self.txt_p_log.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        self._log_p(f"Початкові ваги W(0): {self.p_weights}\nПоріг b = {self.p_bias}\nПідказка: тестові файли створено у папці 'sample_images/'.")

    def _log_p(self, msg: str):
        self.txt_p_log.insert(tk.END, msg + "\n" + "-" * 72 + "\n")
        self.txt_p_log.see(tk.END)

    def p_init_weights(self):
        self.p_weights = np.round(np.random.uniform(0.05, 0.3, NUM_FEATURES), 3)
        self.p_bias = float(self.entry_bias.get())
        self.p_lr = float(self.entry_lr.get())
        self.p_step = 0
        self.p_history.clear()
        self._log_p(f"Ініціалізовано нові ваги W(0): {self.p_weights}\nb = {self.p_bias}, r = {self.p_lr}")

    def p_load_image(self):
        path = filedialog.askopenfilename(initialdir="sample_images", filetypes=[("Images", "*.png *.jpg *.bmp")])
        if not path:
            return
        img, abs_vec, norm_vec, _ = extract_features(path)
        self.current_norm_vec = norm_vec

        disp = img.resize((150, 150))
        self.photo_p = ImageTk.PhotoImage(disp)
        self.canvas_p.delete("all")
        self.canvas_p.create_image(80, 80, image=self.photo_p)

        self._log_p(
            f"Завантажено файл: {os.path.basename(path)}\n"
            f"Абсолютний вектор ознак: {abs_vec.astype(int).tolist()}\n"
            f"Нормований вектор ознак x: {norm_vec.tolist()}"
        )

    def p_classify(self):
        if self.current_norm_vec is None:
            messagebox.showwarning("Увага", "Спочатку завантажте зображення образу!")
            return
        self.p_bias = float(self.entry_bias.get())
        net = float(np.dot(self.p_weights, self.current_norm_vec) - self.p_bias)
        y = 1 if net > 0 else -1
        self.current_last_y = y

        cls_name = "Клас A (+1)" if y == 1 else "Клас B (-1)"
        self.lbl_p_class.config(text=f"Вихід: {cls_name} (net={net:.3f})")
        self._log_p(f"Класифікація: сума (W·x - b) = {net:.4f} => y(t) = {y} ({cls_name})")

    def p_train_step(self):
        if self.current_norm_vec is None:
            messagebox.showwarning("Увага", "Спочатку завантажте зображення!")
            return
        self.p_classify()
        d = self.desired_var.get()
        y = self.current_last_y
        self.p_lr = float(self.entry_lr.get())
        self.p_step += 1

        error = d - y
        if error == 0:
            self.p_history.append(True)
            self._log_p(f"Крок t={self.p_step}: y(t)={y} == d(t)={d}. Рішення ПРАВИЛЬНЕ! Ваги не змінюються.")
        else:
            self.p_history.append(False)
            self.p_weights = np.round(self.p_weights + self.p_lr * error * self.current_norm_vec, 4)
            self._log_p(
                f"Крок t={self.p_step}: y(t)={y} != d(t)={d}. Помилка={error}. Проведено КОРЕКЦІЮ ваг!\n"
                f"Оновлені ваги W({self.p_step}): {self.p_weights.tolist()}"
            )

        # Оцінка збіжності
        recent = self.p_history[-5:]
        acc = (sum(recent) / len(recent)) * 100
        status = "ЗБІЖНІСТЬ ДОСЯГНУТА (помилки відсутні)" if len(recent) >= 3 and all(recent) else f"Точність останніх кроків: {acc:.1f}%"
        self._log_p(f"Оцінка збіжності процесу навчання: {status}")

    # =================================================================
    # ВКЛАДКА 2: МЕРЕЖІ ХОПФІЛДА ТА ХЕММІНГА
    # =================================================================
    def _build_hopfield_hamming_tab(self):
        self.etaloons_bipolar = [None, None, None]
        self.etaloons_norm = [None, None, None]
        self.etaloon_photos = [None, None, None]
        self.unknown_bipolar = None
        self.unknown_norm = None
        self.unknown_photo = None
        self.W_hopfield = None
        self.W_hamming = None

        # Верхній блок: 3 еталонні класи + невідомий образ
        images_frame = ttk.LabelFrame(self.tab2, text="Еталонні образи (3 класи) та невідомий вектор X")
        images_frame.pack(fill=tk.X, padx=10, pady=6)

        self.etaloon_canvases = []
        for idx in range(3):
            col = ttk.Frame(images_frame)
            col.pack(side=tk.LEFT, padx=15, pady=5)
            ttk.Label(col, text=f"Клас {idx + 1}").pack()
            c = tk.Canvas(col, width=100, height=100, bg="white", relief=tk.SUNKEN, borderwidth=1)
            c.pack(pady=3)
            self.etaloon_canvases.append(c)
            ttk.Button(col, text=f"Обрати Клас {idx + 1}", command=lambda i=idx: self.load_etaloon(i)).pack()

        # Невідомий образ
        unk_col = ttk.Frame(images_frame)
        unk_col.pack(side=tk.LEFT, padx=30, pady=5)
        ttk.Label(unk_col, text="Невідомий образ X", font=("Arial", 9, "bold")).pack()
        self.canvas_unk = tk.Canvas(unk_col, width=100, height=100, bg="white", relief=tk.SUNKEN, borderwidth=1)
        self.canvas_unk.pack(pady=3)
        ttk.Button(unk_col, text="Завантажити X...", command=self.load_unknown).pack()

        # Панель керування мережами
        ctrl_frame = ttk.LabelFrame(self.tab2, text="Навчання та класифікація")
        ctrl_frame.pack(fill=tk.X, padx=10, pady=4)

        ttk.Button(ctrl_frame, text="1. Обчислити матриці ваг (Хопфілд і Хеммінг)", command=self.build_matrices).pack(side=tk.LEFT, padx=8, pady=6)
        ttk.Button(ctrl_frame, text="2. Розпізнати мережею ХОПФІЛДА", command=self.run_hopfield).pack(side=tk.LEFT, padx=8, pady=6)
        ttk.Button(ctrl_frame, text="3. Розпізнати мережею ХЕММІНГА", command=self.run_hamming).pack(side=tk.LEFT, padx=8, pady=6)

        # Лог матриць і процесу розпізнавання
        log_frame = ttk.LabelFrame(self.tab2, text="Ознакові вектори, матриці ваг W та хід ітерацій класифікації")
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=6)

        self.txt_hh_log = tk.Text(log_frame, wrap=tk.WORD, font=("Consolas", 9))
        self.txt_hh_log.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        self._log_hh("Завантажте 3 еталонні образи (наприклад, із папки 'sample_images/') та невідомий образ X.")

    def _log_hh(self, msg: str):
        self.txt_hh_log.insert(tk.END, msg + "\n" + "=" * 78 + "\n")
        self.txt_hh_log.see(tk.END)

    def load_etaloon(self, idx: int):
        path = filedialog.askopenfilename(initialdir="sample_images", filetypes=[("Images", "*.png *.jpg *.bmp")])
        if not path:
            return
        img, abs_v, norm_v, bip_v = extract_features(path)
        self.etaloons_norm[idx] = norm_v
        self.etaloons_bipolar[idx] = bip_v

        self.etaloon_photos[idx] = ImageTk.PhotoImage(img.resize((95, 95)))
        self.etaloon_canvases[idx].delete("all")
        self.etaloon_canvases[idx].create_image(50, 50, image=self.etaloon_photos[idx])

        self._log_hh(
            f"Еталон Класу {idx + 1} ({os.path.basename(path)}):\n"
            f"  Абсолютний вектор : {abs_v.astype(int).tolist()}\n"
            f"  Нормований вектор : {norm_v.tolist()}\n"
            f"  Біполярний {-1,+1}: {bip_v.tolist()}"
        )

    def load_unknown(self):
        path = filedialog.askopenfilename(initialdir="sample_images", filetypes=[("Images", "*.png *.jpg *.bmp")])
        if not path:
            return
        img, abs_v, norm_v, bip_v = extract_features(path)
        self.unknown_norm = norm_v
        self.unknown_bipolar = bip_v

        self.unknown_photo = ImageTk.PhotoImage(img.resize((95, 95)))
        self.canvas_unk.delete("all")
        self.canvas_unk.create_image(50, 50, image=self.unknown_photo)

        self._log_hh(
            f"Невідомий вектор X ({os.path.basename(path)}):\n"
            f"  Абсолютний вектор : {abs_v.astype(int).tolist()}\n"
            f"  Біполярний {-1,+1}: {bip_v.tolist()}"
        )

    def build_matrices(self):
        if any(e is None for e in self.etaloons_bipolar):
            messagebox.showwarning("Увага", "Завантажте всі 3 еталонні образи!")
            return

        # 1. Матриця Хопфілда: W = sum(X_k^T * X_k), діагональ = 0
        W_hop = np.zeros((NUM_FEATURES, NUM_FEATURES), dtype=int)
        for x_k in self.etaloons_bipolar:
            W_hop += np.outer(x_k, x_k)
        np.fill_diagonal(W_hop, 0)
        self.W_hopfield = W_hop

        # 2. Матриця першого шару Хеммінга: w_ik = x_i^k / 2, поріг b = n / 2
        W_ham = np.array([x_k / 2.0 for x_k in self.etaloons_bipolar])  # shape (3, n)
        self.W_hamming = W_ham

        self._log_hh(
            f"МАТРИЦЯ ВАГ МЕРЕЖІ ХОПФІЛДА W ({NUM_FEATURES}x{NUM_FEATURES}):\n{self.W_hopfield}\n\n"
            f"МАТРИЦЯ ВАГ ПЕРШОГО ШАРУ МЕРЕЖІ ХЕММІНГА W^(1) (3x{NUM_FEATURES}), поріг b = {NUM_FEATURES / 2}:\n{self.W_hamming}"
        )

    def run_hopfield(self):
        if self.W_hopfield is None or self.unknown_bipolar is None:
            messagebox.showwarning("Увага", "Спочатку обчисліть матриці ваг та завантажте невідомий образ X!")
            return

        Y = self.unknown_bipolar.copy()
        log_lines = [f"ЗАПУСК МЕРЕЖІ ХОПФІЛДА:\nY(0) = {Y.tolist()}"]

        for t in range(1, 15):
            S = np.dot(self.W_hopfield, Y)
            Y_next = np.where(S >= 0, 1, -1)
            log_lines.append(f"Ітерація t={t}: Y({t}) = {Y_next.tolist()}")
            if np.array_equal(Y_next, Y):
                log_lines.append(f"Стабілізація досягнута на ітерації t={t}!")
                Y = Y_next
                break
            Y = Y_next

        # Порівняння стабілізованого виходу з еталонами
        matched_class = None
        for idx, et in enumerate(self.etaloons_bipolar):
            if np.array_equal(Y, et):
                matched_class = idx + 1
                break

        if matched_class:
            log_lines.append(f"РЕЗУЛЬТАТ ХОПФІЛДА: Образ розпізнано як КЛАС {matched_class}!")
        else:
            log_lines.append("РЕЗУЛЬТАТ ХОПФІЛДА: Мережа зійшлася до хибного/неіснуючого атрактора (обмеження ємності 0.15*n).")

        self._log_hh("\n".join(log_lines))

    def run_hamming(self):
        if self.W_hamming is None or self.unknown_bipolar is None:
            messagebox.showwarning("Увага", "Спочатку обчисліть матриці ваг та завантажте невідомий образ X!")
            return

        m = 3
        b = NUM_FEATURES / 2.0
        # 1-й шар (ініціалізація)
        y1 = np.dot(self.W_hamming, self.unknown_bipolar) + b
        y2 = y1.copy()
        eps = 1.0 / (m + 1)  # 0 < eps < 1/m

        log_lines = [
            f"ЗАПУСК МЕРЕЖІ ХЕММІНГА (eps = {eps:.3f}):",
            f"Вихід 1-го шару Y^(1) = {np.round(y1, 3).tolist()}",
        ]

        for t in range(1, 30):
            y2_next = np.zeros(m)
            for j in range(m):
                inhibitory_sum = np.sum(y2) - y2[j]
                s_j = y2[j] - eps * inhibitory_sum
                y2_next[j] = s_j if s_j > 0 else 0.0  # порогова активація (ReLU)
            log_lines.append(f"Ітерація t={t}: Y^(2) = {np.round(y2_next, 3).tolist()}")
            if np.allclose(y2_next, y2, atol=1e-4):
                log_lines.append(f"Стабілізація досягнута на ітерації t={t}!")
                y2 = y2_next
                break
            y2 = y2_next

        winner = int(np.argmax(y2)) + 1
        log_lines.append(f"РЕЗУЛЬТАТ ХЕММІНГА: Найбільший вихід має нейрон №{winner} => Образ належить до КЛАСУ {winner}!")
        self._log_hh("\n".join(log_lines))

app = NeuralNetworksLabApp()
app.mainloop()