# Django Group-Based Permission Guide
## TeamFlow — Session 06

---

## 1. Concept Overview

Django's permission system has two layers that work together:

| Layer | What it answers | How |
|---|---|---|
| **Model-level** | Can this user perform this action type at all? | Django `Group` + `Permission` |
| **Object-level** | Can this user act on this specific record? | Manual checks in the view |

Both layers are required. Template checks are UX only — they hide buttons but never replace view-level security.

---

## 2. Permission Matrix

### Model-level (Group permissions)

| Action | Django Permission | Admin | Project Manager | Developer | Viewer |
|---|---|:---:|:---:|:---:|:---:|
| View task | `core.view_task`           | Y | Y | Y | Y |
| Create task | `core.add_task`          | Y | Y | N | N |
| Edit task | `core.change_task`         | Y | Y | Y | N |
| Delete task | `core.delete_task`       | Y | Y | N | N |
| View project | `core.view_project`     | Y | Y | Y | Y |
| Create project | `core.add_project`    | Y | Y | N | N |
| Edit project | `core.change_project`   | Y | Y | N | N |
| Delete project | `core.delete_project` | Y | Y | N | N |

### Object-level (who can act on which specific task)

| Action | Project Owner | Project Member | Task Assignee | Non-member |
|---|:---:|:---:|:---:|:---:|
| View task           | Y | Y | Y | N |
| Create task         | Y | N | N | N |
| Edit task           | Y | Y | N | N |
| Assign task to user | Y | N | N | N |
| Delete task         | Y | N | N | N |

> **Key insight:** Model-level permission alone lets any `project_manager` edit anyone's tasks.
> Object-level check alone is fragile and inconsistent (the current bug in the codebase).
> Both together implement the full matrix correctly.

---

## 3. Why Two Layers — The Intersection

Think of the two matrices as two filters that a request must pass through **in sequence**. Failing either one denies access.

```
Request comes in
      │
      ▼
┌─────────────────────────────────┐
│  Layer 1: Model-level (Group)   │  "Is this user's ROLE allowed to
│  has_perm('core.change_task')   │   perform this type of action?"
└─────────────────────────────────┘
      │ pass                │ fail → 403 Forbidden
      ▼
┌─────────────────────────────────┐
│  Layer 2: Object-level          │  "Is this user allowed to act on
│  is_owner or is_member          │   THIS specific task?"
└─────────────────────────────────┘
      │ pass                │ fail → 403 Forbidden
      ▼
   Access granted
```

### Why Layer 1 alone is not enough

The model-level matrix only knows about **roles**, not **data**. If we only check `has_perm('core.change_task')`:

- A `project_manager` user can edit **every task in the entire system** — including tasks in projects they have nothing to do with.
- A `developer` user can edit tasks in projects they are **not a member of**.

The group permission answers *"what kind of thing can you do?"* but has no concept of ownership or membership.

### Why Layer 2 alone is not enough

The object-level check knows about **data** but nothing about **roles**. If we only check `is_owner or is_member`:

- A `viewer` user who somehow becomes a project member could edit tasks — even though their role should be read-only.
- Nothing stops a future developer from forgetting to add the check to a new view, silently opening a security gap. This is **exactly the bug that exists right now** in `task_edit` and `task_delete`.

### The intersection is the real permission

The effective permission for each user is the **intersection** of both matrices:

```
Effective permission = Group allows it  AND  Object allows it
```

Concrete example for **editing a task**:

| User | Group check (`change_task`) | Object check (`is_owner or is_member`) | Result |
|---|:---:|:---:|:---:|
| Viewer | ✗ | — | Denied at Layer 1 |
| Developer, not a member of this project | ✓ | ✗ | Denied at Layer 2 |
| Developer, member of this project | ✓ | ✓ | **Allowed** |
| Project Manager, not a member | ✓ | ✗ | Denied at Layer 2 |
| Project Manager, owner of this project | ✓ | ✓ | **Allowed** |

This is why the two checks always appear together in every view — removing either one breaks a different part of the security model.

---

## 4. Existing Security Gaps in the Codebase

Before implementing permissions, these views have **no ownership check at all**:

| View | File | Problem |
|---|---|---|
| `task_edit` | `core/views.py:239` | Any logged-in user can edit any task |
| `task_delete` | `core/views.py:260` | Any logged-in user can delete any task |
| `project_edit` | `core/views.py:173` | Any logged-in user can edit any project |
| `project_delete` | `core/views.py:193` | Any logged-in user can delete any project |

Only `task_create` has a manual check (`views.py:218`), but it does not check group permissions.

