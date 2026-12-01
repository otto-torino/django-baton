import shutil
import struct
import tempfile
import zlib

from django.contrib.auth import get_user_model
from django.test import override_settings
from playwright.sync_api import expect

from .utils import PlaywrightTestCase

MEDIA = tempfile.mkdtemp()


def png():
    raw = b"\x00" + b"\x28\xa0\x78" * 8
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)  # noqa: E731
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 8, 1, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


@override_settings(MEDIA_ROOT=MEDIA)
class TestBatonAvatar(PlaywrightTestCase):
    """The avatar of the user of the testapp (app.User), shown by Baton in the header
    (BATON['AVATAR']); the change form of the users in tabs."""

    viewport = {"width": 1400, "height": 900}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA, ignore_errors=True)
        super().tearDownClass()

    def test_set_in_the_change_form_of_the_user(self):
        admin = get_user_model().objects.get(username="admin")
        page = self.login(f"/admin/app/user/{admin.pk}/change/")
        self.wait_baton_ready()
        expect(page.locator(".b-underline-nav .b-tab")).to_have_text(["Account", "Personal info", "Permissions", "Important dates"])
        avatar = page.locator("#user-tools > button.baton-avatar")
        # no avatar yet: the initial
        expect(avatar.locator("img")).to_have_count(0)
        page.locator(".b-underline-nav .b-tab", has_text="Personal info").click()
        page.set_input_files("#id_avatar", files=[{"name": "me.png", "mimeType": "image/png", "buffer": png()}])
        page.locator("input[name=_continue]").first.click()
        self.wait_baton_ready()
        expect(avatar.locator("img")).to_have_attribute("src", "/media/avatars/me.png")
