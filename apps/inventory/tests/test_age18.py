"""The 18+ mark (#327, owner 2026-12-18): set on a manifest line in Preprocessing or at check-in in Processing; it
follows the product, so identical units get it too."""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APIClient

from apps.inventory.models import Item, ProcessingRow
from apps.inventory.tests.test_restoration_queue import RestorationQueueTestBase
from apps.thriftplus.models import Event, RestrictedLine, RestrictedProduct

LINES = '/api/inventory/age18/lines/'


class Age18MarkTests(RestorationQueueTestBase):
    def setUp(self):
        super().setUp()
        self.order, self.pr, self.product = self._restoration_order()

    def _check_in(self, **extra):
        resp = self.client.post(
            f'/api/inventory/orders/{self.order.id}/processing-row-check-in/',
            {'processing_row_id': self.pr.id, 'quantity': 2, 'condition': 'good', 'dispatch': 'on_shelf',
             'price': '19.99', 'retail': '49.99', 'product_mode': 'existing', 'product_id': self.product.id, **extra},
            format='json',
        )
        self.assertEqual(resp.status_code, 200, resp.data)
        return resp

    def _is_18(self):
        return RestrictedProduct.objects.filter(product=self.product).exists()

    def test_a_line_marked_in_preprocessing_marks_the_product_at_check_in(self):
        r = self.client.post(LINES, {'order': self.order.id, 'row': 1, 'on': True}, format='json')
        self.assertEqual((r.status_code, r.data), (200, {'rows': [1]}))
        self.assertTrue(RestrictedLine.objects.filter(purchase_order=self.order, row_number=1, marked_by=self.user).exists())
        self.assertFalse(self._is_18())  # no product on the line yet
        lookup = self.client.get('/api/inventory/age18/', {'processing_row_id': self.pr.id})
        self.assertEqual(lookup.data, {'age_18': True})  # the check-in form's switch starts on

        self._check_in()  # the form did not send the switch: the line's mark decides
        self.assertTrue(self._is_18())
        self.assertEqual(self.client.get(LINES, {'order': self.order.id}).data, {'rows': [1]})

    def test_the_check_in_switch_marks_the_product_and_every_identical_unit(self):
        self._check_in()
        self.assertFalse(self._is_18())
        self._check_in(age_18=True)
        self.assertTrue(self._is_18())
        self.assertEqual(Item.objects.filter(product=self.product).count(), 4)  # all four units read the one mark
        self.assertEqual(self.client.get('/api/inventory/age18/', {'product_id': self.product.id}).data, {'age_18': True})
        self.assertEqual(Event.objects.filter(action='restricted_marked', actor=self.user).count(), 1)

        self._check_in(age_18=False)  # a wrong tap is undone the same way
        self.assertFalse(self._is_18())
        self.assertFalse(RestrictedLine.objects.exists())
        self.assertEqual(self.client.get(LINES, {'order': self.order.id}).data, {'rows': []})

    def test_marking_a_line_that_has_a_product_marks_the_product_now_and_unmarking_clears_both(self):
        ProcessingRow.objects.filter(pk=self.pr.pk).update(matched_product=self.product)
        self.client.post(LINES, {'order': self.order.id, 'row': 1, 'on': True}, format='json')
        self.assertTrue(self._is_18())
        off = self.client.post(LINES, {'order': self.order.id, 'row': 1, 'on': False}, format='json')
        self.assertEqual(off.data, {'rows': []})
        self.assertFalse(self._is_18())
        self.assertFalse(RestrictedLine.objects.exists())

    def test_the_switch_on_a_product_saves_at_once(self):
        on = self.client.post('/api/inventory/age18/', {'product_id': self.product.id, 'on': True,
                                                        'processing_row_id': self.pr.id}, format='json')
        self.assertEqual((on.status_code, on.data), (200, {'age_18': True}))
        self.assertTrue(self._is_18())
        self.assertEqual(self.client.get(LINES, {'order': self.order.id}).data, {'rows': [1]})  # Preprocessing shows it
        off = self.client.post('/api/inventory/age18/', {'product_id': self.product.id, 'on': False}, format='json')
        self.assertEqual(off.data, {'age_18': False})
        self.assertFalse(self._is_18())
        self.assertEqual(self.client.post('/api/inventory/age18/', {'product_id': 999999, 'on': True}, format='json').status_code, 404)
        self.assertEqual(self.client.post('/api/inventory/age18/', {'product_id': self.product.id}, format='json').status_code, 400)

    def test_bad_asks_change_nothing(self):
        self.assertEqual(self.client.post(LINES, {'order': self.order.id, 'row': 99, 'on': True}, format='json').status_code, 400)
        self.assertEqual(self.client.post(LINES, {'order': self.order.id, 'row': 1}, format='json').status_code, 400)
        self.assertEqual(self.client.post(LINES, {'order': 999999, 'row': 1, 'on': True}, format='json').status_code, 404)
        self.assertFalse(RestrictedLine.objects.exists())

    def test_staff_only(self):
        outsider = APIClient()
        customer = get_user_model().objects.create_user(email='cust@example.com', first_name='C', last_name='U', password='pw')
        customer.groups.add(Group.objects.get_or_create(name='Customer')[0])
        outsider.force_authenticate(user=customer)
        self.assertEqual(outsider.post(LINES, {'order': self.order.id, 'row': 1, 'on': True}, format='json').status_code, 403)
        self.assertEqual(outsider.get('/api/inventory/age18/', {'product_id': self.product.id}).status_code, 403)
        self.assertEqual(APIClient().get(LINES, {'order': self.order.id}).status_code, 401)
