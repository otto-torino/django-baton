import shutil
import struct
import tempfile
import zlib

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import translation

from baton.models import BatonProfile
from baton.profile import avatar_url

MEDIA = tempfile.mkdtemp()


def png(name="me.png"):
    raw = b"\x00" + b"\xe6\x78\x28" * 8
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)  # noqa: E731
    body = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 8, 1, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
    return SimpleUploadedFile(name, body, content_type="image/png")


def project_avatar(user):
    return f"/avatars/{user.username}.png"


@override_settings(MEDIA_ROOT=MEDIA)
class TestBatonProfile(TestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.staff = User.objects.create_user("staff", "staff@otto.to.it", "staff", is_staff=True)
        self.other = User.objects.create_user("other", "other@otto.to.it", "other", is_staff=True)
        # with the language of the admin of the testapp (LANGUAGE_CODE is en-us)
        with translation.override("en"):
            self.url = reverse("admin:baton_profile")
        self.client.login(username="staff", password="staff")

    def test_only_the_staff(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)
        User.objects.create_user("user", "user@otto.to.it", "user")
        self.client.login(username="user", password="user")
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_upload_replace_and_remove(self):
        # a member of the staff without permissions sets their own avatar
        response = self.client.post(self.url, {"avatar": png()})
        self.assertEqual(response.status_code, 302)
        first = BatonProfile.objects.get(user=self.staff).avatar
        self.assertTrue(first.name.startswith(f"baton/avatars/{self.staff.pk}-"))
        # shown in the header
        self.assertContains(self.client.get("/admin/", follow=True), first.url)
        # replaced: the old file goes
        self.client.post(self.url, {"avatar": png()})
        second = BatonProfile.objects.get(user=self.staff).avatar
        self.assertNotEqual(first.name, second.name)
        self.assertFalse(first.storage.exists(first.name))
        # removed: the file goes, the header shows the initial
        self.client.post(self.url, {"avatar-clear": "on"})
        self.assertFalse(BatonProfile.objects.get(user=self.staff).avatar)
        self.assertFalse(second.storage.exists(second.name))
        # the others are not touched
        self.assertFalse(BatonProfile.objects.filter(user=self.other).exclude(avatar="").exists())

    def test_only_images_not_too_large(self):
        response = self.client.post(self.url, {"avatar": SimpleUploadedFile("me.svg", b"<svg onload='x()'/>", "image/svg+xml")})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(BatonProfile.objects.get(user=self.staff).avatar)
        large = SimpleUploadedFile("me.png", b"\x89PNG" + b"0" * (2 * 1024 * 1024), "image/png")
        response = self.client.post(self.url, {"avatar": large})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(BatonProfile.objects.get(user=self.staff).avatar)

    @override_settings(BATON={**settings.BATON, "AVATAR": "app.tests.test_profile.project_avatar"})
    def test_the_avatar_of_the_project(self):
        self.assertEqual(avatar_url(self.staff), "/avatars/staff.png")
        # its page says where it comes from, without the form
        response = self.client.get(self.url)
        self.assertContains(response, "/avatars/staff.png")
        self.assertNotContains(response, 'type="file"')
