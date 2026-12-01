from django.test import TestCase
from django.urls import reverse


class TestBatonUrls(TestCase):
    def test_can_reverse_app_list(self):
        self.assertEqual(reverse('baton-app-list-json'), '/baton/app-list-json/')

    def test_can_reverse_object_switch(self):
        self.assertEqual(reverse('baton-object-switch'), '/baton/object-switch/')
