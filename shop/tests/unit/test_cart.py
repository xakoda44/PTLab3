from unittest.mock import patch

from django.test import SimpleTestCase

from shop.cart import Cart, CartLine
from shop.models import Product


class CartLineTests(SimpleTestCase):
    def test_subtotal_multiplies_price_by_quantity(self):
        product = Product(pk=1, name="Вино", price=750)
        self.assertEqual(CartLine(product, quantity=3).subtotal, 2250)

    def test_free_product_has_zero_subtotal(self):
        product = Product(pk=1, name="Пробник", price=0)
        self.assertEqual(CartLine(product, quantity=4).subtotal, 0)


class CartTests(SimpleTestCase):
    def setUp(self):
        self.wine = Product(pk=1, name="Вино", price=750)
        self.cider = Product(pk=2, name="Сидр", price=300)

    def test_empty_cart_has_zero_quantity_and_total(self):
        cart = Cart({})
        with patch.object(Product.objects, "in_bulk", return_value={}):
            self.assertEqual(cart.lines, [])
            self.assertEqual(cart.quantity, 0)
            self.assertEqual(cart.total, 0)

    def test_add_persists_multiple_copies_in_session(self):
        session = {}
        cart = Cart(session)

        for _ in range(3):
            self.assertTrue(cart.add(self.wine.pk))

        self.assertEqual(session["cart"], {"1": 3})
        self.assertEqual(Cart(session).quantities, {"1": 3})

    def test_add_starts_at_one_for_new_product(self):
        session = {"cart": {"1": 2}}

        self.assertTrue(Cart(session).add(self.cider.pk))

        self.assertEqual(session["cart"], {"1": 2, "2": 1})

    def test_quantity_counts_units_and_total_sums_subtotals(self):
        cart = Cart({"cart": {"1": 2, "2": 3}})
        with patch.object(
            Product.objects, "in_bulk", return_value={1: self.wine, 2: self.cider}
        ) as lookup:
            self.assertEqual(cart.quantity, 5)
            self.assertEqual(cart.total, 2400)
            self.assertEqual(
                [(line.product, line.quantity) for line in cart.lines],
                [(self.wine, 2), (self.cider, 3)],
            )
        lookup.assert_called_once_with({"1": 2, "2": 3})

    def test_unavailable_product_does_not_contribute_to_total(self):
        cart = Cart({"cart": {"1": 2, "999": 8}})
        with patch.object(
            Product.objects, "in_bulk", return_value={1: self.wine}
        ):
            self.assertEqual(cart.quantity, 2)
            self.assertEqual(cart.total, 1500)

    def test_set_quantity_to_zero_removes_only_selected_product(self):
        session = {"cart": {"1": 2, "2": 1}}

        self.assertTrue(Cart(session).set_quantity(self.wine.pk, 0))

        self.assertEqual(session["cart"], {"2": 1})

    def test_removing_absent_product_preserves_remaining_items(self):
        session = {"cart": {"1": 2}}
        self.assertTrue(Cart(session).set_quantity(999, 0))
        self.assertEqual(session["cart"], {"1": 2})

    def test_accepts_maximum_quantity(self):
        session = {}
        self.assertTrue(Cart(session).set_quantity(self.wine.pk, 999))
        self.assertEqual(session["cart"], {"1": 999})

    def test_rejects_out_of_range_quantities_without_mutating_session(self):
        for invalid in (-1, 1000):
            with self.subTest(quantity=invalid):
                session = {"cart": {"1": 7}}
                self.assertFalse(Cart(session).set_quantity(self.wine.pk, invalid))
                self.assertEqual(session["cart"], {"1": 7})

    def test_add_above_limit_preserves_quantity(self):
        session = {"cart": {"1": 999}}
        self.assertFalse(Cart(session).add(self.wine.pk))
        self.assertEqual(session["cart"], {"1": 999})

    def test_changing_quantity_recalculates_an_already_read_total(self):
        cart = Cart({"cart": {"1": 1}})
        with patch.object(
            Product.objects, "in_bulk", return_value={1: self.wine}
        ):
            self.assertEqual(cart.total, 750)
            self.assertTrue(cart.set_quantity(self.wine.pk, 4))
            self.assertEqual(cart.total, 3000)
            self.assertEqual(cart.quantity, 4)

    def test_separate_sessions_remain_independent(self):
        session = {}
        other_session = {"cart": {"1": 2}}

        Cart(session).add(self.cider.pk)

        self.assertEqual(session["cart"], {"2": 1})
        self.assertEqual(other_session["cart"], {"1": 2})
