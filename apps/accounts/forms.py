"""Forms for parent authentication and child management."""

from datetime import date

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.utils.translation import gettext_lazy as _

from .models import Child, ParentUser

INPUT_CSS = (
    "w-full rounded-xl border-2 border-slate-300 bg-white px-4 py-3.5 "
    "text-lg text-slate-900 focus:border-emerald-600 focus:outline-none"
)


class ParentSignupForm(UserCreationForm):
    """Simple email + password signup form for parents."""

    email = forms.EmailField(
        label=_("Email address"),
        widget=forms.EmailInput(
            attrs={
                "class": INPUT_CSS,
                "placeholder": "parent@example.com",
                "autocomplete": "email",
            }
        ),
    )

    class Meta:
        model = ParentUser
        fields = ("email",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].widget.attrs.update(
            {
                "class": INPUT_CSS,
                "placeholder": _("Create a password (min 8 characters)"),
                "autocomplete": "new-password",
            }
        )
        self.fields["password2"].widget.attrs.update(
            {
                "class": INPUT_CSS,
                "placeholder": _("Type password again"),
                "autocomplete": "new-password",
            }
        )


class ParentLoginForm(AuthenticationForm):
    """Email + password login form with large touch-friendly inputs."""

    username = forms.EmailField(
        label=_("Email address"),
        widget=forms.EmailInput(
            attrs={
                "class": INPUT_CSS,
                "placeholder": "parent@example.com",
                "autocomplete": "email",
            }
        ),
    )
    password = forms.CharField(
        label=_("Password"),
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": INPUT_CSS,
                "placeholder": _("Enter your password"),
                "autocomplete": "current-password",
            }
        ),
    )


class ChildForm(forms.ModelForm):
    """Form to add or edit a child profile."""

    class Meta:
        model = Child
        fields = ("name", "date_of_birth", "gender")
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": INPUT_CSS,
                    "placeholder": _("e.g., Aarav or Diya"),
                }
            ),
            "date_of_birth": forms.DateInput(
                attrs={
                    "class": INPUT_CSS,
                    "type": "date",
                }
            ),
            "gender": forms.Select(
                attrs={
                    "class": INPUT_CSS,
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["date_of_birth"].widget.attrs["max"] = (
            date.today().isoformat()
        )

    def clean_date_of_birth(self):
        dob = self.cleaned_data["date_of_birth"]
        if dob > date.today():
            raise forms.ValidationError(
                _("Date of birth cannot be in the future.")
            )
        return dob
