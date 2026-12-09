"""
views.py — логіка сторінок. Дані між кроками (еталони, навчальна вибірка,
а тепер і останній показаний результат) зберігаються в сесії
(request.session), тому окрема база даних не потрібна.

"""

from PIL import Image

from django.shortcuts import render, redirect

from . import utils
from .forms import (
    FeatureVectorForm,
    ReferenceSetupForm,
    ClassifyReferenceForm,
    TrainingSetupForm,
    ClassifyTrainingForm,
)


def home(request):
    """Головна сторінка — просто навігація до трьох завдань."""
    return render(request, "recognition/home.html")


# ---------------------------------------------------------------------------
# Завдання 1
# ---------------------------------------------------------------------------

def feature_vector_view(request):
    context = {"form": FeatureVectorForm()}

    if request.method == "POST":
        form = FeatureVectorForm(request.POST, request.FILES)
        context["form"] = form
        if form.is_valid():
            rows = form.cleaned_data["grid_rows"]
            cols = form.cleaned_data["grid_cols"]

            image = Image.open(form.cleaned_data["image"])
            vector = utils.build_feature_vector(image, rows, cols)
            normalized = utils.normalize_vector(vector)

            context.update({
                "image_base64": utils.image_to_base64(image),
                "vector": vector,
                "normalized": [round(v, 4) for v in normalized],
                "grid_rows": rows,
                "grid_cols": cols,
            })

    return render(request, "recognition/task1_vector.html", context)


# ---------------------------------------------------------------------------
# Завдання 2 — порівняння з еталоном
# ---------------------------------------------------------------------------

def _extract_reference_classes(cleaned_data):
    """
    Дістає з форми ReferenceSetupForm список (назва_класу, файл_зображення),
    пропускаючи необов'язковий 4-й клас, якщо його не заповнили.
    """
    classes = []
    for i in (1, 2, 3, 4):
        name = cleaned_data.get(f"class{i}_name")
        image_file = cleaned_data.get(f"class{i}_image")
        if image_file:
            classes.append((name, image_file))
    return classes


def setup_references(request):
    if request.method == "POST":
        form = ReferenceSetupForm(request.POST, request.FILES)
        if form.is_valid():
            rows = form.cleaned_data["grid_rows"]
            cols = form.cleaned_data["grid_cols"]

            references = {}
            preview_rows = []
            for name, image_file in _extract_reference_classes(form.cleaned_data):
                image = Image.open(image_file)
                vector = utils.build_feature_vector(image, rows, cols)
                normalized = utils.normalize_vector(vector)
                references[name] = normalized
                preview_rows.append({
                    "name": name,
                    "image_base64": utils.image_to_base64(image),
                    "vector": vector,
                    "normalized": [round(v, 4) for v in normalized],
                })

            request.session["task2_grid"] = {"rows": rows, "cols": cols}
            request.session["task2_references"] = references
            request.session["task2_preview"] = preview_rows

            # PRG: редирект замість прямого render() — далі йде звичайний GET.
            return redirect("recognition:setup_references")
        # якщо форма невалідна — просто показуємо її нижче з помилками
    else:
        form = ReferenceSetupForm()

    context = {
        "form": form,
        "preview_rows": request.session.get("task2_preview"),
        "saved": "task2_preview" in request.session,
    }
    return render(request, "recognition/task2_setup.html", context)


def classify_reference(request):
    references = request.session.get("task2_references")
    context = {"references_ready": bool(references)}

    if request.method == "POST" and references:
        form = ClassifyReferenceForm(request.POST, request.FILES)
        if form.is_valid():
            grid = request.session["task2_grid"]
            metric = form.cleaned_data["metric"]

            image = Image.open(form.cleaned_data["image"])
            vector = utils.build_feature_vector(image, grid["rows"], grid["cols"])
            normalized = utils.normalize_vector(vector)

            best_class, distances = utils.classify_by_reference(normalized, references, metric)

            request.session["task2_last_result"] = {
                "image_base64": utils.image_to_base64(image),
                "vector": vector,
                "normalized": [round(v, 4) for v in normalized],
                "best_class": best_class,
                "distances": {name: round(d, 4) for name, d in distances.items()},
                "metric_label": dict(form.fields["metric"].choices)[metric],
            }
            return redirect("recognition:classify_reference")
        context["form"] = form
    else:
        context["form"] = ClassifyReferenceForm()

    last_result = request.session.get("task2_last_result")
    if last_result:
        context.update(last_result)

    return render(request, "recognition/task2_classify.html", context)


