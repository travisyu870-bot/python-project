from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import get_object_or_404, redirect, render
from .forms import BlogPostForm
from .models import BlogPost


def index(request):
    # Reading is public, including posts written by other accounts.
    posts = BlogPost.objects.select_related('owner').all()
    return render(request, 'blogs/index.html', {'posts': posts})


def post(request, pk):
    record = get_object_or_404(BlogPost.objects.select_related('owner'), pk=pk)
    return render(request, 'blogs/post.html', {'post': record})


@login_required
def new_post(request):
    form = BlogPostForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        record = form.save(commit=False)
        record.owner = request.user
        record.save()
        messages.success(request, '文章已发布。')
        return redirect(record)
    return render(request, 'blogs/new_post.html', {'form': form})


@login_required
def edit_post(request, pk):
    # Authorization is part of object retrieval, BEFORE POST data is bound to a form.
    record = get_object_or_404(BlogPost, pk=pk, owner=request.user)
    form = BlogPostForm(request.POST if request.method == 'POST' else None, instance=record)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, '修改已保存。')
        return redirect(record)
    return render(request, 'blogs/edit_post.html', {'form': form, 'post': record})


def register(request):
    if request.user.is_authenticated:
        return redirect('blogs:index')
    form = UserCreationForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, '注册成功，可以开始写文章了。')
        return redirect('blogs:index')
    return render(request, 'registration/register.html', {'form': form})
