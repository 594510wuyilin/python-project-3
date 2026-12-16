from django import forms

from .models import BlogPost


class PostForm(forms.ModelForm):
    class Meta:
        model = BlogPost
        # 只允许用户编辑标题和正文，忽略随请求提交的作者和发布时间。
        fields = ("title", "text")
        widgets = {"text": forms.Textarea(attrs={"rows": 6})}
