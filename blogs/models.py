from django.conf import settings
from django.db import models


class BlogPost(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                              related_name="posts", verbose_name="作者")
    title = models.CharField("标题", max_length=120)
    text = models.TextField("正文")
    date_added = models.DateTimeField("发布时间", auto_now_add=True)

    class Meta:
        ordering = ["date_added", "pk"]
        verbose_name = verbose_name_plural = "博文"

    def __str__(self):
        return self.title
