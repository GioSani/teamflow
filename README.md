# Session 06 — Authentication & Pagination

## What Was Added in This Session

Building on Session 05, we added user authentication and access control:

1. **Authentication views** in `core/views.py`:
   - `register_view` — creates a new user account and logs them in
   - `login_view` — authenticates with username/password, supports `?next=` redirect
   - `logout_view` — POST-only logout (security best practice)

2. **`RegisterForm`** in `core/forms.py` — extends `UserCreationForm`

3. **`@login_required` decorator** on all project and task views:
   - Unauthenticated users are redirected to the login page
   - `LOGIN_URL = 'core:login'` configured in settings

4. **Dashboard** — personal view showing the user's own projects and assigned tasks

5. **Pagination** on `project_list`:
   - `Paginator(queryset, 6)` — 6 projects per page
   - `page_obj = paginator.get_page(page_number)` — handles invalid pages gracefully
   - Template shows Previous/Next buttons and page numbers

6. **Updated navbar** — conditionally shows Login/Register or Username dropdown + Logout

## Key Concepts Introduced

- **`authenticate()`** — checks credentials, returns User or None
- **`login()` / `logout()`** — start/end a session
- **`@login_required`** — decorator that protects views from unauthenticated access
- **`request.user`** — the currently logged-in user
- **`user.is_authenticated`** — template variable for conditional rendering
- **`UserCreationForm`** — Django's built-in registration form
- **`Paginator`** — splits a QuerySet into pages
- **`page_obj.has_other_pages`**, **`page_obj.has_previous`**, **`page_obj.has_next`**

## How to Run

```bash
cd session-06
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

## What to Observe

1. Visit **http://127.0.0.1:8000/register/** — create a new account
2. After registering, you're automatically logged in and redirected to your dashboard
3. Try visiting **http://127.0.0.1:8000/projects/** while logged out — you'll be redirected to login
4. Log in, then notice the navbar shows your username with a dropdown
5. Create 7+ projects, then visit `/projects/?page=2` to see the second page
6. Check `settings.py` for `LOGIN_URL`, `LOGIN_REDIRECT_URL`, `LOGOUT_REDIRECT_URL`

## What's Next

In **Session 07**, we will add object-level permissions so users can only edit their own projects, and add member management to invite team members.
