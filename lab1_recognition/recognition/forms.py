from django import forms
from .fields import MultipleFileField, MultipleFileInput

# Варіанти норми (відстані) — використовуються у формах для Завдань 2 і 3
METRIC_CHOICES = [
    ("euclidean", "Евклідова"),
    ("chebyshev", "Чебишевська"),
    ("manhattan", "Манхетенська"),
]

# Варіанти кластерного аналізу — використовуються у формі Завдання 3
CLUSTER_METHOD_CHOICES = [
    ("center", "Геометричні центри кластерів"),
    ("region", "Ортогональні області (мін/макс)"),
]


class GridMixin(forms.Form):
    """
    Спільні поля розміру сітки — щоб не дублювати їх у кожній формі.
    Від сітки залежить довжина вектора ознак (grid_rows * grid_cols).
    """
    grid_rows = forms.IntegerField(
        label="Рядків сітки", initial=5, min_value=1, max_value=20,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )
    grid_cols = forms.IntegerField(
        label="Стовпців сітки", initial=5, min_value=1, max_value=20,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )


# ---------------------------------------------------------------------------
# Завдання 1 — побудова вектора ознак для одного зображення
# ---------------------------------------------------------------------------

class FeatureVectorForm(GridMixin):
    image = forms.ImageField(
        label="Зображення (bmp/png)",
        widget=forms.ClearableFileInput(attrs={"class": "form-control"}),
    )


# ---------------------------------------------------------------------------
# Завдання 2 — розпізнавання методом порівняння з еталоном
# ---------------------------------------------------------------------------

class ReferenceSetupForm(GridMixin):
    """
    Введення 3-4 еталонних образів. Четвертий клас необов'язковий
    (required=False) — так і задано у методичці: "для 3-4 класів".
    """
    class1_name = forms.CharField(
        label="Назва класу 1", initial="Клас 1",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    class1_image = forms.ImageField(
        label="Еталон класу 1",
        widget=forms.ClearableFileInput(attrs={"class": "form-control"}),
    )

    class2_name = forms.CharField(
        label="Назва класу 2", initial="Клас 2",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    class2_image = forms.ImageField(
        label="Еталон класу 2",
        widget=forms.ClearableFileInput(attrs={"class": "form-control"}),
    )

    class3_name = forms.CharField(
        label="Назва класу 3", initial="Клас 3",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    class3_image = forms.ImageField(
        label="Еталон класу 3",
        widget=forms.ClearableFileInput(attrs={"class": "form-control"}),
    )

    class4_name = forms.CharField(
        label="Назва класу 4", initial="Клас 4", required=False,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    class4_image = forms.ImageField(
        label="Еталон класу 4 (необов'язково)", required=False,
        widget=forms.ClearableFileInput(attrs={"class": "form-control"}),
    )


class ClassifyReferenceForm(forms.Form):
    image = forms.ImageField(
        label="Невідоме зображення",
        widget=forms.ClearableFileInput(attrs={"class": "form-control"}),
    )
    metric = forms.ChoiceField(
        label="Варіант норми", choices=METRIC_CHOICES, initial="euclidean",
        widget=forms.Select(attrs={"class": "form-select"}),
    )


# ---------------------------------------------------------------------------
# Завдання 3 — розпізнавання з навчанням (кластеризація)
# ---------------------------------------------------------------------------

class TrainingSetupForm(GridMixin):
    """
    Введення навчальної вибірки для трьох класів (по кілька зображень
    на клас) + вибір методу кластерного аналізу.
    """
    class1_name = forms.CharField(
        label="Назва класу 1", initial="Клас 1",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    class1_images = MultipleFileField(
        label="Навчальні зображення класу 1",
        widget=MultipleFileInput(attrs={"class": "form-control"}),
    )

    class2_name = forms.CharField(
        label="Назва класу 2", initial="Клас 2",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    class2_images = MultipleFileField(
        label="Навчальні зображення класу 2",
        widget=MultipleFileInput(attrs={"class": "form-control"}),
    )

    class3_name = forms.CharField(
        label="Назва класу 3", initial="Клас 3",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    class3_images = MultipleFileField(
        label="Навчальні зображення класу 3",
        widget=MultipleFileInput(attrs={"class": "form-control"}),
    )

    cluster_method = forms.ChoiceField(
        label="Метод кластерного аналізу",
        choices=CLUSTER_METHOD_CHOICES,
        widget=forms.RadioSelect,
        initial="center",
    )


class ClassifyTrainingForm(forms.Form):
    image = forms.ImageField(
        label="Невідоме зображення",
        widget=forms.ClearableFileInput(attrs={"class": "form-control"}),
    )