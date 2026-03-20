from django.test import TestCase, Client
from django.contrib.auth.models import User, Group
from django.urls import reverse
from django.utils import timezone
from decimal import Decimal
from .models import Product, Supplier, Receipt, ReceiptItem, WriteOff, WriteOffItem


class MeatAccountingTests(TestCase):

    def setUp(self):
        self.client = Client()

        # Суперпользователь
        self.admin = User.objects.create_user(
            username='test_admin',
            password='Admin123!'
        )
        self.admin.is_superuser = True
        self.admin.save()

        # Поставщик
        self.supplier = Supplier.objects.create(
            name='ООО Тестовый поставщик',
            inn='1234567890',
            contact_person='Иванов И.И.',
            phone='+7-999-000-00-00'
        )

        # Продукция
        self.product = Product.objects.create(
            name='Говядина (тест)',
            category='beef',
            unit='кг',
            shelf_life_days=5
        )

    # TC-01: Авторизация
    def test_01_login_success(self):
        """TC-01: Успешный вход перенаправляет на дашборд"""
        response = self.client.post(reverse('login'), {
            'username': 'test_admin',
            'password': 'Admin123!'
        })
        self.assertRedirects(response, reverse('dashboard'))

    # TC-02: Создание прихода
    def test_02_receipt_create_and_stock_update(self):
        """TC-02: Приходная накладная создаётся, остаток обновляется"""
        self.client.login(username='test_admin', password='Admin123!')
        response = self.client.post(reverse('receipt_create'), {
            'date': '2025-03-01',
            'supplier': self.supplier.id,
            'items-TOTAL_FORMS': '1',
            'items-INITIAL_FORMS': '0',
            'items-MIN_NUM_FORMS': '0',
            'items-MAX_NUM_FORMS': '1000',
            'items-0-product': self.product.id,
            'items-0-quantity': '20.000',
            'items-0-expiry_date': '2025-03-10',
            'items-0-price_per_unit': '500.00',
            'items-0-DELETE': '',
        })
        self.assertRedirects(response, reverse('receipt_list'))
        self.assertEqual(Receipt.objects.count(), 1)
        self.assertEqual(self.product.get_stock(), Decimal('20.000'))

    # TC-03: Валидация списания
    def test_03_writeoff_exceeds_stock(self):
        """TC-03: Списание больше остатка — ошибка, запись не сохраняется"""
        self.client.login(username='test_admin', password='Admin123!')

        # Создаём приход 10 кг
        receipt = Receipt.objects.create(
            date='2025-03-01',
            supplier=self.supplier,
            responsible=self.admin
        )
        ReceiptItem.objects.create(
            receipt=receipt,
            product=self.product,
            quantity=Decimal('10.000'),
            expiry_date='2025-03-10',
            price_per_unit=Decimal('500.00')
        )

        # Пытаемся списать 999 кг
        response = self.client.post(reverse('writeoff_create'), {
            'date': '2025-03-05',
            'reason': 'production',
            'comment': 'Тест',
            'items-TOTAL_FORMS': '1',
            'items-INITIAL_FORMS': '0',
            'items-MIN_NUM_FORMS': '0',
            'items-MAX_NUM_FORMS': '1000',
            'items-0-product': self.product.id,
            'items-0-quantity': '999.000',
            'items-0-DELETE': '',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(WriteOff.objects.count(), 0)
        self.assertContains(response, 'недостаточно остатка')

    # TC-04: Истекающий срок
    def test_04_expiring_product_on_dashboard(self):
        """TC-04: Продукция со сроком <= 3 дней отображается в предупреждениях"""
        self.client.login(username='test_admin', password='Admin123!')

        receipt = Receipt.objects.create(
            date='2025-03-01',
            supplier=self.supplier,
            responsible=self.admin
        )
        today = timezone.now().date()
        ReceiptItem.objects.create(
            receipt=receipt,
            product=self.product,
            quantity=Decimal('10.000'),
            expiry_date=today + timezone.timedelta(days=2),
            price_per_unit=Decimal('500.00')
        )

        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertGreater(len(response.context['expiring']), 0)
        self.assertTrue(self.product.is_expiring())

    # TC-05: Разграничение прав
    def test_05_role_access_control(self):
        """TC-05: Кладовщик видит приходы, не видит списания и отчёт"""
        group = Group.objects.create(name='Кладовщик')
        kladovshik = User.objects.create_user(
            username='test_kladovshik',
            password='pass123'
        )
        kladovshik.groups.add(group)

        self.client.login(username='test_kladovshik', password='pass123')

        # Приходы — доступны
        self.assertEqual(
            self.client.get(reverse('receipt_list')).status_code, 200
        )
        # Списания — редирект на дашборд
        self.assertRedirects(
            self.client.get(reverse('writeoff_list')),
            reverse('dashboard')
        )
        # Отчёт — редирект на дашборд
        self.assertRedirects(
            self.client.get(reverse('stock_report')),
            reverse('dashboard')
        )