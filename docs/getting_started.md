# Getting Started & User Guide

This guide describes how to run and operate the Aegis Badges application locally and offline.

## 1. Installation & Environment Setup

### 1.1. Prerequisite
Ensure you have Python 3.8+ installed on your computer.

### 1.2. Setting Up the Virtual Environment
If you haven't already initialized the virtual environment, run:
```bash
python3 -m venv .venv
```

Activate the virtual environment:
- **On Linux/macOS**:
  ```bash
  source .venv/bin/activate
  ```
- **On Windows**:
  ```bash
  .venv\Scripts\activate
  ```

### 1.3. Installing Dependencies
Install the required packages (Django, Pillow for images):
```bash
pip install -r requirements.txt
```

---

## 2. Database Initialization & Admin Setup

### 2.1. Run Database Migrations
Apply migrations to build the SQLite database file (`db.sqlite3`):
```bash
python manage.py migrate
```

### 2.2. Create an Admin Account (Superuser)
A default admin superuser account has already been created for testing:
* **Username**: `admin`
* **Password**: `admin`
* **Email**: `admin@example.com`

If you want to create a different superuser account manually, run:
```bash
python manage.py createsuperuser
```
Follow the prompt instructions to configure your username, email, and password.

---

## 3. Running the Server

Start the local Django development server:
```bash
python manage.py runserver
```

Open your browser and navigate to:
- App Portal: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- Django Standard Admin Panel: [http://127.0.0.1:8000/django-admin/](http://127.0.0.1:8000/django-admin/)

---

## 4. Platform Workflows

Here is a step-by-step walkthrough to test the badging ecosystem:

### Step 1: Organization Registration
1. Click **Join** or navigate to `/register/org/`.
2. Register an organization (e.g., username: `acme`, Org Name: `ACME Corp`, email: `contact@acme.org`).
3. After registration, trying to log in will display a message stating the account is pending administrator approval.

### Step 2: Administrator Approval
1. Log in with your Superuser account created in **Step 2.2**.
2. Click **Admin Dashboard** in the top navbar.
3. Under **Organization Approvals**, you will see ACME Corp. Click **Approve**.
4. The metrics will auto-refresh dynamically in the header!

### Step 3: Propose Badge Templates
1. Log out, and log in with your organization account (`acme`).
2. You will be redirected to the **Organization Dashboard** (or click it in the navbar).
3. Fill out the **Propose Badge Template** form:
   - **Title**: `Python Master`
   - **Description**: `Demonstrates expert proficiency in Python scripting, algorithms, and architectures.`
   - **Image**: Upload any PNG/JPG image file.
4. Click **Submit Proposal**. It will show as "Pending" in the proposed badges list.

### Step 4: Approve the Badge Design
1. Log back in as the Admin (Superuser).
2. Go to **Admin Dashboard**.
3. Under **Badge Proposal Requests**, you will see "Python Master" requested by ACME Corp.
4. Click **Approve**. The badge state becomes active, and the admin metrics increment.

### Step 5: Register a Participant
1. Log out, and register as a regular participant (e.g., username: `jane`, First Name: `Jane`, Last Name: `Doe`, email: `jane@example.com`).
2. Log in as Jane. View her profile — it is currently empty of badges.

### Step 6: Allot the Badge
1. Log back in as the Organization (`acme`).
2. In the **Organization Dashboard**, the **Allot Badge to Participant** form is now active (since you have an approved template).
3. Select **Jane** from the recipient dropdown, and select the **Python Master** badge from the badge dropdown.
4. Click **Award Badge**. The assignment is created, showing up in the allotments table.

### Step 7: Liking & Showcasing
1. Log in as Jane (or browse her profile at `/profile/jane/` as any visitor).
2. You will see Jane's profile displays the gorgeous "Python Master" badge issued by ACME Corp.
3. Click the **Heart Icon** (Like button) on the badge card.
4. The like count updates immediately from `0` to `1` using HTMX without a page reload! Click again to unlike.

### Step 8: Revoking Badges
1. Log in as the Organization (`acme`).
2. In the allotments list, click **Revoke** next to Jane's assignment.
3. Accept the confirmation prompt. The allotment row disappears instantly from the dashboard.
4. Jane's profile will no longer show the badge.
