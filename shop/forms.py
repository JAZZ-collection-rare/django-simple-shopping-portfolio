from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.validators import RegexValidator

from .models import Order, Ticket


class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["first_name", "last_name", "email", "age", "content"]
        labels = {
            "first_name": "First name",
            "last_name": "Last name",
        }
        widgets = {
            "first_name": forms.TextInput(attrs={"placeholder": "First name"}),
            "last_name": forms.TextInput(attrs={"placeholder": "Last name"}),
            "email": forms.EmailInput(attrs={"placeholder": "name@example.com"}),
            "content": forms.Textarea(attrs={"rows": 6, "placeholder": "How can we help?"}),
        }
        error_messages = {
            "age": {
                "min_value": "You must be at least 18 years old.",
                "max_value": "Please enter a valid age.",
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = f"{css} form-control".strip()
        # IntegerField overrides min/max with its own range, so set them afterwards.
        self.fields["age"].widget.attrs.update({"min": 18, "max": 100})

    def full_clean(self):
        super().full_clean()
        # Highlight invalid inputs with Bootstrap's red border.
        for name in self.errors:
            if name in self.fields:
                widget = self.fields[name].widget
                widget.attrs["class"] = f'{widget.attrs.get("class", "")} is-invalid'.strip()


class BootstrapMixin:
    def _style_fields(self):
        for field in self.fields.values():
            css = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = f"{css} form-control".strip()


class SignUpForm(BootstrapMixin, UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()

    def clean_email(self):
        email = self.cleaned_data["email"]
        if get_user_model().objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email


class LoginForm(BootstrapMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["full_name", "phone", "address", "city", "postal_code", "payment_method"]
        widgets = {
            "address": forms.Textarea(attrs={"rows": 3}),
            "payment_method": forms.RadioSelect(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name != "payment_method":
                css = field.widget.attrs.get("class", "")
                field.widget.attrs["class"] = f"{css} form-control".strip()
        self.fields["phone"].validators.append(
            RegexValidator(r"^[0-9+\-\s]{7,20}$", "Enter a valid phone number.")
        )
