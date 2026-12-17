import json
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

from django.forms import Textarea
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from party.admin import EventAdminForm, NationalLeadershipAdminForm, NewsAdminForm
from party.models.locations import County, Constituency, Ward
from party.models.membership import Membership
from party.serializers import FinancialDocumentSerializer
from party.widgets import TiptapWidget


class FinancialDocumentDownloadUrlTests(SimpleTestCase):
    @patch('party.serializers.private_download_url', return_value='https://cloudinary.test/download')
    def test_document_url_uses_cloudinary_private_download(self, mock_private_download_url):
        document = SimpleNamespace(
            document=SimpleNamespace(name='media/financial-documents/statement.pdf'),
        )

        url = FinancialDocumentSerializer().get_document_url(document)

        self.assertEqual(url, 'https://cloudinary.test/download')
        mock_private_download_url.assert_called_once_with(
            'media/financial-documents/statement.pdf',
            format=None,
            resource_type='raw',
            type='upload',
            attachment=True,
        )

    def test_document_url_is_empty_without_a_file(self):
        document = SimpleNamespace(document=None)

        self.assertIsNone(FinancialDocumentSerializer().get_document_url(document))


class TiptapAdminWidgetTests(TestCase):
    def test_rich_text_admin_forms_use_tiptap_only_for_content_fields(self):
        rich_text_fields = (
            (NewsAdminForm, 'content'),
            (EventAdminForm, 'content'),
            (NationalLeadershipAdminForm, 'bio'),
        )

        for form_class, field_name in rich_text_fields:
            with self.subTest(form=form_class.__name__, field=field_name):
                self.assertIsInstance(form_class.base_fields[field_name].widget, TiptapWidget)

        self.assertIsInstance(NewsAdminForm.base_fields['description'].widget, Textarea)
        self.assertNotIsInstance(NewsAdminForm.base_fields['description'].widget, TiptapWidget)

    def test_widget_loads_compiled_editor_assets(self):
        media = TiptapWidget().media

        self.assertIn('party/js/tiptap-admin.js', media._js)
        self.assertIn('party/css/tiptap-admin.css', media._css['all'])


class MembershipPaystackTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.county = County.objects.create(name='Test County')
        self.constituency = Constituency.objects.create(name='Test Constituency', county=self.county)
        self.ward = Ward.objects.create(name='Test Ward', constituency=self.constituency)
        self.payload = {
            'reference': 'paystack-test-reference',
            'membership': {
                'membership_type': 'bronze',
                'first_name': 'Test',
                'last_name': 'Member',
                'email': 'member@example.com',
                'phone': '+254700000000',
                'age': 30,
                'gender': 'other',
                'occupation': 'Tester',
                'county': self.county.id,
                'constituency': self.constituency.id,
                'ward': self.ward.id,
            },
        }

    @override_settings(PAYSTACK_SECRET_KEY='test-secret', PAYMENTS_ENABLED=True)
    @patch('party.views.views.urlopen')
    @patch.object(Membership, 'is_free_registration_period', return_value=False)
    def test_verified_paystack_payment_creates_completed_guest_membership(self, mock_free_period, mock_urlopen):
        mock_urlopen.return_value = BytesIO(json.dumps({
            'status': True,
            'data': {
                'status': 'success',
                'reference': 'paystack-test-reference',
                'currency': 'KES',
                'amount': 500000,
                'customer': {'email': 'member@example.com'},
            },
        }).encode())

        response = self.client.post(
            '/api/memberships/verify-payment/',
            self.payload,
            format='json',
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['payment_status'], 'completed')
        self.assertEqual(response.data['payment_method'], 'paystack')
        self.assertEqual(response.data['transaction_id'], self.payload['reference'])
        self.assertEqual(Membership.objects.count(), 1)
        mock_urlopen.assert_called_once()

    @override_settings(PAYSTACK_SECRET_KEY='test-secret', PAYMENTS_ENABLED=True)
    @patch('party.views.views.urlopen')
    @patch.object(Membership, 'is_free_registration_period', return_value=False)
    def test_repeating_verified_reference_does_not_create_duplicate_membership(self, mock_free_period, mock_urlopen):
        mock_urlopen.return_value = BytesIO(json.dumps({
            'status': True,
            'data': {
                'status': 'success',
                'reference': 'paystack-test-reference',
                'currency': 'KES',
                'amount': 500000,
                'customer': {'email': 'member@example.com'},
            },
        }).encode())
        first_response = self.client.post(
            '/api/memberships/verify-payment/',
            self.payload,
            format='json',
        )
        second_response = self.client.post(
            '/api/memberships/verify-payment/',
            self.payload,
            format='json',
        )

        self.assertEqual(first_response.status_code, 201)
        self.assertEqual(second_response.status_code, 200)
        self.assertEqual(Membership.objects.count(), 1)
        mock_urlopen.assert_called_once()

    @override_settings(PAYSTACK_SECRET_KEY='test-secret', PAYMENTS_ENABLED=True)
    @patch('party.views.views.urlopen')
    @patch.object(Membership, 'is_free_registration_period', return_value=False)
    def test_payment_with_wrong_amount_does_not_create_membership(self, mock_free_period, mock_urlopen):
        mock_urlopen.return_value = BytesIO(json.dumps({
            'status': True,
            'data': {
                'status': 'success',
                'reference': 'paystack-test-reference',
                'currency': 'KES',
                'amount': 1,
                'customer': {'email': 'member@example.com'},
            },
        }).encode())

        response = self.client.post(
            '/api/memberships/verify-payment/',
            self.payload,
            format='json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Membership.objects.count(), 0)

    @override_settings(PAYSTACK_SECRET_KEY=None, PAYMENTS_ENABLED=True)
    def test_payment_verification_requires_backend_secret_key(self):
        response = self.client.post(
            '/api/memberships/verify-payment/',
            self.payload,
            format='json',
        )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(Membership.objects.count(), 0)

    @patch.object(Membership, 'is_free_registration_period', return_value=True)
    def test_paid_plan_registration_is_free_before_deadline(self, mock_free_period):
        payload = {
            **self.payload['membership'],
            'membership_type': 'mca',
            'membership_reference': 'DEP-TEST-001',
            'dep_bus_membership_status': 'yes',
            'membership_status_confirmed': True,
            'electoral_county': self.county.id,
            'electoral_constituency': self.constituency.id,
            'electoral_ward': self.ward.id,
            'full_name': 'Test Member',
            'national_id_number': '12345678',
            'date_of_birth': '1990-01-01',
            'sub_county': 'Test Sub-County',
            'whatsapp_number': '+254700000000',
            'aspirant_details': {'motivation': 'Serve the community'},
        }
        response = self.client.post('/api/memberships/public/', payload, format='json')

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['payment_status'], 'completed')
        self.assertEqual(response.data['amount'], '0.00')
        self.assertEqual(response.data['county'], 'Test County')
        self.assertEqual(response.data['constituency'], 'Test Constituency')
        self.assertEqual(response.data['ward'], 'Test Ward')
        self.assertEqual(response.data['electoral_county'], 'Test County')
        self.assertEqual(response.data['electoral_constituency'], 'Test Constituency')
        self.assertEqual(response.data['electoral_ward'], 'Test Ward')
        self.assertEqual(Membership.objects.count(), 1)

    @patch.object(Membership, 'is_free_registration_period', return_value=False)
    def test_public_endpoint_rejects_paid_plan_after_deadline_but_keeps_mwananchi_free(self, mock_free_period):
        payload = {
            **self.payload['membership'],
            'membership_type': 'mca',
            'membership_reference': 'DEP-TEST-001',
            'dep_bus_membership_status': 'yes',
            'membership_status_confirmed': True,
            'electoral_county': self.county.id,
            'electoral_constituency': self.constituency.id,
            'electoral_ward': self.ward.id,
        }
        response = self.client.post('/api/memberships/public/', payload, format='json')

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Membership.objects.count(), 0)

        payload = {
            **self.payload['membership'],
            'membership_type': 'mwananchi',
        }
        response = self.client.post('/api/memberships/public/', payload, format='json')

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['payment_status'], 'completed')
        self.assertEqual(Membership.objects.count(), 1)

    @override_settings(PAYSTACK_SECRET_KEY='test-secret', PAYMENTS_ENABLED=True)
    @patch('party.views.views.urlopen')
    @patch.object(Membership, 'is_free_registration_period', return_value=False)
    def test_youth_pwd_rate_is_verified_and_saved(self, mock_free_period, mock_urlopen):
        self.payload['membership'].update({
            'membership_type': 'mca',
            'membership_category': 'youth_pwd',
            'membership_reference': 'DEP-TEST-001',
            'dep_bus_membership_status': 'yes',
            'membership_status_confirmed': True,
            'electoral_county': self.county.id,
            'electoral_constituency': self.constituency.id,
            'electoral_ward': self.ward.id,
        })
        mock_urlopen.return_value = BytesIO(json.dumps({
            'status': True,
            'data': {
                'status': 'success',
                'reference': 'paystack-test-reference',
                'currency': 'KES',
                'amount': 250000,
                'customer': {'email': 'member@example.com'},
            },
        }).encode())

        response = self.client.post(
            '/api/memberships/verify-payment/',
            self.payload,
            format='json',
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['membership_category'], 'youth_pwd')
        self.assertEqual(response.data['amount'], '2500.00')

    @patch.object(Membership, 'is_free_registration_period', return_value=True)
    def test_aspirant_application_requires_membership_reference(self, mock_free_period):
        payload = {
            **self.payload['membership'],
            'membership_type': 'mca',
            'dep_bus_membership_status': 'no',
            'membership_status_confirmed': False,
        }
        response = self.client.post('/api/memberships/public/', payload, format='json')

        self.assertEqual(response.status_code, 400)
        self.assertIn('membership_reference', response.data)
        self.assertEqual(Membership.objects.count(), 0)
