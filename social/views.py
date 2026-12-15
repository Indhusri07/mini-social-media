from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .forms import PostForm, ProfileForm
from .models import Profile, Post, Comment, Like, Follow


def register(request):
    form = UserCreationForm(request.POST or None)
    if form.is_valid():
        user = form.save()
        Profile.objects.create(user=user)
        login(request, user)
        return redirect('home')
    return render(request, 'social/register.html', {'form': form})


@login_required
def home(request):
    form = PostForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect('home')
    context = {
        'form': form,
        'posts': Post.objects.all(),
        'liked_ids': Like.objects.filter(user=request.user).values_list('post_id', flat=True),
        'following_ids': Follow.objects.filter(follower=request.user).values_list('following_id', flat=True),
    }
    return render(request, 'social/home.html', context)


@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    text = request.POST.get('text', '').strip()
    if request.method == 'POST' and text:
        Comment.objects.create(post=post, author=request.user, text=text[:300])
    return redirect('home')


@login_required
@require_POST
def toggle_like(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    like, created = Like.objects.get_or_create(post=post, user=request.user)
    if not created:
        like.delete()
    return JsonResponse({'liked': created, 'count': post.likes.count()})


@login_required
@require_POST
def toggle_follow(request, user_id):
    target = get_object_or_404(User, id=user_id)
    if target == request.user:
        return JsonResponse({'error': 'self'}, status=400)
    follow, created = Follow.objects.get_or_create(follower=request.user, following=target)
    if not created:
        follow.delete()
    return JsonResponse({'following': created})


@login_required
def profile(request, username):
    person = get_object_or_404(User, username=username)
    info, _ = Profile.objects.get_or_create(user=person)
    context = {
        'person': person,
        'info': info,
        'posts': person.posts.all(),
    }
    return render(request, 'social/profile.html', context)


@login_required
def edit_profile(request):
    info, _ = Profile.objects.get_or_create(user=request.user)
    form = ProfileForm(request.POST or None, request.FILES or None, instance=info)
    if form.is_valid():
        form.save()
        return redirect('profile', username=request.user.username)
    return render(request, 'social/edit_profile.html', {'form': form})