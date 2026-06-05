"""
TeamFlow Views — Session 06

Added: Authentication views (login, logout, register), Dashboard,
       @login_required decorators on all project/task views,
       Pagination on project list (6 per page).
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from .models import Project, Task, UserProfile
from .forms import ProjectForm, TaskForm, RegisterForm, UserProfileForm
from django.contrib.auth import authenticate

def home(request):
    user = authenticate(
	request,
	username="username1",
	password="02071986Xrdfgdfgdfgp"
	)
    print("my user: ",type(user),user)

    context = {
        'title': 'TeamFlow',
        'tagline': 'Team Task Management Made Simple',
        'project_count': Project.objects.count(),
        'task_count': Task.objects.count(),
    }
    return render(request, 'core/home.html', context)


# ─── Authentication Views ──────────────────────────────────────────────────────

def register_view(request):
    """
    User registration view.
    Creates a new User and logs them in immediately after registration.
    """
    if request.user.is_authenticated:
        return redirect('core:dashboard')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # Log the user in automatically
            messages.success(request, f'Welcome to TeamFlow, {user.username}! Your account has been created.')
            return redirect('core:dashboard')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = RegisterForm()

    return render(request, 'core/register.html', {'form': form})


def login_view(request):
    """User login view using Django's authenticate() function."""
    if request.user.is_authenticated:
        return redirect('core:dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            # Redirect to 'next' parameter if present, otherwise to dashboard
            next_url = request.GET.get('next', '')
            if next_url:
                return redirect(next_url)
            return redirect('core:dashboard')
        else:
            messages.error(request, 'Invalid username or password. Please try again.')

    return render(request, 'core/login.html', {})


def logout_view(request):
    """Logout view — only accepts POST for security."""
    if request.method == 'POST':
        logout(request)
        messages.info(request, 'You have been logged out successfully.')
    return redirect('core:home')


@login_required
def dashboard(request):
    """
    Personal dashboard showing the logged-in user's projects and assigned tasks.

    @login_required redirects unauthenticated users to the login page.
    """
    user_projects = Project.objects.filter(owner=request.user).select_related('owner')
    assigned_tasks = Task.objects.filter(assigned_to=request.user).select_related('project')

    context = {
        'user_projects': user_projects,
        'user_projects_count': user_projects.count(),
        'assigned_tasks': assigned_tasks,
        'assigned_tasks_count': assigned_tasks.count(),
        'todo_tasks': assigned_tasks.filter(status='todo').count(),
        'in_progress_tasks': assigned_tasks.filter(status='in_progress').count(),
        'done_tasks': assigned_tasks.filter(status='done').count(),
    }
    return render(request, 'core/dashboard.html', context)


# ─── Project Views ─────────────────────────────────────────────────────────────
from django.db.models import Q



@login_required
def project_list(request):
    # Read filter values from the URL query string
    q    = request.GET.get('q', '').strip()
    role = request.GET.get('role', '')
    print("query params while pagination: ",q, role)
    # Base queryset — only projects the user belongs to
    # projects = Project.objects.filter(
    #     Q(owner=request.user) | Q(members=request.user)
    # ).distinct()
    projects = Project.objects.all()
    # Filter 1: search by name
    if q:
        projects = projects.filter(name__icontains=q)

    # Filter 2: role — owner or member
    if role == 'owner':
        projects = projects.filter(owner=request.user)
    elif role == 'member':
        projects = projects.filter(members=request.user)

    paginator = Paginator(projects, 3)
    page_obj  = paginator.get_page(request.GET.get('page'))

    return render(request, 'core/project_list.html', {
        'page_obj':    page_obj,
        'total_count': projects.count(),
        'q':           q,
        'role':        role,
    })


from datetime import date

def annotate_days_remaining(tasks):
    today = date.today()
    for task in tasks:
        if task.deadline:
            task.days_remaining = (task.deadline - today).days
        else:
            task.days_remaining = None
    return tasks

@login_required
def project_detail(request, pk):
    project = get_object_or_404(Project, pk=pk)
    tasks = project.tasks.all().select_related('assigned_to')

    annotate_days_remaining(tasks)
    
    return render(request, 'core/project_detail.html', {
        'project': project,
        'tasks': tasks,
        'task_count': tasks.count(),
        'todo_count': tasks.filter(status='todo').count(),
        'in_progress_count': tasks.filter(status='in_progress').count(),
        'done_count': tasks.filter(status='done').count(),
    })


@login_required
def project_create(request):
    if request.method == 'POST':
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.owner = request.user
            project.save()
            messages.success(request, f'Project "{project.name}" created successfully!')
            return redirect('core:project_detail', pk=project.pk)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = ProjectForm()

    return render(request, 'core/project_form.html', {
        'form': form, 'action': 'Create', 'title': 'Create New Project',
    })


@login_required
def project_edit(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if request.method == 'POST':
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            messages.success(request, f'Project "{project.name}" updated successfully!')
            return redirect('core:project_detail', pk=project.pk)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = ProjectForm(instance=project)

    return render(request, 'core/project_form.html', {
        'form': form, 'project': project,
        'action': 'Edit', 'title': f'Edit Project: {project.name}',
    })


@login_required
def project_delete(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if request.method == 'POST':
        name = project.name
        project.delete()
        messages.success(request, f'Project "{name}" deleted.')
        return redirect('core:project_list')
    return render(request, 'core/project_confirm_delete.html', {'project': project})


# ─── Task Views ────────────────────────────────────────────────────────────────

@login_required
def task_detail(request, pk):
    task = get_object_or_404(Task, pk=pk)
    print("has perms: ",request.user, request.user.has_perm('core.change_task'))
    is_owner  = task.project.owner == request.user
    is_member = task.project.members.filter(pk=request.user.pk).exists()

    today = date.today()
    
    if task.deadline:
        if (task.deadline - today).days >= 0:
        
            task.days_remaining = (task.deadline - today).days 
        else:
            task.days_remaining = 'Overdue'
    else:
        task.days_remaining = None
    
    return render(request, 'core/task_detail.html', {
        
        'task': task, 
        'project': task.project,
        'can_edit':   request.user.has_perm('core.change_task') and (is_owner or is_member),
        'can_delete': request.user.has_perm('core.delete_task') and is_owner,
       
    })

from django.core.exceptions import PermissionDenied 
from django.contrib.auth.decorators import login_required, permission_required

@permission_required('core.add_task', raise_exception=True) 
@login_required
def task_create(request, project_pk):
    project = get_object_or_404(Project, pk=project_pk)
    if not project.owner == request.user:                    # object-level: must own this project
        raise PermissionDenied
    
    if request.method == 'POST':
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.project = project
            task.save()
            messages.success(request, f'Task "{task.title}" created!')
            return redirect('core:project_detail', pk=project.pk)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = TaskForm()

    return render(request, 'core/task_form.html', {
        'form': form, 'project': project,
        'action': 'Create', 'title': f'Add Task to {project.name}',
    })

@permission_required('core.change_task', raise_exception=True) 
@login_required
def task_edit(request, pk):
    task = get_object_or_404(Task, pk=pk)
    project = task.project

    is_owner  = task.project.owner == request.user
    is_member = task.project.members.filter(pk=request.user.pk).exists()
    if not (is_owner or is_member):                          # object-level: owner or project member
        raise PermissionDenied
    
    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task)
        if form.is_valid():
            form.save()
            messages.success(request, f'Task "{task.title}" updated!')
            return redirect('core:task_detail', pk=task.pk)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = TaskForm(instance=task)

    return render(request, 'core/task_form.html', {
        'form': form, 'task': task, 'project': project,
        'action': 'Edit', 'title': f'Edit Task: {task.title}',
    })


@login_required
def task_delete(request, pk):
    task = get_object_or_404(Task, pk=pk)
    project = task.project
    if request.method == 'POST':
        title = task.title
        task.delete()
        messages.success(request, f'Task "{title}" deleted.')
        return redirect('core:project_detail', pk=project.pk)
    return render(request, 'core/task_confirm_delete.html', {'task': task, 'project': project})




@login_required
def profile_view(request):
    profile, created = UserProfile.objects\
        .get_or_create(user=request.user)

    if request.method == 'POST':
        form = UserProfileForm(
            request.POST,
            request.FILES,  # ← CRITICAL
            instance=profile
        )
        if form.is_valid():
            form.save()
            messages.success(request,
                'Profile updated!')
            return redirect('core:profile')
    else:
        form = UserProfileForm(instance=profile)

    return render(request,
        'core/profile.html',
        {'form': form, 'profile': profile})
