# Lecturer Guide — Session 06: Authentication & Pagination

## Session Overview
**Duration:** ~80 minutes (30 min theory + 50 min live coding)
**Goal:** Students add a complete auth system (register, login, logout) and protect all views. Pagination handles large datasets.
**Starting point:** Session 05 code — full CRUD works, but anyone can use it without logging in.

---

## What to Emphasize in This Session

### Core Concepts That MUST Land
1. **HTTP is stateless — sessions solve this** — Each HTTP request is independent. The server doesn't remember who you are between requests. Django sessions store a session ID in a cookie; the server maps it to user data. This is fundamental.
2. **`authenticate()` vs `login()`** — Two distinct steps:
   - `authenticate(username, password)` — checks credentials, returns User object or None
   - `login(request, user)` — creates a session, sets the cookie
3. **`@login_required` is just a decorator** — It checks `request.user.is_authenticated`. If False, it redirects to `LOGIN_URL`. Nothing magic — students should understand they can replicate this logic manually.
4. **`request.user` is always available** — Even for anonymous users (as `AnonymousUser`). Always check `user.is_authenticated` before using user-specific data.
5. **`Paginator` separates concerns** — Don't load 1000 objects into memory. `Paginator(queryset, 6)` gives you page-sized chunks. `get_page()` handles edge cases (invalid page numbers) gracefully.

### What NOT to Over-Explain
- Don't discuss JWT or OAuth — stick to Django's session-based auth
- Don't cover `django.contrib.auth` permission system in depth — that's session 07
- Don't discuss `SESSION_COOKIE_AGE` in detail — it's the homework

---

## Lecture Order (30 min)

### Block 1: HTTP Statelessness & Sessions (7 min)
Draw the problem:
```
Request 1: GET /login   → "who are you?" — server doesn't know
Request 2: POST /login  → "I'm Alice!"   — server says "ok"
Request 3: GET /dashboard → "who are you?" — server doesn't know again!
```
**Sessions solve this:**
- After login, server creates a session record in DB
- Server sends a `sessionid` cookie to browser
- Browser sends the cookie with every future request
- Server looks up `sessionid` → finds Alice → `request.user = alice`

Django handles ALL of this. `django.contrib.sessions` must be in `INSTALLED_APPS` (it is by default).

### Block 2: Django Auth System (8 min)
Show Django's built-in `User` model (it's already there from session 02).
Walk through the auth flow:
```python
# Check credentials
user = authenticate(request, username=username, password=password)
# user is either a User object or None

if user is not None:
    login(request, user)   # creates session, sets cookie
    return redirect('dashboard')
else:
    # show "invalid credentials" error
```
For logout:
```python
logout(request)   # clears the session
```

**Show `session-06/core/views.py:52-80`** — the full `login_view` and `logout_view`.

### Block 3: @login_required (5 min)
Show before/after:
```python
# Without protection — anyone can access
def project_create(request):
    ...

# With protection — redirect to login if not authenticated
@login_required
def project_create(request):
    ...
```
Show `settings.py` config:
```python
LOGIN_URL = 'core:login'
LOGIN_REDIRECT_URL = 'core:dashboard'
LOGOUT_REDIRECT_URL = 'core:home'
```
**Explain `?next=` parameter:** When `@login_required` redirects to login, it appends `?next=/projects/create/`. After login, the user is sent back to where they wanted to go. Show `views.py:65-67` — `next_url = request.GET.get('next', '')`.

### Block 4: Pagination (10 min)
Show the problem: what if there are 1000 projects?
```python
# Bad — loads everything
projects = Project.objects.all()

# Good — pagination
from django.core.paginator import Paginator

all_projects = Project.objects.all()
paginator = Paginator(all_projects, 6)       # 6 per page
page_number = request.GET.get('page')        # ?page=2 from URL
page_obj = paginator.get_page(page_number)   # handles invalid/missing pages
```
Show `views.py:107-125` — the full `project_list` view.

**Template usage:**
```html
{% for project in page_obj %}  <!-- iterate page_obj, NOT the full queryset -->
  ...
{% endfor %}

{% if page_obj.has_previous %}
  <a href="?page={{ page_obj.previous_page_number }}">Previous</a>
{% endif %}
```

---

## Live Coding Order (50 min)

> Reference files: `session-06/core/views.py`, `session-06/core/forms.py`, templates

### Step 1: RegisterForm in forms.py (5 min)
Add to `core/forms.py`:
```python
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

class RegisterForm(UserCreationForm):
    class Meta:
        model = User
        fields = ['username', 'password1', 'password2']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Apply Bootstrap classes to password fields
        self.fields['password1'].widget.attrs['class'] = 'form-control'
        self.fields['password2'].widget.attrs['class'] = 'form-control'
```

