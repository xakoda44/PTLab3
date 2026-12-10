from unittest.mock import patch

from django.http import Http404
from django.test import RequestFactory, SimpleTestCase

from shop.models import Product
from shop.views import cart_add, cart_update


class CartViewTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.product = Product(pk=1, name="Вино", price=750)

    @patch("shop.views.messages.success")
    @patch("shop.views.get_object_or_404")
    def test_add_updates_session_and_returns_to_filtered_catalog(self, lookup, success):
        lookup.return_value = self.product
        request = self.factory.post("/cart/add/1/", {"category": "wine"})
        request.session = {}

        response = cart_add(request, 1)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/?category=wine")
        self.assertEqual(request.session["cart"], {"1": 1})
        lookup.assert_called_once_with(Product, pk=1)
        success.assert_called_once_with(request, "В корзине: Вино")

    @patch("shop.views.messages.error")
    @patch("shop.views.get_object_or_404")
    def test_add_reports_limit_without_changing_quantity(self, lookup, error):
        lookup.return_value = self.product
        request = self.factory.post("/cart/add/1/")
        request.session = {"cart": {"1": 999}}

        self.assertEqual(cart_add(request, 1).status_code, 302)
        self.assertEqual(request.session["cart"], {"1": 999})
        error.assert_called_once()

    @patch("shop.views.get_object_or_404", side_effect=Http404)
    def test_missing_product_does_not_change_session(self, lookup):
        request = self.factory.post("/cart/add/9/")
        request.session = {}
        with self.assertRaises(Http404):
            cart_add(request, 9)
        self.assertEqual(request.session, {})

    @patch("shop.views.get_object_or_404")
    def test_update_applies_valid_quantity(self, lookup):
        lookup.return_value = self.product
        request = self.factory.post("/cart/update/1/", {"quantity": "5"})
        request.session = {"cart": {"1": 2}}

        response = cart_update(request, 1)

        self.assertEqual(response.url, "/cart/")
        self.assertEqual(request.session["cart"], {"1": 5})

    @patch("shop.views.messages.error")
    @patch("shop.views.get_object_or_404")
    def test_update_rejects_invalid_quantity(self, lookup, error):
        lookup.return_value = self.product
        request = self.factory.post("/cart/update/1/", {"quantity": "1000"})
        request.session = {"cart": {"1": 2}}

        self.assertEqual(cart_update(request, 1).url, "/cart/")
        self.assertEqual(request.session["cart"], {"1": 2})
        error.assert_called_once()

    def test_cart_mutations_reject_get_requests(self):
        request = self.factory.get("/cart/add/1/")
        for view in (cart_add, cart_update):
            with self.subTest(view=view.__name__):
                self.assertEqual(view(request, 1).status_code, 405)
