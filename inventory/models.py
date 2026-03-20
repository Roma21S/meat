from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Supplier(models.Model):
    name = models.CharField(max_length=200, verbose_name='Название')
    inn = models.CharField(max_length=12, unique=True, verbose_name='ИНН')
    contact_person = models.CharField(max_length=200, verbose_name='Контактное лицо')
    phone = models.CharField(max_length=20, verbose_name='Телефон')

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Поставщик'
        verbose_name_plural = 'Поставщики'


class Product(models.Model):
    CATEGORY_CHOICES = [
        ('beef',    'Говядина'),
        ('pork',    'Свинина'),
        ('chicken', 'Курица'),
        ('other',   'Прочее'),
    ]
    name = models.CharField(max_length=200, verbose_name='Наименование')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, verbose_name='Категория')
    unit = models.CharField(max_length=20, verbose_name='Ед. измерения')
    shelf_life_days = models.PositiveIntegerField(verbose_name='Срок хранения (дней)')

    def get_stock(self):
        from django.db.models import Sum
        received = ReceiptItem.objects.filter(
            product=self).aggregate(s=Sum('quantity'))['s'] or 0
        written = WriteOffItem.objects.filter(
            product=self).aggregate(s=Sum('quantity'))['s'] or 0
        return received - written

    def is_expiring(self):
        today = timezone.now().date()
        return ReceiptItem.objects.filter(
            product=self,
            expiry_date__lte=today + timezone.timedelta(days=3),
            expiry_date__gte=today
        ).exists()

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Продукция'
        verbose_name_plural = 'Продукция'


class Receipt(models.Model):
    date = models.DateField(verbose_name='Дата')
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, verbose_name='Поставщик')
    responsible = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='Ответственный')

    def get_total(self):
        return sum(item.get_subtotal() for item in self.items.all())

    def __str__(self):
        return f'Приход №{self.id} от {self.date}'

    class Meta:
        verbose_name = 'Приходная накладная'
        verbose_name_plural = 'Приходные накладные'


class ReceiptItem(models.Model):
    receipt = models.ForeignKey(Receipt, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name='Продукция')
    quantity = models.DecimalField(max_digits=10, decimal_places=3, verbose_name='Количество')
    expiry_date = models.DateField(verbose_name='Срок годности')
    price_per_unit = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Цена за единицу')

    def get_subtotal(self):
        return self.quantity * self.price_per_unit

    class Meta:
        verbose_name = 'Позиция прихода'
        verbose_name_plural = 'Позиции прихода'


class WriteOff(models.Model):
    REASON_CHOICES = [
        ('production', 'Использование в производстве'),
        ('spoilage',   'Порча'),
        ('expired',    'Истёк срок годности'),
    ]
    date = models.DateField(verbose_name='Дата')
    reason = models.CharField(max_length=20, choices=REASON_CHOICES, verbose_name='Причина')
    comment = models.TextField(blank=True, verbose_name='Комментарий')
    responsible = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='Ответственный')

    def __str__(self):
        return f'Списание №{self.id} от {self.date}'

    class Meta:
        verbose_name = 'Акт списания'
        verbose_name_plural = 'Акты списания'


class WriteOffItem(models.Model):
    writeoff = models.ForeignKey(WriteOff, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name='Продукция')
    quantity = models.DecimalField(max_digits=10, decimal_places=3, verbose_name='Количество')

    def check_stock(self):
        return self.quantity <= self.product.get_stock()

    class Meta:
        verbose_name = 'Позиция списания'
        verbose_name_plural = 'Позиции списания'
