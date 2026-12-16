from django.conf import settings
from django.db import models


class BlogPost(models.Model):
    # 每篇文章归属一个账号，删除账号时一并删除其文章。
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                              related_name="posts", verbose_name="作者")
    title = models.CharField("标题", max_length=120)
    text = models.TextField("正文")
    date_added = models.DateTimeField("发布时间", auto_now_add=True)

    class Meta:
        # 发布时间相同时按主键升序排列，保证首页顺序稳定。
        ordering = ["date_added", "pk"]
        verbose_name = verbose_name_plural = "博文"

    def __str__(self):
        return self.title
