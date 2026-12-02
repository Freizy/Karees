from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import UserProfile, UserRole
from inventory.models import InventoryItem
from sales.models import Customer, SalesOrder, SalesOrderItem

User = get_user_model()


class SalesInvoiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='salesuser', password='StrongPass123!')
        self.profile = self.user.userprofile
        UserRole.objects.create(user=self.user, role='sales')

        self.customer = Customer.objects.create(
            name='Test Customer',
            customer_type='retail',
            phone='0200000000',
            location='Accra',
        )
        self.item = InventoryItem.objects.create(
            name='Karees Juice',
            sku='KJ-001',
            item_type='finished_good',
            unit_of_measure='piece',
            reorder_level=5,
            current_stock=20,
            unit_cost=12,
        )
        self.order = SalesOrder.objects.create(
            customer=self.customer,
            order_date=date.today(),
            status='dispatched',
            created_by=self.user,
        )
        SalesOrderItem.objects.create(
            order=self.order,
            item=self.item,
            quantity=2,
            unit_price=15,
        )

    def test_salesperson_can_view_invoice_for_dispatched_order(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('sales_order_invoice', args=[self.order.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invoice')
        self.assertContains(response, self.order.order_number)
        self.assertContains(response, self.customer.name)

    def test_salesperson_can_download_invoice_pdf_for_dispatched_order(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('sales_order_invoice_pdf', args=[self.order.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
