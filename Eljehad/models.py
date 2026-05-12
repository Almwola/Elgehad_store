from django.db import models
from django.utils import timezone

class Category(models.Model):
    name = models.CharField(max_length=50, verbose_name="اسم التصنيف")
    color = models.CharField(max_length=10, blank=True, null=True, verbose_name="اللون")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "تصنيف"
        verbose_name_plural = "التصنيفات"

class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, verbose_name="التصنيف")
    material = models.CharField(max_length=20, verbose_name="المادة")

    def __str__(self):
        return f"{self.material} - {self.category.name}"

    class Meta:
        verbose_name = "منتج"
        verbose_name_plural = "المنتجات"

class ProductVariant(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants', verbose_name="المنتج الأصلي")
    company_name = models.CharField(max_length=30, verbose_name="اسم الشركة")
    size = models.CharField(max_length=20, verbose_name="الحجم/الوزن")
    buy_cost = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="سعر الشراء")
    sell_cost = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="سعر البيع")
    minimal_value = models.IntegerField(default=0, verbose_name="الحد الأدنى للمخزون")
    quantity = models.IntegerField(default=0, verbose_name="الكمية الحالية")

    def __str__(self):
        return f"{self.product.material} - {self.company_name} - {self.size}"

    class Meta:
        verbose_name = "موديل المنتج"
        verbose_name_plural = "موديلات المنتجات"

class Receipt(models.Model):
    date_sell = models.DateTimeField    (default=timezone.now, verbose_name="تاريخ البيع")
    discount = models.IntegerField(default=0, verbose_name="الخصم")
    totalcost = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="التكلفة الإجمالية")
    totalnp = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="صافي الربح")

    def __str__(self):
        return f"فاتورة رقم {self.id}"

    class Meta:
        verbose_name = "فاتورة"
        verbose_name_plural = "الفواتير"

class ReceiptItem(models.Model):
    receipt = models.ForeignKey(Receipt, on_delete=models.CASCADE, related_name='items', verbose_name="الفاتورة")
    productvariant = models.ForeignKey(ProductVariant, on_delete=models.CASCADE, verbose_name="المنتج المباع")
    quantity = models.IntegerField(verbose_name="الكمية")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="سعر البيع (للوحدة)")
    cost = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="سعر الشراء (للوحدة)")
    
    # حقول محسوبة (للحفظ في قاعدة البيانات كما طلبت في الـ SQL)
    total = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="الإجمالي")
    profit = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="الربح")

    def save(self, *args, **kwargs):
        # حساب الإجمالي والربح تلقائياً عند الحفظ
        self.total = self.quantity * self.price
        self.profit = (self.price - self.cost) * self.quantity
        super().save(*args, **kwargs)

    def __str__(self):
        return f"عنصر في الفاتورة {self.receipt.id}"

    class Meta:
        verbose_name = "عنصر فاتورة"
        verbose_name_plural = "عناصر الفواتير"



class Debt(models.Model):
    debtor_name = models.CharField("اسم المدين", max_length=100)
    amount = models.DecimalField("قيمة الدين", max_digits=10, decimal_places=2)
    date_added = models.DateTimeField("تاريخ الإضافة", auto_now_add=True)
    date_modified = models.DateTimeField("تاريخ التعديل", auto_now=True)
    
    def __str__(self):
        return f"{self.debtor_name} - {self.amount} ج"