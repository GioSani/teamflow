# Filtering with Pagination
## TeamFlow — Session 06

---

## 1. What We Are Building

A filter bar above the project list that lets users:
- Search projects by name
- Filter by role — projects they own vs. projects they joined

Pagination already exists. The main challenge is making filters and pagination work **together**.

---

## 2. How Filters Work — The Core Idea

Filters are just extra parameters in the URL query string.

```
/projects/?q=teamflow&role=owner&page=2
   │           │          │        │
   │           │          │        └── pagination (already existed)
   │           │          └─────────── new filter: role
   │           └────────────────────── new filter: search term
   └────────────────────────────────── the view URL
```

The view reads these values with `request.GET.get(...)`, narrows the queryset, then paginates the result. No new models, no new URLs — just reading from the URL and filtering the queryset.

---

## 3. View Changes — `core/views.py`

### Before (pagination only)

```python
@login_required
def project_list(request):
    all_projects = Project.objects.filter(
        Q(owner=request.user) | Q(members=request.user)
    ).distinct()

    paginator = Paginator(all_projects, 3)
    page_obj  = paginator.get_page(request.GET.get('page'))

    return render(request, 'core/project_list.html', {
        'page_obj':    page_obj,
        'total_count': all_projects.count(),
    })
```

### After (filters + pagination)

```python
@login_required
def project_list(request):
    # Step 1 — read filter values from the URL
    q    = request.GET.get('q', '').strip()
    role = request.GET.get('role', '')

    # Step 2 — start with the base queryset
    projects = Project.objects.filter(
        Q(owner=request.user) | Q(members=request.user)
    ).distinct()

    # Step 3 — apply filters if the user provided them
    if q:
        projects = projects.filter(name__icontains=q)

    if role == 'owner':
        projects = projects.filter(owner=request.user)
    elif role == 'member':
        projects = projects.filter(members=request.user)

    # Step 4 — paginate the already-filtered queryset
    paginator = Paginator(projects, 3)
    page_obj  = paginator.get_page(request.GET.get('page'))

    # Step 5 — pass q and role back so the template can use them
    return render(request, 'core/project_list.html', {
        'page_obj':    page_obj,
        'total_count': projects.count(),
        'q':           q,
        'role':        role,
    })
```

### What each step does

| Step | What happens |
|---|---|
| Read filter values | `request.GET.get('q', '')` reads `?q=...` from the URL. Empty string default means "no filter". |
| Base queryset | Same as before — only the user's own projects. |
| Apply filters | Each `if` block narrows the queryset further. If the value is empty, the block is skipped — no filtering. |
| Paginate | Pagination now runs on the filtered result, not all projects. |
| Pass back to template | `q` and `role` are sent to the template so the form stays filled in and pagination links stay correct. |

### `icontains` explained

```python
projects.filter(name__icontains=q)
```

- `icontains` = case-insensitive contains
- `name__icontains='team'` matches `"TeamFlow"`, `"My Team"`, `"TEAM project"` — any case

---

## 4. Template Changes — `project_list.html`

### Add the filter form

Place this above the project cards, after the page heading:

```html
<form method="get" class="row g-2 mb-4">
    <div class="col-sm-6">
        <input type="text" name="q" value="{{ q }}"
               class="form-control" placeholder="Search by name...">
    </div>
    <div class="col-sm-4">
        <select name="role" class="form-select">
            <option value="">All projects</option>
            <option value="owner"  {% if role == 'owner' %}selected{% endif %}>My projects (owner)</option>
            <option value="member" {% if role == 'member' %}selected{% endif %}>Projects I joined</option>
        </select>
    </div>
    <div class="col-sm-2">
        <button type="submit" class="btn btn-outline-primary w-100">Filter</button>
    </div>
</form>
```

**Key points:**
- `method="get"` — submitting the form puts values in the URL (`?q=...&role=...`), not the request body. This is correct for filters.
- `value="{{ q }}"` — keeps the search term visible after the form is submitted.
- `{% if role == 'owner' %}selected{% endif %}` — keeps the dropdown on the right option after submit.

### Fix pagination links

Without this fix, clicking "Next page" resets the filters back to empty.

**Before:**
```html
<a class="page-link" href="?page={{ page_obj.previous_page_number }}">Previous</a>
```

**After:**
```html
<a class="page-link" href="?q={{ q }}&role={{ role }}&page={{ page_obj.previous_page_number }}">Previous</a>
```

Apply the same change to all three pagination links (Previous, page numbers, Next).

---

## 5. The Problem Pagination Links Must Solve

Imagine a user searches for `"team"` and gets 9 results across 3 pages.

Without the fix, page 2 link is `?page=2` — which loads page 2 of **all** projects, not the filtered ones.

With the fix, page 2 link is `?q=team&role=&page=2` — which loads page 2 of the **filtered** results.

```
User types "team" → submits form
URL becomes: ?q=team&role=&page=1   (9 results, page 1 of 3)

Clicks "Next" →
URL becomes: ?q=team&role=&page=2   ✓ filter preserved
             ?page=2                ✗ filter lost (broken)
```

The fix is simply to include `q` and `role` in every pagination link — which is why the view passes them back to the template context.

---

## 6. How It All Connects

```
User fills in the form and clicks Filter
           │
           ▼
Browser sends GET /projects/?q=team&role=owner
           │
           ▼
View reads:  q = "team",  role = "owner"
           │
           ▼
Queryset filtered: name contains "team" AND user is owner
           │
           ▼
Paginator runs on the filtered queryset
           │
           ▼
Template renders cards + form with values filled in
         + pagination links with ?q=team&role=owner&page=N
```
