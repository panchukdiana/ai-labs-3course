"""
urls.py (застосунку recognition) — маршрути для всіх сторінок.
Цей файл потрібно підключити в головному recognition_project/urls.py
(див. пояснення нижче).
"""

from django.urls import path
from . import views

app_name = "recognition"

urlpatterns = [
    path("", views.home, name="home"),

    # Завдання 1
    path("vector/", views.feature_vector_view, name="feature_vector"),

    # Завдання 2
    path("reference/setup/", views.setup_references, name="setup_references"),
    path("reference/classify/", views.classify_reference, name="classify_reference"),

    # Завдання 3
    path("training/setup/", views.setup_training, name="setup_training"),
    path("training/classify/", views.classify_training, name="classify_training"),
]