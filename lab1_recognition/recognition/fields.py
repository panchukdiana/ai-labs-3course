"""
fields.py — допоміжне поле форми, якого немає "з коробки" в Django:
можливість завантажити ОДРАЗУ КІЛЬКА файлів через одне поле форми.
Потрібно для Завдання 3, де для кожного класу вводиться серія
навчальних зображень (напр. 10 штук), а не одне.

Це стандартний прийом, рекомендований у документації Django.
"""

from django import forms


class MultipleFileInput(forms.ClearableFileInput):
    # Ця властивість дозволяє HTML-атрибут "multiple" на <input type="file">
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            result = [single_file_clean(item, initial) for item in data]
        else:
            result = [single_file_clean(data, initial)]
        return result