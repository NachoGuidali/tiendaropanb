import io
import openpyxl
from decimal import Decimal, InvalidOperation

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator
from django.db.models import Q, Min, Max
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_POST
from django.utils.decorators import method_decorator
from django.views.generic import ListView, DetailView

from .models import (
    Category, Product, ProductImage, ProductVariant,
    Size, Color, Cart, CartItem, Order, OrderItem
)
from .forms import (
    ProductForm, ProductVariantFormSet, ExcelImportForm,
    CheckoutForm, CategoryForm, SizeForm, ColorForm
)


def is_staff(user):
    return user.is_staff or user.is_superuser


# ─────────────────────────────────────────────
# PUBLIC VIEWS
# ─────────────────────────────────────────────

def home(request):
    featured_products = Product.objects.filter(is_active=True, featured=True).prefetch_related('images', 'variants')[:8]
    new_arrivals = Product.objects.filter(is_active=True).prefetch_related('images', 'variants').order_by('-created_at')[:8]
    categories = Category.objects.filter(is_active=True)
    context = {
        'featured_products': featured_products,
        'new_arrivals': new_arrivals,
        'categories': categories,
    }
    return render(request, 'store/home.html', context)


def product_list(request):
    products = Product.objects.filter(is_active=True).prefetch_related('images', 'variants', 'variants__size', 'variants__color')
    categories = Category.objects.filter(is_active=True)
    sizes = Size.objects.all()
    colors = Color.objects.all()

    # Filters
    category_slug = request.GET.get('category')
    size_id = request.GET.get('size')
    color_id = request.GET.get('color')
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    search_query = request.GET.get('q')
    sort_by = request.GET.get('sort', '-created_at')

    if category_slug:
        products = products.filter(category__slug=category_slug)

    if size_id:
        products = products.filter(variants__size_id=size_id)

    if color_id:
        products = products.filter(variants__color_id=color_id)

    if min_price:
        try:
            products = products.filter(price__gte=Decimal(min_price))
        except (InvalidOperation, ValueError):
            pass

    if max_price:
        try:
            products = products.filter(price__lte=Decimal(max_price))
        except (InvalidOperation, ValueError):
            pass

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )

    valid_sorts = ['-created_at', 'created_at', 'price', '-price', 'name', '-name']
    if sort_by in valid_sorts:
        products = products.order_by(sort_by)

    products = products.distinct()

    price_range = Product.objects.filter(is_active=True).aggregate(min=Min('price'), max=Max('price'))

    paginator = Paginator(products, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    selected_category = None
    if category_slug:
        selected_category = Category.objects.filter(slug=category_slug).first()

    context = {
        'page_obj': page_obj,
        'products': page_obj,
        'categories': categories,
        'sizes': sizes,
        'colors': colors,
        'price_range': price_range,
        'selected_category': selected_category,
        'selected_size': size_id,
        'selected_color': color_id,
        'selected_min_price': min_price,
        'selected_max_price': max_price,
        'search_query': search_query,
        'sort_by': sort_by,
        'total_products': products.count(),
    }
    return render(request, 'store/product_list.html', context)


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    images = product.images.all()
    variants = product.variants.select_related('size', 'color').all()

    sizes = Size.objects.filter(productvariant__product=product).distinct()
    colors = Color.objects.filter(productvariant__product=product).distinct()

    related_products = Product.objects.filter(
        category=product.category, is_active=True
    ).exclude(pk=product.pk).prefetch_related('images')[:4]

    context = {
        'product': product,
        'images': images,
        'variants': variants,
        'sizes': sizes,
        'colors': colors,
        'related_products': related_products,
    }
    return render(request, 'store/product_detail.html', context)


def get_variant_stock(request):
    """AJAX endpoint to get stock for a product+size+color combination."""
    product_id = request.GET.get('product_id')
    size_id = request.GET.get('size_id')
    color_id = request.GET.get('color_id')

    try:
        variant = ProductVariant.objects.get(
            product_id=product_id,
            size_id=size_id,
            color_id=color_id
        )
        return JsonResponse({'stock': variant.stock, 'variant_id': variant.pk})
    except ProductVariant.DoesNotExist:
        return JsonResponse({'stock': 0, 'variant_id': None})


# ─────────────────────────────────────────────
# CART VIEWS
# ─────────────────────────────────────────────

def get_or_create_cart(request):
    if not request.session.session_key:
        request.session.create()
    session_key = request.session.session_key
    cart, created = Cart.objects.get_or_create(session_key=session_key)
    if request.user.is_authenticated and not cart.user:
        cart.user = request.user
        cart.save()
    return cart


def cart_detail(request):
    cart = get_or_create_cart(request)
    items = cart.items.select_related('variant__product', 'variant__size', 'variant__color').prefetch_related('variant__product__images')
    context = {
        'cart': cart,
        'items': items,
    }
    return render(request, 'store/cart.html', context)


@require_POST
def cart_add(request):
    variant_id = request.POST.get('variant_id')
    quantity = int(request.POST.get('quantity', 1))

    try:
        variant = ProductVariant.objects.select_related('product').get(pk=variant_id)
    except ProductVariant.DoesNotExist:
        messages.error(request, 'Variante no encontrada.')
        return redirect('cart_detail')

    if quantity < 1:
        quantity = 1

    if quantity > variant.stock:
        messages.warning(request, f'Solo hay {variant.stock} unidades disponibles.')
        quantity = variant.stock

    if variant.stock == 0:
        messages.error(request, 'Este producto no tiene stock disponible.')
        return redirect('product_detail', slug=variant.product.slug)

    cart = get_or_create_cart(request)
    cart_item, created = CartItem.objects.get_or_create(cart=cart, variant=variant)
    if not created:
        new_quantity = cart_item.quantity + quantity
        if new_quantity > variant.stock:
            new_quantity = variant.stock
        cart_item.quantity = new_quantity
    else:
        cart_item.quantity = quantity
    cart_item.save()

    messages.success(request, f'"{variant.product.name}" añadido al carrito.')
    return redirect('cart_detail')


@require_POST
def cart_update(request):
    item_id = request.POST.get('item_id')
    quantity = int(request.POST.get('quantity', 1))

    try:
        cart = get_or_create_cart(request)
        item = CartItem.objects.get(pk=item_id, cart=cart)
        if quantity < 1:
            item.delete()
            messages.info(request, 'Producto eliminado del carrito.')
        else:
            if quantity > item.variant.stock:
                quantity = item.variant.stock
                messages.warning(request, f'Cantidad ajustada al stock disponible: {quantity}')
            item.quantity = quantity
            item.save()
    except CartItem.DoesNotExist:
        messages.error(request, 'Ítem no encontrado en el carrito.')

    return redirect('cart_detail')


@require_POST
def cart_remove(request):
    item_id = request.POST.get('item_id')
    try:
        cart = get_or_create_cart(request)
        item = CartItem.objects.get(pk=item_id, cart=cart)
        item.delete()
        messages.success(request, 'Producto eliminado del carrito.')
    except CartItem.DoesNotExist:
        messages.error(request, 'Ítem no encontrado en el carrito.')
    return redirect('cart_detail')


def cart_clear(request):
    cart = get_or_create_cart(request)
    cart.items.all().delete()
    messages.info(request, 'Carrito vaciado.')
    return redirect('cart_detail')


# ─────────────────────────────────────────────
# CHECKOUT & ORDERS
# ─────────────────────────────────────────────

def checkout(request):
    cart = get_or_create_cart(request)
    items = cart.items.select_related('variant__product', 'variant__size', 'variant__color').prefetch_related('variant__product__images')

    if not items.exists():
        messages.warning(request, 'Tu carrito está vacío.')
        return redirect('cart_detail')

    shipping_cost = Decimal('0.00') if cart.subtotal >= 50 else Decimal('3.99')
    total = cart.subtotal + shipping_cost

    initial_data = {}
    if request.user.is_authenticated:
        initial_data = {
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'email': request.user.email,
        }
        try:
            profile = request.user.profile
            initial_data.update({
                'phone': profile.phone,
                'address': profile.address,
                'city': profile.city,
                'state': profile.state,
                'postal_code': profile.postal_code,
            })
        except Exception:
            pass

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            if request.user.is_authenticated:
                order.user = request.user
            order.subtotal = cart.subtotal
            order.shipping_cost = shipping_cost
            order.total = total
            order.save()

            for item in items:
                OrderItem.objects.create(
                    order=order,
                    product=item.variant.product,
                    variant=item.variant,
                    product_name=item.variant.product.name,
                    size=item.variant.size.name,
                    color=item.variant.color.name,
                    price=item.variant.product.current_price,
                    quantity=item.quantity,
                )
                # Reduce stock
                variant = item.variant
                variant.stock = max(0, variant.stock - item.quantity)
                variant.save()

            cart.items.all().delete()

            messages.success(request, f'¡Pedido #{order.order_number} realizado con éxito!')
            return redirect('order_success', order_number=order.order_number)
    else:
        form = CheckoutForm(initial=initial_data)

    context = {
        'form': form,
        'cart': cart,
        'items': items,
        'shipping_cost': shipping_cost,
        'total': total,
    }
    return render(request, 'store/checkout.html', context)


def order_success(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    return render(request, 'store/order_success.html', {'order': order})


def order_detail(request, order_number):
    if request.user.is_authenticated:
        order = get_object_or_404(Order, order_number=order_number, user=request.user)
    else:
        order = get_object_or_404(Order, order_number=order_number)
    return render(request, 'store/order_detail.html', {'order': order})


# ─────────────────────────────────────────────
# CUSTOM ADMIN (GESTION) VIEWS
# ─────────────────────────────────────────────

@login_required
@user_passes_test(is_staff)
def admin_dashboard(request):
    total_products = Product.objects.count()
    active_products = Product.objects.filter(is_active=True).count()
    total_orders = Order.objects.count()
    pending_orders = Order.objects.filter(status='pendiente').count()
    total_categories = Category.objects.count()

    recent_orders = Order.objects.order_by('-created_at')[:10]
    low_stock_variants = ProductVariant.objects.filter(stock__lte=5).select_related('product', 'size', 'color')[:10]

    context = {
        'total_products': total_products,
        'active_products': active_products,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'total_categories': total_categories,
        'recent_orders': recent_orders,
        'low_stock_variants': low_stock_variants,
    }
    return render(request, 'store/admin/dashboard.html', context)


@login_required
@user_passes_test(is_staff)
def admin_product_list(request):
    products = Product.objects.select_related('category').prefetch_related('images', 'variants').order_by('-created_at')

    search = request.GET.get('q')
    category_id = request.GET.get('category')
    status = request.GET.get('status')

    if search:
        products = products.filter(Q(name__icontains=search) | Q(description__icontains=search))
    if category_id:
        products = products.filter(category_id=category_id)
    if status == 'active':
        products = products.filter(is_active=True)
    elif status == 'inactive':
        products = products.filter(is_active=False)

    paginator = Paginator(products, 20)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'page_obj': page_obj,
        'categories': Category.objects.all(),
        'search': search,
        'selected_category': category_id,
        'selected_status': status,
    }
    return render(request, 'store/admin/product_list.html', context)


@login_required
@user_passes_test(is_staff)
def admin_product_add(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        formset = ProductVariantFormSet(request.POST, prefix='variants')
        if form.is_valid() and formset.is_valid():
            product = form.save()
            formset.instance = product
            formset.save()

            # Handle multiple images
            images = request.FILES.getlist('images')
            for i, img in enumerate(images):
                ProductImage.objects.create(
                    product=product,
                    image=img,
                    is_main=(i == 0),
                    order=i
                )

            messages.success(request, f'Producto "{product.name}" creado correctamente.')
            return redirect('admin_product_list')
        else:
            messages.error(request, 'Por favor corrige los errores del formulario.')
    else:
        form = ProductForm()
        formset = ProductVariantFormSet(prefix='variants')

    context = {
        'form': form,
        'formset': formset,
        'title': 'Añadir producto',
        'action': 'Crear producto',
    }
    return render(request, 'store/admin/product_form.html', context)


@login_required
@user_passes_test(is_staff)
def admin_product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        formset = ProductVariantFormSet(request.POST, instance=product, prefix='variants')
        if form.is_valid() and formset.is_valid():
            product = form.save()
            formset.save()

            images = request.FILES.getlist('images')
            existing_count = product.images.count()
            for i, img in enumerate(images):
                ProductImage.objects.create(
                    product=product,
                    image=img,
                    is_main=(existing_count == 0 and i == 0),
                    order=existing_count + i
                )

            messages.success(request, f'Producto "{product.name}" actualizado correctamente.')
            return redirect('admin_product_list')
        else:
            messages.error(request, 'Por favor corrige los errores del formulario.')
    else:
        form = ProductForm(instance=product)
        formset = ProductVariantFormSet(instance=product, prefix='variants')

    context = {
        'form': form,
        'formset': formset,
        'product': product,
        'images': product.images.all(),
        'title': f'Editar: {product.name}',
        'action': 'Guardar cambios',
    }
    return render(request, 'store/admin/product_form.html', context)


@login_required
@user_passes_test(is_staff)
def admin_product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        name = product.name
        product.delete()
        messages.success(request, f'Producto "{name}" eliminado correctamente.')
        return redirect('admin_product_list')
    return render(request, 'store/admin/product_confirm_delete.html', {'product': product})


@login_required
@user_passes_test(is_staff)
def admin_product_image_delete(request, pk):
    image = get_object_or_404(ProductImage, pk=pk)
    product_pk = image.product.pk
    image.image.delete(save=False)
    image.delete()
    messages.success(request, 'Imagen eliminada.')
    return redirect('admin_product_edit', pk=product_pk)


@login_required
@user_passes_test(is_staff)
def admin_import_excel(request):
    if request.method == 'POST':
        form = ExcelImportForm(request.POST, request.FILES)
        if form.is_valid():
            excel_file = form.cleaned_data['excel_file']
            results = import_products_from_excel(excel_file)
            context = {
                'form': ExcelImportForm(),
                'results': results,
            }
            return render(request, 'store/admin/import_excel.html', context)
    else:
        form = ExcelImportForm()

    return render(request, 'store/admin/import_excel.html', {'form': form})


def import_products_from_excel(excel_file):
    results = {'created': 0, 'updated': 0, 'errors': [], 'rows_processed': 0}

    try:
        wb = openpyxl.load_workbook(excel_file)
        ws = wb.active
    except Exception as e:
        results['errors'].append(f'Error al leer el archivo: {str(e)}')
        return results

    headers = [str(cell.value).strip().lower() if cell.value else '' for cell in ws[1]]
    required_headers = ['nombre', 'descripcion', 'precio']

    for req in required_headers:
        if req not in headers:
            results['errors'].append(f'Columna requerida no encontrada: "{req}". Cabeceras encontradas: {headers}')
            return results

    def get_col(row, name):
        try:
            idx = headers.index(name)
            val = row[idx].value
            return str(val).strip() if val is not None else ''
        except (ValueError, IndexError):
            return ''

    for row_num, row in enumerate(ws.iter_rows(min_row=2), start=2):
        if all(cell.value is None for cell in row):
            continue

        results['rows_processed'] += 1
        row_errors = []

        name = get_col(row, 'nombre')
        if not name:
            row_errors.append(f'Fila {row_num}: nombre vacío, se omite.')
            results['errors'].extend(row_errors)
            continue

        description = get_col(row, 'descripcion') or 'Sin descripción'
        price_str = get_col(row, 'precio')
        discount_price_str = get_col(row, 'precio_descuento')
        category_name = get_col(row, 'categoria')
        sizes_str = get_col(row, 'tallas')
        colors_str = get_col(row, 'colores')
        stock_str = get_col(row, 'stock')

        try:
            price = Decimal(price_str.replace(',', '.').replace('$', '').strip())
        except (InvalidOperation, AttributeError):
            row_errors.append(f'Fila {row_num}: precio inválido "{price_str}"')
            results['errors'].extend(row_errors)
            continue

        discount_price = None
        if discount_price_str:
            try:
                discount_price = Decimal(discount_price_str.replace(',', '.').replace('$', '').strip())
            except InvalidOperation:
                pass

        category = None
        if category_name:
            category, _ = Category.objects.get_or_create(
                name=category_name,
                defaults={'slug': '', 'is_active': True}
            )
            if not category.slug:
                from django.utils.text import slugify
                category.slug = slugify(category_name)
                category.save()

        try:
            product, created = Product.objects.update_or_create(
                name=name,
                defaults={
                    'description': description,
                    'price': price,
                    'discount_price': discount_price,
                    'category': category,
                    'is_active': True,
                }
            )
        except Exception as e:
            results['errors'].append(f'Fila {row_num}: error al guardar producto "{name}": {str(e)}')
            continue

        if created:
            results['created'] += 1
        else:
            results['updated'] += 1

        # Sizes and colors
        sizes = [s.strip() for s in sizes_str.split(',') if s.strip()] if sizes_str else ['M']
        colors_list = [c.strip() for c in colors_str.split(',') if c.strip()] if colors_str else ['Negro']

        try:
            stock = int(stock_str) if stock_str else 0
        except ValueError:
            stock = 0

        for size_name in sizes:
            size_obj, _ = Size.objects.get_or_create(name=size_name.upper()[:10])
            for color_name in colors_list:
                color_obj, _ = Color.objects.get_or_create(name=color_name)
                ProductVariant.objects.update_or_create(
                    product=product,
                    size=size_obj,
                    color=color_obj,
                    defaults={'stock': stock}
                )

    return results


@login_required
@user_passes_test(is_staff)
def admin_excel_template(request):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Plantilla Productos'

    headers = ['nombre', 'descripcion', 'precio', 'precio_descuento', 'categoria', 'tallas', 'colores', 'stock']
    ws.append(headers)

    # Example rows
    ws.append(['Camiseta Básica', 'Camiseta de algodón 100%', '19.99', '14.99', 'Camisetas', 'S,M,L,XL', 'Blanco,Negro,Azul', '50'])
    ws.append(['Pantalón Vaquero', 'Vaquero slim fit', '49.99', '', 'Pantalones', 'S,M,L', 'Azul,Negro', '30'])
    ws.append(['Vestido Floral', 'Vestido de verano estampado', '39.99', '29.99', 'Vestidos', 'XS,S,M,L', 'Multicolor', '20'])

    # Style headers
    from openpyxl.styles import Font, PatternFill, Alignment
    header_fill = PatternFill(start_color='1a1a2e', end_color='1a1a2e', fill_type='solid')
    header_font = Font(color='FFFFFF', bold=True)

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')
        ws.column_dimensions[cell.column_letter].width = 20

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename="plantilla_productos.xlsx"'
    wb.save(response)
    return response


@login_required
@user_passes_test(is_staff)
def admin_orders(request):
    orders = Order.objects.prefetch_related('items').order_by('-created_at')

    status_filter = request.GET.get('status')
    search = request.GET.get('q')

    if status_filter:
        orders = orders.filter(status=status_filter)
    if search:
        orders = orders.filter(
            Q(order_number__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search) |
            Q(email__icontains=search)
        )

    paginator = Paginator(orders, 20)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'page_obj': page_obj,
        'status_choices': Order.STATUS_CHOICES,
        'selected_status': status_filter,
        'search': search,
    }
    return render(request, 'store/admin/orders.html', context)


@login_required
@user_passes_test(is_staff)
def admin_order_detail(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(Order.STATUS_CHOICES):
            order.status = new_status
            order.save()
            messages.success(request, f'Estado del pedido actualizado a "{order.get_status_display()}".')
            return redirect('admin_order_detail', order_number=order_number)

    return render(request, 'store/admin/order_detail.html', {'order': order})


@login_required
@user_passes_test(is_staff)
def admin_categories(request):
    categories = Category.objects.all().order_by('order', 'name')
    return render(request, 'store/admin/categories.html', {'categories': categories})


@login_required
@user_passes_test(is_staff)
def admin_category_add(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES)
        if form.is_valid():
            category = form.save()
            messages.success(request, f'Categoría "{category.name}" creada.')
            return redirect('admin_categories')
    else:
        form = CategoryForm()
    return render(request, 'store/admin/category_form.html', {'form': form, 'title': 'Nueva categoría', 'action': 'Crear'})


@login_required
@user_passes_test(is_staff)
def admin_category_edit(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, f'Categoría "{category.name}" actualizada.')
            return redirect('admin_categories')
    else:
        form = CategoryForm(instance=category)
    return render(request, 'store/admin/category_form.html', {'form': form, 'title': f'Editar: {category.name}', 'action': 'Guardar'})


@login_required
@user_passes_test(is_staff)
def admin_category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        name = category.name
        category.delete()
        messages.success(request, f'Categoría "{name}" eliminada.')
        return redirect('admin_categories')
    return render(request, 'store/admin/category_confirm_delete.html', {'category': category})
