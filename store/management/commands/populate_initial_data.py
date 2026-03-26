"""
Management command to populate initial data for the store.
Usage: python manage.py populate_initial_data
"""
from django.core.management.base import BaseCommand
from store.models import Category, Size, Color


class Command(BaseCommand):
    help = 'Populate initial data: categories, sizes, and colors'

    def handle(self, *args, **options):
        self.stdout.write('Creando datos iniciales...')

        # Categories
        categories = [
            {'name': 'Camisetas', 'order': 1},
            {'name': 'Pantalones', 'order': 2},
            {'name': 'Vestidos', 'order': 3},
            {'name': 'Faldas', 'order': 4},
            {'name': 'Chaquetas', 'order': 5},
            {'name': 'Abrigos', 'order': 6},
            {'name': 'Zapatos', 'order': 7},
            {'name': 'Accesorios', 'order': 8},
            {'name': 'Ropa deportiva', 'order': 9},
            {'name': 'Ropa interior', 'order': 10},
        ]
        for cat_data in categories:
            from django.utils.text import slugify
            cat, created = Category.objects.get_or_create(
                name=cat_data['name'],
                defaults={
                    'slug': slugify(cat_data['name']),
                    'order': cat_data['order'],
                    'is_active': True,
                }
            )
            if created:
                self.stdout.write(f'  ✓ Categoría: {cat.name}')

        # Sizes
        sizes = [
            ('XS', 1), ('S', 2), ('M', 3), ('L', 4),
            ('XL', 5), ('XXL', 6), ('XXXL', 7),
            ('34', 10), ('35', 11), ('36', 12), ('37', 13),
            ('38', 14), ('39', 15), ('40', 16), ('41', 17),
            ('42', 18), ('43', 19), ('44', 20),
            ('UNICO', 30),
        ]
        for name, order in sizes:
            s, created = Size.objects.get_or_create(name=name, defaults={'order': order})
            if created:
                self.stdout.write(f'  ✓ Talla: {s.name}')

        # Colors
        colors = [
            ('Negro', '#000000'),
            ('Blanco', '#FFFFFF'),
            ('Gris', '#808080'),
            ('Azul', '#0000FF'),
            ('Azul marino', '#001F5B'),
            ('Rojo', '#FF0000'),
            ('Rosa', '#FFC0CB'),
            ('Verde', '#008000'),
            ('Amarillo', '#FFFF00'),
            ('Naranja', '#FFA500'),
            ('Morado', '#800080'),
            ('Beige', '#F5F5DC'),
            ('Marrón', '#A52A2A'),
            ('Multicolor', '#FF6B6B'),
        ]
        for name, hex_code in colors:
            c, created = Color.objects.get_or_create(name=name, defaults={'hex_code': hex_code})
            if created:
                self.stdout.write(f'  ✓ Color: {c.name}')

        self.stdout.write(self.style.SUCCESS('\n¡Datos iniciales creados con éxito!'))
        self.stdout.write('Ahora puedes ejecutar el servidor: python manage.py runserver')
