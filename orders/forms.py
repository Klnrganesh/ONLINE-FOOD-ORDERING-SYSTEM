import re

from django import forms

from .models import Order


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["full_name", "phone", "address", "payment_method"]
        widgets = {
            "full_name": forms.TextInput(
                attrs={"autocomplete": "name", "placeholder": "Your full name"}
            ),
            "phone": forms.TelInput(
                attrs={
                    "autocomplete": "tel",
                    "placeholder": "10-digit mobile number",
                    "inputmode": "numeric",
                    "pattern": "[6-9][0-9]{9}",
                    "title": "Enter a valid 10-digit Indian mobile number.",
                }
            ),
            "address": forms.Textarea(
                attrs={
                    "autocomplete": "street-address",
                    "rows": 3,
                    "placeholder": "House, street, area and delivery instructions",
                    "minlength": 10,
                }
            ),
        }

    def clean_phone(self):
        phone = re.sub(r"[\s+-]", "", self.cleaned_data["phone"])
        if not re.fullmatch(r"[6-9]\d{9}", phone):
            raise forms.ValidationError("Enter a valid 10-digit Indian mobile number.")
        return phone

    def clean_address(self):
        address = self.cleaned_data["address"].strip()
        if len(address) < 10:
            raise forms.ValidationError("Enter a complete delivery address.")
        return address
