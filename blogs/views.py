from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from .forms import PostForm
from .models import BlogPost


def index(request):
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
    form = PostForm(request.POST if request.method == "POST" else None, instance=post)
    if form.is_valid():
        form.save()
        return redirect("index")
    return render(request, "blogs/editor.html", {"form": form, "editing": True})