### Step 2: register_view (8 min)
```python
from django.contrib.auth import login, logout, authenticate

def register_view(request):
    if request.user.is_authenticated:
        return redirect('core:dashboard')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # auto-login after registration
            messages.success(request, f'Welcome, {user.username}!')
            return redirect('core:dashboard')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = RegisterForm()
    return render(request, 'core/register.html', {'form': form})
```
**Demo:** Register a new user → auto-login → redirect to dashboard.

### Step 3: login_view (7 min)
```python
def login_view(request):
    if request.user.is_authenticated:
        return redirect('core:dashboard')
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            next_url = request.GET.get('next', '')
            return redirect(next_url if next_url else 'core:dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'core/login.html', {})
```
**Show the `next_url` logic live:** Try visiting `/projects/create/` while logged out → notice `?next=/projects/create/` in the URL → login → see redirect to create page.

### Step 4: logout_view (3 min)
```python
def logout_view(request):
    if request.method == 'POST':
        logout(request)
        messages.info(request, 'You have been logged out.')
    return redirect('core:home')
```
**Explain POST-only:** Security — prevents logout via `<img src="/logout/">` cross-site.

### Step 5: dashboard view (5 min)
```python
@login_required
def dashboard(request):
    user_projects = Project.objects.filter(owner=request.user)
    assigned_tasks = Task.objects.filter(assigned_to=request.user)
    context = {
        'user_projects': user_projects,
        'assigned_tasks': assigned_tasks,
        ...
    }
    return render(request, 'core/dashboard.html', context)
```
Create `dashboard.html` with two sections: "My Projects" and "My Tasks".

### Step 6: Add @login_required to All Protected Views (3 min)
Add `@login_required` to: `project_list`, `project_detail`, `project_create`, `project_edit`, `project_delete`, `task_detail`, `task_create`, `task_edit`, `task_delete`.

**Demo:** Log out, try to visit `/projects/` → redirect to login.

### Step 7: Update settings.py (2 min)
```python
LOGIN_URL = 'core:login'
LOGIN_REDIRECT_URL = 'core:dashboard'
LOGOUT_REDIRECT_URL = 'core:home'
```

### Step 8: Update Navbar in base.html (5 min)
```html
{% if user.is_authenticated %}
  <li class="nav-item dropdown">
    <a class="nav-link dropdown-toggle" href="#">{{ user.username }}</a>
    <ul class="dropdown-menu">
      <li><a class="dropdown-item" href="{% url 'core:dashboard' %}">Dashboard</a></li>
      <li>
        <form method="post" action="{% url 'core:logout' %}">
          {% csrf_token %}
          <button type="submit" class="dropdown-item">Logout</button>
        </form>
      </li>
    </ul>
  </li>
{% else %}
  <li><a class="nav-link" href="{% url 'core:login' %}">Login</a></li>
  <li><a class="nav-link" href="{% url 'core:register' %}">Register</a></li>
{% endif %}
```

### Step 9: Add Pagination to project_list (5 min)
Update `project_list` view and template as shown in lecture.
**Demo:** Create 7+ projects → visit `/projects/?page=2`.

### Step 10: Add URL patterns (3 min)
```python
path('register/', views.register_view, name='register'),
path('login/', views.login_view, name='login'),
path('logout/', views.logout_view, name='logout'),
path('dashboard/', views.dashboard, name='dashboard'),
```

---

## Common Student Questions

| Question | Answer |
|---|---|
| "What's the difference between `login` (imported) and `login_view` (our function)?" | Django's `login()` function creates a session. Our `login_view` is the page that handles the login form and calls Django's `login()`. |
| "Why POST-only logout?" | Security — GET requests can be triggered by images/links from other sites |
| "What is `AnonymousUser`?" | When no one is logged in, Django sets `request.user` to `AnonymousUser`. It has `is_authenticated = False`. |
| "Can I access `request.user` in templates?" | Yes — `{{ user }}`, `{% if user.is_authenticated %}`. Django injects this via `auth` context processor. |
| "`page_obj.get_page()` vs `page_obj.page()`?" | `get_page()` is safe — handles out-of-range page numbers. `page()` raises `InvalidPage` exception. |

---

## Session Checkpoint
By the end, verify each student has:
- [ ] Register a new user account
- [ ] Login and see the dashboard
- [ ] Logout and verify redirect to homepage
- [ ] Trying `/projects/` while logged out redirects to login with `?next=`
- [ ] Creating 7+ projects and seeing pagination

## Homework Review (Start of Session 07)
Ask: "Can User A edit User B's project right now?" Demo it: log in as user A, create a project. Log in as user B, navigate to `/projects/1/edit/` directly. It works — that's the problem session 07 fixes.
