from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Category, Product, ProductImage, Size, Color,
    ProductVariant, Cart, CartItem, Order, OrderItem
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'is_active', 'order', 'product_count']
    list_editable = ['is_active', 'order']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']

    def product_count(self, obj):
        return obj.products.count()
    product_count.short_description = 'Productos'


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 3
    fields = ['image', 'is_main', 'order', 'image_preview']
    readonly_fields = ['image_preview']

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:60px;"/>', obj.image.url)
        return '-'
    image_preview.short_description = 'Vista previa'


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 3
    fields = ['size', 'color', 'stock', 'sku']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'price', 'discount_price', 'is_active', 'featured', 'total_stock', 'created_at', 'main_image_preview']
    list_editable = ['is_active', 'featured', 'price', 'discount_price']
    list_filter = ['category', 'is_active', 'featured', 'created_at']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    inlines = [ProductImageInline, ProductVariantInline]
    readonly_fields = ['created_at', 'updated_at', 'main_image_preview']
    date_hierarchy = 'created_at'
    fieldsets = (
        ('Información básica', {
            'fields': ('name', 'slug', 'description', 'category')
        }),
        ('Precios', {
            'fields': ('price', 'discount_price')
        }),
        ('Estado', {
            'fields': ('is_active', 'featured')
        }),
        ('Metadatos', {
            'fields': ('created_at', 'updated_at', 'main_image_preview'),
            'classes': ('collapse',)
        }),
    )

    def total_stock(self, obj):
        total = obj.total_stock
        color = 'red' if total == 0 else 'green'
        return format_html('<span style="color:{}">{}</span>', color, total)
    total_stock.short_description = 'Stock total'

    def main_image_preview(self, obj):
        img = obj.main_image
        if img:
            return format_html('<img src="{}" style="height:80px;"/>', img.image.url)
        return '-'
    main_image_preview.short_description = 'Imagen principal'


@admin.register(Size)
class SizeAdmin(admin.ModelAdmin):
    list_display = ['name', 'order']
    list_editable = ['order']


@admin.register(Color)
class ColorAdmin(admin.ModelAdmin):
    list_display = ['name', 'hex_code', 'color_preview']

    def color_preview(self, obj):
        return format_html(
            '<div style="width:30px;height:30px;background:{};border:1px solid #ccc;border-radius:4px;"></div>',
            obj.hex_code
        )
    color_preview.short_description = 'Color'


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ['product', 'size', 'color', 'stock', 'sku']
    list_filter = ['size', 'color', 'product__category']
    search_fields = ['product__name', 'sku']
    list_editable = ['stock']


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    readonly_fields = ['variant', 'quantity', 'subtotal_display']

    def subtotal_display(self, obj):
        return f'${obj.subtotal:.2f}'
    subtotal_display.short_description = 'Subtotal'


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['session_key', 'user', 'total_items', 'subtotal_display', 'created_at']
    inlines = [CartItemInline]
    readonly_fields = ['session_key', 'created_at', 'updated_at']

    def subtotal_display(self, obj):
        return f'${obj.subtotal:.2f}'
    subtotal_display.short_description = 'Subtotal'


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['product', 'product_name', 'size', 'color', 'price', 'quantity', 'subtotal_display']

    def subtotal_display(self, obj):
        return f'${obj.subtotal:.2f}'
    subtotal_display.short_description = 'Subtotal'


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'first_name', 'last_name', 'email', 'status', 'total_display', 'created_at']
    list_filter = ['status', 'payment_method', 'created_at']
    search_fields = ['order_number', 'first_name', 'last_name', 'email']
    list_editable = ['status']
    inlines = [OrderItemInline]
    readonly_fields = ['order_number', 'created_at', 'updated_at']
    date_hierarchy = 'created_at'
    fieldsets = (
        ('Información del pedido', {
            'fields': ('order_number', 'user', 'status', 'payment_method')
        }),
        ('Datos de contacto', {
            'fields': ('first_name', 'last_name', 'email', 'phone')
        }),
        ('Dirección de envío', {
            'fields': ('address', 'city', 'state', 'postal_code', 'country')
        }),
        ('Importes', {
            'fields': ('subtotal', 'shipping_cost', 'total')
        }),
        ('Notas', {
            'fields': ('notes',)
        }),
        ('Metadatos', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def total_display(self, obj):
        return f'${obj.total:.2f}'
    total_display.short_description = 'Total'


admin.site.site_header = 'Tienda Ropa - Administración'
admin.site.site_title = 'Tienda Ropa'
admin.site.index_title = 'Panel de administración'
