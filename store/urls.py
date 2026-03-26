from django.urls import path
from . import views

urlpatterns = [
    # Public store
    path('', views.home, name='home'),
    path('productos/', views.product_list, name='product_list'),
    path('producto/<slug:slug>/', views.product_detail, name='product_detail'),
    path('api/variant-stock/', views.get_variant_stock, name='get_variant_stock'),

    # Cart
    path('carrito/', views.cart_detail, name='cart_detail'),
    path('carrito/anadir/', views.cart_add, name='cart_add'),
    path('carrito/actualizar/', views.cart_update, name='cart_update'),
    path('carrito/eliminar/', views.cart_remove, name='cart_remove'),
    path('carrito/vaciar/', views.cart_clear, name='cart_clear'),

    # Checkout & Orders
    path('pago/', views.checkout, name='checkout'),
    path('pedido/<str:order_number>/exito/', views.order_success, name='order_success'),
    path('pedido/<str:order_number>/', views.order_detail, name='order_detail'),

    # Custom Admin (Gestion)
    path('gestion/', views.admin_dashboard, name='admin_dashboard'),
    path('gestion/productos/', views.admin_product_list, name='admin_product_list'),
    path('gestion/productos/nuevo/', views.admin_product_add, name='admin_product_add'),
    path('gestion/productos/<int:pk>/editar/', views.admin_product_edit, name='admin_product_edit'),
    path('gestion/productos/<int:pk>/eliminar/', views.admin_product_delete, name='admin_product_delete'),
    path('gestion/productos/imagen/<int:pk>/eliminar/', views.admin_product_image_delete, name='admin_product_image_delete'),
    path('gestion/importar/', views.admin_import_excel, name='admin_import_excel'),
    path('gestion/plantilla-excel/', views.admin_excel_template, name='admin_excel_template'),
    path('gestion/pedidos/', views.admin_orders, name='admin_orders'),
    path('gestion/pedidos/<str:order_number>/', views.admin_order_detail, name='admin_order_detail'),
    path('gestion/categorias/', views.admin_categories, name='admin_categories'),
    path('gestion/categorias/nueva/', views.admin_category_add, name='admin_category_add'),
    path('gestion/categorias/<int:pk>/editar/', views.admin_category_edit, name='admin_category_edit'),
    path('gestion/categorias/<int:pk>/eliminar/', views.admin_category_delete, name='admin_category_delete'),
]
