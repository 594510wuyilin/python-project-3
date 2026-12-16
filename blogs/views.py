from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from .forms import PostForm
from .models import BlogPost


def index(request):
    # 首页逐篇显示作者名，联表读取可避免每篇文章再查一次用户表。
    posts = BlogPost.objects.select_related("owner")
    return render(request, "blogs/index.html", {"posts": posts})


def signup(request):
    form = UserCreationForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        login(request, form.save())
        return redirect("index")
    return render(request, "blogs/account.html", {"form": form, "signup": True})


@login_required
def new_post(request):
    form = PostForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        # 先取得未写入数据库的实例，补上当前登录用户后再保存。
        post = form.save(commit=False)
        post.owner = request.user
        post.save()
        return redirect("index")
    return render(request, "blogs/editor.html", {"form": form})


@login_required
def edit_post(request, pk):
    post = get_object_or_404(BlogPost, pk=pk)
    # GET 和 POST 均在绑定表单前检查所有权。
    if post.owner_id != request.user.pk:
        raise PermissionDenied
    # 绑定原有实例，让 GET 回填原文、POST 更新同一条记录。
    form = PostForm(request.POST if request.method == "POST" else None, instance=post)
    if form.is_valid():
        form.save()
        return redirect("index")
    return render(request, "blogs/editor.html", {"form": form, "editing": True})
