from django import forms
from django.forms import inlineformset_factory
from .models import Product, ProductImage, ProductVariant, Category, Size, Color, Order


class MultipleFileInput(forms.FileInput):
    """Custom widget to allow multiple file uploads."""
    allow_multiple_selected = True

    def __init__(self, attrs=None):
        default_attrs = {'multiple': True}
        if attrs:
            default_attrs.update(attrs)
        super().__init__(default_attrs)

    def value_from_datadict(self, data, files, name):
        if hasattr(files, 'getlist'):
            return files.getlist(name)
        return files.get(name)


class MultipleFileField(forms.FileField):
    """Custom field supporting multiple file uploads."""
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('widget', MultipleFileInput(attrs={'class': 'form-control', 'accept': 'image/*'}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            result = [single_file_clean(d, initial) for d in data if d]
            return result
        return single_file_clean(data, initial) if data else []


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'description', 'image', 'is_active', 'order']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre de la categoría'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
            'order': forms.NumberInput(attrs={'class': 'form-control'}),
        }


class ProductForm(forms.ModelForm):
    images = MultipleFileField(
        required=False,
        label='Imágenes del producto'
    )

    class Meta:
        model = Product
        fields = ['name', 'description', 'price', 'discount_price', 'category', 'is_active', 'featured']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre del producto'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Descripción del producto'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'discount_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'featured': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def clean_discount_price(self):
        price = self.cleaned_data.get('price')
        discount_price = self.cleaned_data.get('discount_price')
        if discount_price and price and discount_price >= price:
            raise forms.ValidationError('El precio con descuento debe ser menor que el precio original.')
        return discount_price


class ProductVariantForm(forms.ModelForm):
    class Meta:
        model = ProductVariant
        fields = ['size', 'color', 'stock']
        widgets = {
            'size': forms.Select(attrs={'class': 'form-select'}),
            'color': forms.Select(attrs={'class': 'form-select'}),
            'stock': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
        }


ProductVariantFormSet = inlineformset_factory(
    Product, ProductVariant,
    form=ProductVariantForm,
    extra=3,
    can_delete=True,
    fields=['size', 'color', 'stock']
)


class ExcelImportForm(forms.Form):
    excel_file = forms.FileField(
        label='Archivo Excel (.xlsx)',
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.xlsx'}),
        help_text='El archivo debe tener las columnas: nombre, descripcion, precio, precio_descuento, categoria, tallas, colores, stock'
    )

    def clean_excel_file(self):
        f = self.cleaned_data.get('excel_file')
        if f:
            if not f.name.endswith('.xlsx'):
                raise forms.ValidationError('Solo se permiten archivos .xlsx')
            if f.size > 5 * 1024 * 1024:  # 5MB
                raise forms.ValidationError('El archivo no puede superar los 5MB.')
        return f


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = [
            'first_name', 'last_name', 'email', 'phone',
            'address', 'city', 'state', 'postal_code', 'country',
            'payment_method', 'notes'
        ]
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Apellidos'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'correo@ejemplo.com'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+34 600 000 000'}),
            'address': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Calle, número, piso...'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ciudad'}),
            'state': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Provincia'}),
            'postal_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '28001'}),
            'country': forms.TextInput(attrs={'class': 'form-control'}),
            'payment_method': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Instrucciones especiales para la entrega...'}),
        }


class SizeForm(forms.ModelForm):
    class Meta:
        model = Size
        fields = ['name', 'order']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'order': forms.NumberInput(attrs={'class': 'form-control'}),
        }


class ColorForm(forms.ModelForm):
    class Meta:
        model = Color
        fields = ['name', 'hex_code']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'hex_code': forms.TextInput(attrs={'class': 'form-control', 'type': 'color'}),
        }
