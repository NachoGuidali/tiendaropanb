from django.urls import path
from . import views

urlpatterns = [
    path('registro/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('perfil/', views.profile_view, name='profile'),
    path('mis-pedidos/', views.order_history, name='order_history'),
    path('mis-pedidos/<str:order_number>/', views.order_detail_account, name='order_detail_account'),
]
