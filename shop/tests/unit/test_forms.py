from django.test import SimpleTestCase

from shop.forms import CartQuantityForm, PurchaseForm
from shop.models import Purchase


class CartQuantityFormTests(SimpleTestCase):
    def test_accepted_quantities_are_converted_to_integers(self):
        for raw, expected in (("0", 0), ("17", 17), ("999", 999)):
            with self.subTest(value=raw):
                form = CartQuantityForm({"quantity": raw})
                self.assertTrue(form.is_valid(), form.errors)
                self.assertEqual(form.cleaned_data["quantity"], expected)

    def test_negative_quantity_reports_minimum_error(self):
        form = CartQuantityForm({"quantity": "-1"})
        self.assertTrue(form.has_error("quantity", "min_value"))

    def test_quantity_over_limit_reports_maximum_error(self):
        form = CartQuantityForm({"quantity": "1000"})
        self.assertTrue(form.has_error("quantity", "max_value"))

    def test_rejects_fraction_and_text_as_non_integer_quantities(self):
        for value in ("1.5", "два"):
            with self.subTest(value=value):
                form = CartQuantityForm({"quantity": value})
                self.assertTrue(form.has_error("quantity", "invalid"))

    def test_quantity_is_required(self):
        form = CartQuantityForm({})
        self.assertTrue(form.has_error("quantity", "required"))


class PurchaseFormTests(SimpleTestCase):
    def test_builds_unsaved_purchase_from_normalized_input(self):
        form = PurchaseForm({"person": "  Анна  ", "address": "  ул. Садовая  "})
        self.assertTrue(form.is_valid(), form.errors)

        purchase = form.save(commit=False)

        self.assertIsInstance(purchase, Purchase)
        self.assertIsNone(purchase.pk)
        self.assertEqual(purchase.person, "Анна")
        self.assertEqual(purchase.address, "ул. Садовая")

    def test_both_fields_are_required(self):
        form = PurchaseForm({"person": " ", "address": ""})
        self.assertTrue(form.has_error("person", "required"))
        self.assertTrue(form.has_error("address", "required"))

    def test_rejects_values_longer_than_model_limits(self):
        form = PurchaseForm({"person": "а" * 201, "address": "б" * 201})
        self.assertTrue(form.has_error("person", "max_length"))
        self.assertTrue(form.has_error("address", "max_length"))

    def test_product_is_not_taken_from_form_data(self):
        form = PurchaseForm({"person": "Иван", "address": "Тест", "product": "42"})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertIsNone(form.save(commit=False).product_id)