---

## 5. Setup — Create Groups in Admin Dashboard

Go to **Django Admin → Authentication and Authorization → Groups → Add Group**

### Group: `project_manager`

Filter the permissions list by "core" and select:

```
core | task    | Can add task
core | task    | Can change task
core | task    | Can delete task
core | task    | Can view task
core | project | Can add project
core | project | Can change project
core | project | Can delete project
core | project | Can view project
```

### Group: `developer`

```
core | task    | Can view task
core | task    | Can change task
core | project | Can view project
```

### Group: `viewer`

```
core | task    | Can view task
core | project | Can view project
```

### Assign Users to Groups

**Admin → Users → select a user → scroll to "Groups" → add the appropriate group → Save**

---

## 6. Views — Permission Enforcement

### Imports needed

```python
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied
```

### task_detail — pass permission flags to template

```python
@login_required
def task_detail(request, pk):
    task = get_object_or_404(Task, pk=pk)
    is_owner  = task.project.owner == request.user
    is_member = task.project.members.filter(pk=request.user.pk).exists()

    return render(request, 'core/task_detail.html', {
        'task': task,
        'project': task.project,
        'can_edit':   request.user.has_perm('core.change_task') and (is_owner or is_member),
        'can_delete': request.user.has_perm('core.delete_task') and is_owner,
    })
```

### task_create — model-level + object-level

```python
@login_required
@permission_required('core.add_task', raise_exception=True)  # model-level: must be project_manager
def task_create(request, project_pk):
    project = get_object_or_404(Project, pk=project_pk)
    if not project.owner == request.user:                    # object-level: must own this project
        raise PermissionDenied
    # ... rest of view unchanged
```

### task_edit — model-level + object-level

```python
@login_required
@permission_required('core.change_task', raise_exception=True)  # model-level: project_manager or developer
def task_edit(request, pk):
    task = get_object_or_404(Task, pk=pk)
    is_owner  = task.project.owner == request.user
    is_member = task.project.members.filter(pk=request.user.pk).exists()
    if not (is_owner or is_member):                          # object-level: owner or project member
        raise PermissionDenied
    # ... rest of view unchanged
```

### task_delete — model-level + object-level

```python
@login_required
@permission_required('core.delete_task', raise_exception=True)  # model-level: must be project_manager
def task_delete(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if not task.project.owner == request.user:               # object-level: must own this project
        raise PermissionDenied
    # ... rest of view unchanged
```

### project_edit — fix missing check

```python
@login_required
@permission_required('core.change_project', raise_exception=True)
def project_edit(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if not project.owner == request.user:                    # was missing entirely
        raise PermissionDenied
    # ... rest of view unchanged
```

### project_delete — fix missing check

```python
@login_required
@permission_required('core.delete_project', raise_exception=True)
def project_delete(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if not project.owner == request.user:                    # was missing entirely
        raise PermissionDenied
    # ... rest of view unchanged
```

---

## 7. Templates — Permission Checks

### task_detail.html — action buttons

Use context flags passed from the view (never trust template checks alone for security):

```html
{% if can_edit %}
    <a href="{% url 'core:task_edit' task.pk %}">Edit Task</a>
{% endif %}

{% if can_delete %}
    <a href="{% url 'core:task_delete' task.pk %}">Delete Task</a>
{% endif %}
```

### project_detail.html — "Add Task" button

```html
{% if perms.core.add_task and project.owner == request.user %}
    <a href="{% url 'core:task_create' project.pk %}">+ Add Task</a>
{% endif %}
```

### Navigation — show/hide links by group

```html
{% if perms.core.add_project %}
    <a href="{% url 'core:project_create' %}">New Project</a>
{% endif %}
```

---

## 8. How the Layers Stack

```
@permission_required('core.add_task')    →  blocks entire view if wrong group
if not project.owner == request.user     →  blocks if right group, wrong object
context flags (can_edit, can_delete...)  →  hides buttons in template (UX)
{% if perms.core.add_task %}             →  hides nav links by group (UX)
```

Template checks are convenience only. The view is the real security boundary.

---

## 9. Testing Checklist

| Scenario | Expected result |
|---|---|
| Viewer tries to open `/tasks/1/edit/` directly | 403 Forbidden |
| Developer tries to delete a task via URL | 403 Forbidden |
| Developer opens task detail | No Edit/Delete buttons |
| Project owner opens task detail | Sees Edit and Delete controls |
| Non-member guesses a task URL | 403 Forbidden |
| project_manager who is NOT the owner tries to edit | 403 Forbidden |
