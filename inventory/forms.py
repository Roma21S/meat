from django import forms
from django.forms import inlineformset_factory
from .models import Receipt, ReceiptItem, WriteOff, WriteOffItem


class ReceiptForm(forms.ModelForm):
    class Meta:
        model = Receipt
        fields = ['date', 'supplier']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'supplier': forms.Select(attrs={'class': 'form-control'}),
        }


class ReceiptItemForm(forms.ModelForm):
    class Meta:
        model = ReceiptItem
        fields = ['product', 'quantity', 'expiry_date', 'price_per_unit']
        widgets = {
            'product':        forms.Select(attrs={'class': 'form-control'}),
            'quantity':       forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001'}),
            'expiry_date':    forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'price_per_unit': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }


ReceiptItemFormSet = inlineformset_factory(
    Receipt, ReceiptItem,
    form=ReceiptItemForm,
    extra=1,
    can_delete=True
)


class WriteOffForm(forms.ModelForm):
    class Meta:
        model = WriteOff
        fields = ['date', 'reason', 'comment']
        widgets = {
            'date':    forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'reason':  forms.Select(attrs={'class': 'form-control'}),
            'comment': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class WriteOffItemForm(forms.ModelForm):
    class Meta:
        model = WriteOffItem
        fields = ['product', 'quantity']
        widgets = {
            'product':  forms.Select(attrs={'class': 'form-control'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001'}),
        }


WriteOffItemFormSet = inlineformset_factory(
    WriteOff, WriteOffItem,
    form=WriteOffItemForm,
    extra=1,
    can_delete=True
)


class ReportForm(forms.Form):
    date_from = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        label='Период с'
    )
    date_to = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        label='по'
    )
