from django.contrib import admin
from .models import Product, Supplier, Receipt, ReceiptItem, WriteOff, WriteOffItem


class ReceiptItemInline(admin.TabularInline):
    model = ReceiptItem
    extra = 1


class WriteOffItemInline(admin.TabularInline):
    model = WriteOffItem
    extra = 1


@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):
    inlines = [ReceiptItemInline]
    list_display = ['id', 'date', 'supplier', 'responsible']
    date_hierarchy = 'date'


@admin.register(WriteOff)
class WriteOffAdmin(admin.ModelAdmin):
    inlines = [WriteOffItemInline]
    list_display = ['id', 'date', 'reason', 'responsible']
    list_filter = ['reason']
    date_hierarchy = 'date'


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'unit', 'shelf_life_days']
    list_filter = ['category']


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['name', 'inn', 'contact_person', 'phone']
