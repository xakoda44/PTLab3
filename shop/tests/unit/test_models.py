from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from shop.models import Product


class ProductValidationTests(SimpleTestCase):
    def test_product_str_returns_name(self):
        self.assertEqual(str(Product(name="Красный купаж")), "Красный купаж")

    def test_valid_product_with_category_and_photo(self):
        product = Product(
            name="Красный купаж",
            price=0,
            category=Product.Category.WINE,
            photo=Product.Photo.RED_WINE,
        )
        product.full_clean()
        self.assertEqual(product.get_category_display(), "Вино")

    def test_negative_price_is_rejected(self):
        with self.assertRaises(ValidationError) as error:
            Product(name="Вино", price=-1).full_clean()
        self.assertEqual(error.exception.error_dict["price"][0].code, "min_value")

    def test_unknown_category_and_photo_are_rejected(self):
        with self.assertRaises(ValidationError) as error:
            Product(name="Вино", price=750, category="unknown", photo=99).full_clean()
        self.assertEqual(set(error.exception.error_dict), {"category", "photo"})
