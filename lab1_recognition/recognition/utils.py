"""
utils.py — уся "математична" логіка.
"""

import base64
from io import BytesIO

from PIL import Image


# ---------------------------------------------------------------------------
# 1. Побудова вектора ознак із зображення
# ---------------------------------------------------------------------------

def build_feature_vector(image: Image.Image, grid_rows: int = 5, grid_cols: int = 5,
                          threshold: int = 128) -> list[int]:
    """
    Ділить зображення сіткою grid_rows x grid_cols і рахує, скільки "темних"
    (закрашених) пікселів потрапило в кожну комірку.

    image     — вже відкрите Pillow-зображення (Image.open(...))
    grid_rows — кількість рядків сітки (за завданням, напр. 5)
    grid_cols — кількість стовпців сітки (напр. 5, тоді вектор буде 25 координат)
    threshold — межа "темний/світлий" піксель (0-255). Піксель темніший за
                threshold вважається "намальованим".

    Повертає список цілих чисел довжиною grid_rows * grid_cols —
    це і є "абсолютний" (ненормований) вектор ознак Х із завдання.
    """
    # Переводимо в градації сірого — байдуже, чи прийшло кольорове зображення
    gray = image.convert("L")
    width, height = gray.size
    pixels = gray.load()

    # Розмір однієї комірки сітки в пікселях
    cell_width = width / grid_cols
    cell_height = height / grid_rows

    # Лічильник "закрашених" пікселів у кожній комірці, індексується як [рядок][стовпець]
    counts = [[0] * grid_cols for _ in range(grid_rows)]

    for y in range(height):
        row = int(y // cell_height)
        if row >= grid_rows:          # захист від похибки округлення на останньому рядку
            row = grid_rows - 1
        for x in range(width):
            col = int(x // cell_width)
            if col >= grid_cols:
                col = grid_cols - 1
            if pixels[x, y] < threshold:
                counts[row][col] += 1

    # "Розгортаємо" двовимірну сітку в один вектор (рядок за рядком)
    vector = [counts[r][c] for r in range(grid_rows) for c in range(grid_cols)]
    return vector


# ---------------------------------------------------------------------------
# 1а. Допоміжна функція — показати зображення у шаблоні без збереження на диск
# ---------------------------------------------------------------------------

def image_to_base64(image: Image.Image) -> str:
    buffer = BytesIO()
    image.convert("RGB").save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


# ---------------------------------------------------------------------------
# 2. Нормування вектора ознак
# ---------------------------------------------------------------------------

def normalize_vector(vector: list[float]) -> list[float]:
    """
    Нормує вектор ознак діленням кожної координати на суму всіх координат,
    щоб отримати відносні (а не абсолютні) частки закрашених пікселів
    у кожній області. Сума координат нормованого вектора дорівнює 1.

    Якщо вектор увесь з нулів (порожнє зображення) — повертаємо його як є,
    щоб уникнути ділення на нуль.
    """
    total = sum(vector)
    if total == 0:
        return [0.0] * len(vector)
    return [value / total for value in vector]


# ---------------------------------------------------------------------------
# 3. Міри відстані між векторами ознак
# ---------------------------------------------------------------------------

def euclidean_distance(x1: list[float], x2: list[float]) -> float:
    """Евклідова відстань: корінь із суми квадратів різниць координат."""
    return sum((a - b) ** 2 for a, b in zip(x1, x2)) ** 0.5


def manhattan_distance(x1: list[float], x2: list[float]) -> float:
    """Манхетенська відстань: сума модулів різниць координат."""
    return sum(abs(a - b) for a, b in zip(x1, x2))


def chebyshev_distance(x1: list[float], x2: list[float]) -> float:
    """Чебишевська відстань: максимальний із модулів різниць координат."""
    return max(abs(a - b) for a, b in zip(x1, x2))


# Словник для зручного вибору методу за назвою (використаємо у формі вибору варіанту норми)
DISTANCE_METRICS = {
    "euclidean": euclidean_distance,
    "chebyshev": chebyshev_distance,
    "manhattan": manhattan_distance,
}


# ---------------------------------------------------------------------------
# 4. Класифікація методом порівняння з еталоном (Завдання 2)
# ---------------------------------------------------------------------------

def classify_by_reference(unknown_vector: list[float], references: dict[str, list[float]],
                           metric: str = "euclidean") -> tuple[str, dict[str, float]]:
    """
    unknown_vector — нормований вектор ознак невідомого образу
    references     — словник {назва_класу: нормований_еталонний_вектор}
    metric          — ключ із DISTANCE_METRICS ("euclidean" / "chebyshev" / "manhattan")

    Повертає (назва_найближчого_класу, словник усіх відстаней) —
    другий елемент потрібен, щоб показати на екрані міри відповідності
    до КОЖНОГО еталону, як вимагає завдання.
    """
    distance_fn = DISTANCE_METRICS[metric]
    distances = {
        class_name: distance_fn(unknown_vector, ref_vector)
        for class_name, ref_vector in references.items()
    }
    best_class = min(distances, key=distances.get)
    return best_class, distances


# ---------------------------------------------------------------------------
# 5. Кластеризація за навчальною вибіркою (Завдання 3, метод "геометричних центрів")
# ---------------------------------------------------------------------------

def compute_cluster_center(training_vectors: list[list[float]]) -> list[float]:
    """
    Обчислює "геометричний центр" кластера — координата за координатою
    середнє арифметичне (математичне сподівання) векторів навчальної вибірки.
    Після обчислення центр кластера використовується так само, як еталон
    у classify_by_reference().
    """
    count = len(training_vectors)
    dimensions = len(training_vectors[0])
    center = []
    for i in range(dimensions):
        coord_sum = sum(vector[i] for vector in training_vectors)
        center.append(coord_sum / count)
    return center


# ---------------------------------------------------------------------------
# 6. Кластеризація методом ортогональних областей (Завдання 3, варіант 2)
# ---------------------------------------------------------------------------

def compute_orthogonal_region(training_vectors: list[list[float]]) -> tuple[list[float], list[float]]:
    """
    Для кожної координати знаходить мінімальне та максимальне значення
    серед усіх зразків навчальної вибірки. Це задає "прямокутну область"
    (ортогональну область) у просторі ознак, якій належить клас.

    Повертає (mins, maxs) — два списки однакової довжини з вектором.
    """
    dimensions = len(training_vectors[0])
    mins, maxs = [], []
    for i in range(dimensions):
        coord_values = [vector[i] for vector in training_vectors]
        mins.append(min(coord_values))
        maxs.append(max(coord_values))
    return mins, maxs


def belongs_to_region(vector: list[float], mins: list[float], maxs: list[float]) -> bool:
    """Перевіряє, чи всі координати vector потрапляють у діапазон [mins[i], maxs[i]]."""
    return all(mins[i] <= vector[i] <= maxs[i] for i in range(len(vector)))


def distance_to_region(vector: list[float], mins: list[float], maxs: list[float]) -> float:
    """
    "Відстань" вектора до ортогональної області.
    Якщо координата вектора вже всередині діапазону [mins[i], maxs[i]] —
    вона не додає нічого до відстані (внесок 0). Якщо вектор вийшов за межу
    діапазону — додається квадрат відстані до найближчої межі.
    В кінці, як і в Евклідовій відстані, беремо корінь із суми.

    Для вектора, що повністю лежить у межах області, ця функція поверне 0 —
    саме так ми відрізняємо "потрапив у клас" від "не потрапив".
    """
    total = 0.0
    for i, value in enumerate(vector):
        if value < mins[i]:
            total += (mins[i] - value) ** 2
        elif value > maxs[i]:
            total += (value - maxs[i]) ** 2
        # якщо mins[i] <= value <= maxs[i] — внесок дорівнює 0
    return total ** 0.5


def classify_by_orthogonal_regions(unknown_vector: list[float],
                                    regions: dict[str, tuple[list[float], list[float]]]
                                    ) -> tuple[str, dict[str, float]]:
    """
    Завдання 3, варіант 2 (метод ортогональних областей).

    unknown_vector — нормований вектор невідомого образу
    regions         — словник {назва_класу: (mins, maxs)}, отриманий із
                       compute_orthogonal_region() для кожного класу навчальної вибірки

    Якщо вектор потрапляє точно в одну область — переможе саме вона
    (її "відстань" буде 0, а в усіх інших — більша за 0).
    Якщо вектор не потрапив у жодну область (образ "на межі" класів) —
    обирається клас із найменшою відстанню до своєї області, це і є
    найбільш схожий клас навіть без точного влучення.
    """
    distances = {
        class_name: distance_to_region(unknown_vector, mins, maxs)
        for class_name, (mins, maxs) in regions.items()
    }
    best_class = min(distances, key=distances.get)
    return best_class, distances