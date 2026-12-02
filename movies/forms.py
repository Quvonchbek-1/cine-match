from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Review


class SignUpForm(UserCreationForm):
    email = forms.EmailField(label="Email", required=False)

    class Meta:
        model = User
        fields = ["username", "email"]
        labels = {"username": "Foydalanuvchi nomi"}


class ReviewForm(forms.ModelForm):
    rating = forms.TypedChoiceField(
        label="Bahoyingiz", coerce=int, choices=[(i, str(i)) for i in range(10, 0, -1)]
    )

    class Meta:
        model = Review
        fields = ["rating", "text"]
        widgets = {"text": forms.Textarea(attrs={"rows": 4, "placeholder": "Film haqida fikringiz (ixtiyoriy)"})}
