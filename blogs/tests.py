from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import BlogPost


class BlogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user("lin")
        cls.other = User.objects.create_user("yu")
        cls.post = BlogPost.objects.create(owner=cls.author, title="原题", text="原文")
        cls.edit = reverse("edit_post", args=[cls.post.pk])
        cls.data = {"title": "新标题", "text": "新正文", "owner": cls.other.pk}

    def test_public_order_and_tie(self):
        other = BlogPost.objects.create(owner=self.other, title="另一篇", text="内容")
        for offset, expected in [(-1, [other, self.post]), (0, [self.post, other])]:
            BlogPost.objects.filter(pk=other.pk).update(
                date_added=self.post.date_added + timedelta(days=offset)
            )
            response = self.client.get("/")
            self.assertQuerySetEqual(response.context["posts"], expected)
            self.assertContains(response, "内容")
            self.assertContains(response, "原文")
            self.assertNotContains(response, self.edit)

    def test_guest_write_redirects(self):
        for path in (reverse("new_post"), self.edit):
            for method in (self.client.get, self.client.post):
                self.assertRedirects(method(path), "/login/?next=" + path)
        self.assertEqual(BlogPost.objects.count(), 1)

    def test_signup_and_login(self):
        credentials = {"username": "newuser", "password": "demo-only-9287Z!"}
        response = self.client.post("/signup/", {
            "username": credentials["username"], "password1": credentials["password"],
            "password2": credentials["password"],
        })
        self.assertRedirects(response, "/")
        self.assertIn("_auth_user_id", self.client.session)
        self.client.post("/logout/")
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertRedirects(self.client.post("/login/", credentials), "/")

    def test_create_ignores_supplied_owner(self):
        self.client.force_login(self.author)
        self.assertRedirects(self.client.post(reverse("new_post"), self.data), "/")
        self.assertEqual(BlogPost.objects.get(title="新标题").owner, self.author)

    def test_owner_updates_in_place(self):
        self.client.force_login(self.author)
        self.assertContains(self.client.get(self.edit), "原文")
        self.assertRedirects(self.client.post(self.edit, self.data), "/")
        post = BlogPost.objects.get()
        self.assertEqual((post.title, post.text), ("新标题", "新正文"))
        self.assertEqual(post.owner, self.author)
        self.assertEqual(post.date_added, self.post.date_added)

    def test_denied_before_form_binding(self):
        self.client.force_login(self.other)
        with patch("blogs.views.PostForm") as form:
            self.assertEqual(self.client.get(self.edit).status_code, 403)
            self.assertEqual(self.client.post(self.edit, self.data).status_code, 403)
            form.assert_not_called()
        self.post.refresh_from_db()
        self.assertEqual((self.post.title, self.post.text), ("原题", "原文"))

    def test_invalid_input(self):
        self.client.force_login(self.author)
        for title, text in [(" ", "内容"), ("标题", " "), ("字" * 121, "内容")]:
            response = self.client.post(reverse("new_post"), {"title": title, "text": text})
            self.assertTrue(response.context["form"].errors)
        self.assertEqual(BlogPost.objects.count(), 1)

    def test_missing_post(self):
        self.client.force_login(self.author)
        self.assertEqual(self.client.get("/posts/999/edit/").status_code, 404)

    def test_admin_ownership(self):
        admin = User.objects.create_superuser("editor")
        self.client.force_login(admin)
        self.client.post(reverse("admin:blogs_blogpost_add"), self.data)
        self.assertEqual(BlogPost.objects.get(title="新标题").owner, admin)
        path = reverse("admin:blogs_blogpost_change", args=[self.post.pk])
        self.assertEqual(self.client.post(path, self.data).status_code, 403)
        self.post.refresh_from_db()
        self.assertEqual(self.post.text, "原文")
