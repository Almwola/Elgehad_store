from django.contrib import admin
from .models import *


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1

class ProductAdmin(admin.ModelAdmin):
    inlines = [ProductVariantInline]
    list_display = ('material', 'category')

class ReceiptItemInline(admin.TabularInline):
    model = ReceiptItem
    extra = 1
    readonly_fields = ('total', 'profit')

class ReceiptAdmin(admin.ModelAdmin):
    inlines = [ReceiptItemInline]
    list_display = ('id', 'date_sell', 'totalcost', 'totalnp')

admin.site.register(Category)
admin.site.register(Product, ProductAdmin)
admin.site.register(ProductVariant)
admin.site.register(Receipt, ReceiptAdmin)
admin.site.register(ReceiptItem)