# ---------------------------------------------------------------------------
# Завдання 3 — розпізнавання з навчанням
# ---------------------------------------------------------------------------

def setup_training(request):
    if request.method == "POST":
        form = TrainingSetupForm(request.POST, request.FILES)
        if form.is_valid():
            rows = form.cleaned_data["grid_rows"]
            cols = form.cleaned_data["grid_cols"]
            method = form.cleaned_data["cluster_method"]

            clusters = {}
            stats_rows = []
            for i in (1, 2, 3):
                name = form.cleaned_data[f"class{i}_name"]
                image_files = form.cleaned_data[f"class{i}_images"]

                training_vectors = []
                for image_file in image_files:
                    image = Image.open(image_file)
                    vector = utils.build_feature_vector(image, rows, cols)
                    training_vectors.append(utils.normalize_vector(vector))

                if method == "center":
                    center = utils.compute_cluster_center(training_vectors)
                    # Приводимо до явних float про всяк випадок
                    center_list = [float(v) for v in center]
                    clusters[name] = {"type": "center", "value": center_list}
                    stats_rows.append({
                        "name": name,
                        "sample_count": len(training_vectors),
                        "params": [("Центр кластера", [round(v, 4) for v in center_list])],
                    })
                else:  # method == "region"
                    mins, maxs = utils.compute_orthogonal_region(training_vectors)
                    mins_list = [float(v) for v in mins]
                    maxs_list = [float(v) for v in maxs]
                    clusters[name] = {"type": "region", "mins": mins_list, "maxs": maxs_list}
                    stats_rows.append({
                        "name": name,
                        "sample_count": len(training_vectors),
                        "params": [
                            ("Мінімуми", [round(v, 4) for v in mins_list]),
                            ("Максимуми", [round(v, 4) for v in maxs_list]),
                        ],
                    })

            request.session["task3_grid"] = {"rows": rows, "cols": cols}
            request.session["task3_clusters"] = clusters
            request.session["task3_method"] = method
            request.session["task3_stats_rows"] = stats_rows
            request.session["task3_method_label"] = dict(form.fields["cluster_method"].choices)[method]

            # Явно вказуємо Django, що сесія змінена і її ПОТРІБНО зберегти
            request.session.modified = True

            # PRG: редирект замість прямого render().
            return redirect("recognition:setup_training")
    else:
        form = TrainingSetupForm()

    context = {
        "form": form,
        "stats_rows": request.session.get("task3_stats_rows"),
        "method_label": request.session.get("task3_method_label"),
        "saved": "task3_stats_rows" in request.session,
    }
    return render(request, "recognition/task3_setup.html", context)

def classify_training(request):
    clusters = request.session.get("task3_clusters")
    method = request.session.get("task3_method")
    context = {"clusters_ready": bool(clusters)}

    if request.method == "POST" and clusters:
        form = ClassifyTrainingForm(request.POST, request.FILES)
        if form.is_valid():
            grid = request.session["task3_grid"]
            image = Image.open(form.cleaned_data["image"])
            vector = utils.build_feature_vector(image, grid["rows"], grid["cols"])
            normalized = utils.normalize_vector(vector)

            if method == "center":
                # За методичкою для методу геометричних центрів
                # використовується саме евклідова міра.
                references = {name: data["value"] for name, data in clusters.items()}
                best_class, distances = utils.classify_by_reference(normalized, references, "euclidean")
                result_rows = [
                    {"name": name, "distance": round(d, 4), "belongs": None}
                    for name, d in distances.items()
                ]
            else:
                regions = {name: (data["mins"], data["maxs"]) for name, data in clusters.items()}
                best_class, distances = utils.classify_by_orthogonal_regions(normalized, regions)
                result_rows = [
                    {
                        "name": name,
                        "distance": round(d, 4),
                        "belongs": utils.belongs_to_region(
                            normalized, clusters[name]["mins"], clusters[name]["maxs"]
                        ),
                    }
                    for name, d in distances.items()
                ]

            request.session["task3_last_result"] = {
                "image_base64": utils.image_to_base64(image),
                "vector": vector,
                "normalized": [round(v, 4) for v in normalized],
                "best_class": best_class,
                "result_rows": result_rows,
                "method": method,
            }
            return redirect("recognition:classify_training")
        context["form"] = form
    else:
        context["form"] = ClassifyTrainingForm()

    last_result = request.session.get("task3_last_result")
    if last_result:
        context.update(last_result)

    return render(request, "recognition/task3_classify.html", context)