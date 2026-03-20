from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum
from django.utils import timezone
from .models import Product, Receipt, ReceiptItem, WriteOff, WriteOffItem
from .forms import (ReceiptForm, ReceiptItemFormSet, WriteOffForm, WriteOffItemFormSet, ReportForm)


# ===== Проверки ролей =====

def is_admin(user):
    return user.groups.filter(name='Администратор').exists() or user.is_superuser

def is_manager(user):
    return user.groups.filter(name='Менеджер смены').exists() or is_admin(user)

def is_kladovshik(user):
    return user.groups.filter(name='Кладовщик').exists() or is_admin(user)


# ===== Дашборд — доступен всем авторизованным =====

@login_required
def dashboard(request):
    today    = timezone.now().date()
    expiring = ReceiptItem.objects.filter(
        expiry_date__lte=today + timezone.timedelta(days=3),
        expiry_date__gte=today
    ).select_related('product')
    products         = Product.objects.all()
    stock            = [{'product': p, 'stock': p.get_stock()} for p in products]
    recent_receipts  = Receipt.objects.order_by('-date')[:5]
    recent_writeoffs = WriteOff.objects.order_by('-date')[:5]
    return render(request, 'dashboard.html', {
        'expiring':         expiring,
        'stock':            stock,
        'recent_receipts':  recent_receipts,
        'recent_writeoffs': recent_writeoffs,
    })


# ===== Приходы — только кладовщик и администратор =====

@login_required
def receipt_list(request):
    if not is_kladovshik(request.user):
        messages.error(request, 'У вас нет доступа к этому разделу.')
        return redirect('dashboard')
    receipts = Receipt.objects.select_related(
        'supplier', 'responsible').order_by('-date')
    return render(request, 'receipts/list.html', {'receipts': receipts})


@login_required
def receipt_create(request):
    if not is_kladovshik(request.user):
        messages.error(request, 'У вас нет доступа к этому разделу.')
        return redirect('dashboard')
    if request.method == 'POST':
        form    = ReceiptForm(request.POST)
        formset = ReceiptItemFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            receipt             = form.save(commit=False)
            receipt.responsible = request.user
            receipt.save()
            formset.instance = receipt
            formset.save()
            messages.success(request, 'Приходная накладная успешно оформлена.')
            return redirect('receipt_list')
    else:
        form    = ReceiptForm()
        formset = ReceiptItemFormSet()
    return render(request, 'receipts/create.html',
                  {'form': form, 'formset': formset})


# ===== Списания — только менеджер смены и администратор =====

@login_required
def writeoff_list(request):
    if not is_manager(request.user):
        messages.error(request, 'У вас нет доступа к этому разделу.')
        return redirect('dashboard')
    writeoffs = WriteOff.objects.select_related(
        'responsible').order_by('-date')
    return render(request, 'writeoffs/list.html', {'writeoffs': writeoffs})


@login_required
def writeoff_create(request):
    if not is_manager(request.user):
        messages.error(request, 'У вас нет доступа к этому разделу.')
        return redirect('dashboard')
    if request.method == 'POST':
        form    = WriteOffForm(request.POST)
        formset = WriteOffItemFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            writeoff             = form.save(commit=False)
            writeoff.responsible = request.user
            errors = []
            for item_form in formset:
                if item_form.cleaned_data and not item_form.cleaned_data.get('DELETE'):
                    product  = item_form.cleaned_data['product']
                    quantity = item_form.cleaned_data['quantity']
                    if quantity > product.get_stock():
                        errors.append(
                            f'{product.name}: недостаточно остатка '
                            f'(доступно {product.get_stock()} {product.unit})'
                        )
            if not errors:
                writeoff.save()
                formset.instance = writeoff
                formset.save()
                messages.success(request, 'Акт списания успешно оформлен.')
                return redirect('writeoff_list')
            return render(request, 'writeoffs/create.html',
                          {'form': form, 'formset': formset, 'errors': errors})
    else:
        form    = WriteOffForm()
        formset = WriteOffItemFormSet()
    return render(request, 'writeoffs/create.html',
                  {'form': form, 'formset': formset})


# ===== Отчёт — только администратор =====

@login_required
def stock_report(request):
    if not is_admin(request.user):
        messages.error(request, 'У вас нет доступа к этому разделу.')
        return redirect('dashboard')
    report    = []
    form      = ReportForm(request.GET or None)
    date_from = date_to = None
    if form.is_valid():
        date_from = form.cleaned_data['date_from']
        date_to   = form.cleaned_data['date_to']
        for product in Product.objects.all():
            received = ReceiptItem.objects.filter(
                product=product,
                receipt__date__range=[date_from, date_to]
            ).aggregate(s=Sum('quantity'))['s'] or 0
            written = WriteOffItem.objects.filter(
                product=product,
                writeoff__date__range=[date_from, date_to]
            ).aggregate(s=Sum('quantity'))['s'] or 0
            report.append({
                'product':  product,
                'received': received,
                'written':  written,
                'stock':    product.get_stock(),
            })
    return render(request, 'reports/stock_report.html', {
        'form':      form,
        'report':    report,
        'date_from': date_from,
        'date_to':   date_to,
    })
