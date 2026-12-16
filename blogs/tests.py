from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command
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
        # 故意提交其他用户的编号，检查新建和编辑时是否都忽略该字段。
        cls.data = {"title": "新标题", "text": "新正文", "owner": cls.other.pk}

    def test_logout_rejects_get(self):
        self.client.force_login(self.author)
        response = self.client.get(reverse("logout"))
        self.assertEqual(response.status_code, 405)
        self.assertEqual(self.client.session["_auth_user_id"], str(self.author.pk))

    def test_permission_page_in_both_debug_modes(self):
        self.client.force_login(self.other)
        for debug in (True, False):
            with self.subTest(debug=debug), self.settings(DEBUG=debug):
                with self.assertLogs("django.request", level="WARNING"):
                    response = self.client.get(self.edit)
                self.assertTemplateUsed(response, "403.html")
                self.assertContains(response, "只有作者可以修改自己的文章。", status_code=403)

    def test_empty_post_binds_create_and_edit_forms(self):
        self.client.force_login(self.author)
        for path in (reverse("new_post"), self.edit):
            with self.subTest(path=path):
                response = self.client.post(path, {})
                self.assertEqual(response.status_code, 200)
                form = response.context["form"]
                self.assertTrue(form.is_bound)
                self.assertFalse(form.data)
                for field in ("title", "text"):
                    self.assertTrue(form.has_error(field, "required"))
                self.assertEqual(BlogPost.objects.count(), 1)
                self.post.refresh_from_db()
                self.assertEqual((self.post.title, self.post.text), ("原题", "原文"))

    def test_login_returns_to_requested_edit_page(self):
        password = "test-only-return-2026"
        self.author.set_password(password)
        self.author.save(update_fields=["password"])
        page = self.client.get(self.edit, follow=True)
        login_url = reverse("login") + "?next=" + self.edit
        self.assertEqual(page.redirect_chain, [(login_url, 302)])
        self.assertContains(page, f'name="next" value="{self.edit}"')
        response = self.client.post(login_url, {
            "username": self.author.username,
            "password": password,
            "next": page.context["next"],
        }, follow=True)
        self.assertRedirects(response, self.edit)
        self.assertEqual(response.context["form"].instance.pk, self.post.pk)
        self.assertContains(response, "原文")

    def test_public_order_and_tie(self):
        other = BlogPost.objects.create(owner=self.other, title="另一篇", text="内容")
        for offset, expected in [(-1, [other, self.post]), (0, [self.post, other])]:
            BlogPost.objects.filter(pk=other.pk).update(
                date_added=self.post.date_added + timedelta(days=offset)
            )
            if offset == -1:
                # 对照组只按主键排序，结果应与按时间排序相反。
                self.assertEqual(list(BlogPost.objects.order_by("pk")), [self.post, other])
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
        # 即使原文未变，视图也可能已处理表单，因此还要检查构造函数是否被调用。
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

    def test_empty_home(self):
        BlogPost.objects.all().delete()
        response = self.client.get("/")
        self.assertContains(response, "还没有文章。")
        self.assertNotContains(response, "<article>")

    def test_title_at_limit(self):
        self.client.force_login(self.author)
        # 与 121 字的拒绝用例配对，确认长度上限本身仍可保存。
        title = "字" * 120
        data = {"title": title, "text": "正文"}
        self.assertRedirects(self.client.post(reverse("new_post"), data), "/")
        self.assertEqual(BlogPost.objects.get(title=title).owner, self.author)
        self.assertRedirects(self.client.post(self.edit, data), "/")
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, title)
        self.assertEqual(BlogPost.objects.count(), 2)

    def test_invalid_edit_preserves_post(self):
        self.client.force_login(self.author)
        for title, text, field in [(" ", "新正文", "title"), ("新标题", " ", "text"),
                                   ("字" * 121, "新正文", "title")]:
            with self.subTest(field=field, length=len(title)):
                response = self.client.post(self.edit, {"title": title, "text": text})
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context["form"].errors)
                self.post.refresh_from_db()
                self.assertEqual((self.post.title, self.post.text), ("原题", "原文"))
                self.assertEqual(BlogPost.objects.count(), 1)


class SamplePostsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        # 先建 lin 再建 editor，验证样例按用户名关联作者，不依赖账号创建顺序。
        cls.lin = User.objects.create_user("lin")
        cls.editor = User.objects.create_superuser("editor")
        call_command("loaddata", "sample_posts", verbosity=0)

    def test_restore_samples(self):
        self.assertEqual(list(BlogPost.objects.values_list("title", "owner__username")), [
            ("文山湖的早晨", "editor"), ("雨后的图书馆", "editor"), ("傍晚的操场", "lin"),
        ])
        self.assertContains(self.client.get("/"), "绕操场走了三圈。")

    def test_edit_links_and_denial(self):
        self.client.force_login(self.lin)
        response = self.client.get("/")
        for post in BlogPost.objects.all():
            link = reverse("edit_post", args=[post.pk])
            if post.owner_id == self.lin.pk:
                self.assertContains(response, link)
            else:
                self.assertNotContains(response, link)
                self.assertContains(self.client.get(link), "只有作者可以修改自己的文章。",
                                    status_code=403)
        self.client.logout()
        response = self.client.get("/")
        for post in BlogPost.objects.all():
            self.assertContains(response, post.text)
            self.assertNotContains(response, reverse("edit_post", args=[post.pk]))
