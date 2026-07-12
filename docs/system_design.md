# System Design: Badges App

This document outlines the architecture, database schema, user roles, permission workflows, and UI design of the offline Badges application.

## 1. Overview
The Badges application is a Django-based monolithic web application that allows users to showcase earned badges on their profiles, organizations to issue and revoke badges, and administrators to approve organizations and badge requests. The application is built using a lightweight frontend stack: **Django Templates + Tailwind CSS + Alpine.js + HTMX**, ensuring no Node.js compilation steps are needed, and the app runs completely offline.

---

## 2. Architecture & Tech Stack
- **Backend Framework**: Django 4.2+ (Python)
- **Database**: SQLite (built-in, suitable for offline/local environment)
- **Frontend Stack**:
  - **Django Templates**: Server-side rendering.
  - **Tailwind CSS (v3)**: Modern utility-first CSS framework (loaded locally for offline use).
  - **HTMX**: For dynamic, AJAX-like interactions (like, approve, revoke, allot, search) without full-page reloads.
  - **Alpine.js**: For lightweight client-side interactions (modals, dropdowns, tabs).
- **Static Assets**: Stored locally in `static/` directory to facilitate a 100% offline workflow.

---

## 3. Database Schema

### 3.1. User Model (`User`)
Inherits from Django's `AbstractUser` to support customization.
- `username`: CharField (Unique)
- `email`: EmailField (Unique)
- `is_org`: BooleanField (Default: `False`) - Marks the user as an organization.
- `is_approved_org`: BooleanField (Default: `False`) - Admin approval status for organizations.
- `org_name`: CharField (Nullable) - Public display name for the organization.
- `org_description`: TextField (Nullable) - Bio/description of the organization.
- `bio`: TextField (Nullable) - Bio/description for individual participants.
- `profile_picture`: ImageField (Uploads to `profiles/`, Nullable)

### 3.2. Badge Model (`Badge`)
Represents a badge template created by an organization.
- `title`: CharField
- `description`: TextField
- `image`: ImageField (Uploads to `badges/`, stored physically under `assets/badges/` using dynamic media configuration)
- `created_by`: ForeignKey (`User`, related_name=`created_badges`, cascade on delete) - Must be an organization.
- `is_approved`: BooleanField (Default: `False`) - Approved by Admin.
- `created_at`: DateTimeField (Auto now add)

### 3.3. BadgeAssignment Model (`BadgeAssignment`)
Represents an instance of a badge awarded to a participant.
- `badge`: ForeignKey (`Badge`, related_name=`assignments`, cascade)
- `recipient`: ForeignKey (`User`, related_name=`received_badges`, cascade) - Must be a regular user.
- `assigned_by`: ForeignKey (`User`, related_name=`allotted_assignments`, cascade) - The issuing organization.
- `assigned_at`: DateTimeField (Auto now add)
- *Constraints*: Unique together (`badge`, `recipient`) ensures a participant cannot hold duplicates of the same badge.

### 3.4. Like Model (`Like`)
Represents a user liking someone's assigned badge on their profile.
- `user`: ForeignKey (`User`, related_name=`likes_given`, cascade)
- `badge_assignment`: ForeignKey (`BadgeAssignment`, related_name=`likes`, cascade)
- `created_at`: DateTimeField (Auto now add)
- *Constraints*: Unique together (`user`, `badge_assignment`) enforces one like per assignment per user.

---

## 4. User Roles and Workflows

### 4.1. Admin (Superuser)
- Access to custom admin panel (and Django standard admin).
- Approve registered Organizations (activates them to create badges).
- Approve requested Badges (permits organizations to assign them).
- View statistics and audit trails.

### 4.2. Organization
- Register as an organization (starts inactive, awaiting admin approval).
- Propose new badges (upload title, description, and badge image).
- Issue approved badges to registered participants.
- Revoke issued badges.
- Manage organization profile.

### 4.3. Participant (Regular User)
- Register and manage profile (CRUD).
- View other participants' profiles and see their badges.
- Like badges on user profiles (toggles like count instantly via HTMX).

---

## 5. Directory Structure
```
mybadges/
│
├── assets/
│   └── badges/            # Physical folder for badge image uploads
│
├── static/
│   ├── css/
│   │   └── tailwind.min.css # Offline Tailwind stylesheet
│   └── js/
│       ├── htmx.min.js      # Offline HTMX library
│       └── alpine.min.js    # Offline Alpine.js library
│
├── docs/
│   └── system_design.md   # System Design Document (this file)
│
├── badges_project/        # Django project settings
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── badges_app/            # Main Django app
│   ├── migrations/
│   ├── templates/         # UI HTML files
│   │   ├── base.html
│   │   ├── index.html
│   │   ├── login.html
│   │   ├── register.html
│   │   ├── profile.html
│   │   ├── org_dashboard.html
│   │   └── admin_dashboard.html
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── views.py
│   └── urls.py
│
├── requirements.txt
├── manage.py
└── db.sqlite3
```
