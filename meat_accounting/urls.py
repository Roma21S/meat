from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from inventory import views

urlpatterns = [
    path('admin/', admin.site.urls),

    # Авторизация
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Дашборд
    path('', views.dashboard, name='dashboard'),

    # Приходные накладные
    path('receipts/', views.receipt_list, name='receipt_list'),
    path('receipts/new/', views.receipt_create, name='receipt_create'),

    # Акты списания
    path('writeoffs/', views.writeoff_list, name='writeoff_list'),
    path('writeoffs/new/', views.writeoff_create, name='writeoff_create'),

    # Отчёт
    path('report/', views.stock_report, name='stock_report'),
]
