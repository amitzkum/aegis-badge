# Test Suite Documentation

This document describes the structure, coverage, and execution instructions of the test suite implemented for the Aegis Badges application.

---

## 1. Overview & Setup

The application features a comprehensive test suite targeting models, forms, page routes, role-based permission checks, and dynamic HTMX asynchronous endpoints. 

Tests are defined inside [tests.py](file:///home/amitkr/dev/gitprojects/mybadges/badges_app/tests.py).

### Running the Test Suite
To execute the tests in your virtual environment:
```bash
# 1. Activate the environment
source .venv/bin/activate

# 2. Run Django's test manager
python manage.py test
```

---

## 2. Test Specifications

### 2.1. Model and Database Constraints (`ModelTests`)
Tests verify database integrity and custom property attributes.

* **`test_user_creation`**:
  * Asserts that participant accounts (`is_org=False`) and organization accounts (`is_org=True`) are created with the correct role properties.
  * Asserts that `str(user)` returns the organization's display name or username correctly.
* **`test_badge_creation`**:
  * Asserts that badge templates start with `is_approved=False` (pending admin approval) when first proposed.
* **`test_badge_assignment_multiples_allowed`**:
  * Asserts that a badge assignment is successfully created.
  * Asserts that multiple allotments of the same badge design to the same recipient can be created successfully in the database.
* **`test_like_uniqueness`**:
  * Asserts that a participant can successfully like an allotted badge on a profile.
  * Asserts that double-liking the same badge assignment raises a database `IntegrityError` (prevents like count manipulation).

---

### 2.2. Views & Role-Based Permissions (`ViewTests`)
Tests verify that resources are correctly isolated based on authentication status and user roles.

* **`test_public_pages_accessible`**:
  * Asserts that the Landing Portal (`/`), Explore Directory (`/explore/`), and public profiles (`/profile/<username>/`) are publicly accessible (returning HTTP `200 OK`) and render their correct HTML templates.
* **`test_badge_detail_page`**:
  * Asserts that approved badge detail pages return HTTP `200 OK`.
  * Asserts that unapproved badge detail pages return HTTP `404 Not Found` (protecting unapproved/pending designs).
* **`test_org_dashboard_permission_checks`**:
  * Asserts that unauthenticated guest users are redirected to login (`302`).
  * Asserts that regular participants are blocked with a `403 Forbidden`.
  * Asserts that unapproved organizations are blocked with a `403 Forbidden`.
  * Asserts that approved organizations successfully access the workstation panel (`200 OK`).
* **`test_admin_dashboard_permission_checks`**:
  * Asserts that guest users are redirected to login (`302`).
  * Asserts that regular participants or organizations are blocked with a `403 Forbidden`.
  * Asserts that administrators (superusers) successfully load the Command Center (`200 OK`).
* **`test_auto_approve_badge_creation`**:
  * Asserts that approved organizations can create new badges using the workstation form, and these badges are saved with their approval status preset to `True`.
* **`test_login_redirection_flows`**:
  * Asserts that administrators logging in via the login form are directly redirected to the Admin Command Center (`admin_dashboard`).
  * Asserts that approved organizations logging in via the login form are directly redirected to the Organization Workstation panel (`org_dashboard`).
  * Asserts that participants logging in are redirected to the onboarding landing page (`home`).

---

### 2.3. Asynchronous HTMX Endpoints (`ViewTests`)
Tests verify the return payloads and structural effects of AJAX endpoints.

* **`test_htmx_badge_liking`**:
  * Simulates a `POST` request to the like toggle endpoint as a logged-in participant.
  * Asserts that the response code is `200 OK` and returns a partial HTML fragment containing the incremented like count (`1`).
  * Asserts that a second toggle post removes the like object and returns a fragment containing the decremented like count (`0`).
* **`test_htmx_admin_approval`**:
  * Logs in as Superuser.
  * Simulates a `POST` request to approve an organization; asserts that `is_approved_org` is set to `True`.
  * Simulates a `POST` request to approve a badge; asserts that `is_approved` is set to `True`.
* **`test_htmx_badge_revocation`**:
  * Asserts that participants are blocked (`403`) from revoking credentials.
  * Asserts that the issuing organization can successfully revoke (delete) a badge assignment.
* **`test_htmx_admin_deletions`**:
  * Asserts that administrators can delete any user or badge template, verifying that the database record is removed.
* **`test_notifications_system`**:
  * Asserts that awarding a badge automatically creates a notification for the recipient.
  * Asserts that the notification bell endpoint returns a partial HTML fragment containing the notification.
  * Asserts that dismissing a notification correctly sets `is_dismissed` and `is_read` to `True`.
* **`test_following_system`**:
  * Asserts that a logged-in user can follow another user or organization, yielding a dynamic "Following" button.
  * Asserts that a push notification is automatically generated for the followed user.
  * Asserts that a subsequent toggle deletes the follow record and reverts the button to "Follow".
  * Asserts that self-following is blocked and returns `403 Forbidden`.

---

## 3. Solved Incompatibilities

### 3.1. Python 3.14 Monkeypatch
Because the local environment runs on pre-release **Python 3.14**, Django 4.2's default `RequestContext.__copy__` handler fails during tests when storing context snapshots (raising `AttributeError: 'super' object has no attribute 'dicts'`).

To resolve this without modifying external library files, we implemented a custom manual cloning handler at the top of the test suite:
```python
def patch_django_context_copy_for_python314():
    def custom_copy(self):
        duplicate = self.__class__.__new__(self.__class__)
        duplicate.dicts = self.dicts[:]
        if hasattr(self, 'request'):
            duplicate.request = self.request
        if hasattr(self, 'template_processors'):
            duplicate.template_processors = self.template_processors
        return duplicate
    
    Context.__copy__ = custom_copy
    RequestContext.__copy__ = custom_copy

patch_django_context_copy_for_python314()
```
This guarantees test suite execution stability across Python 3.8 to 3.14.
