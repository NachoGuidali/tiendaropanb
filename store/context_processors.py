from .models import Cart, Category


def cart_processor(request):
    cart_count = 0
    cart = None
    categories = Category.objects.filter(is_active=True)

    if request.session.session_key:
        try:
            cart = Cart.objects.get(session_key=request.session.session_key)
            cart_count = cart.total_items
        except Cart.DoesNotExist:
            pass

    return {
        'cart_count': cart_count,
        'cart': cart,
        'all_categories': categories,
    }
