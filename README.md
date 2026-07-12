# Aegis Badges Platform

Aegis Badges is a gamified local-first credentialing and showcase engine built using **Django**, **SQLite**, **HTMX**, and **Alpine.js**. The platform enables organizations to design and allot badge credentials, allows participants to showcase achievements with progress-tier card frames, and lets users follow and engage with one another through interactive likes and notifications.

---

## 1. Features
* **Role-Based Workstations**: Automated login redirects route administrators to the Admin Panel, approved organizations to the Organization Dashboard, and participants to the Home showcase portal.
* **Asynchronous Interaction (HTMX)**: Dynamic inline deletions, approvals, likes toggles, and notification dismissals function instantly without page reloads.
* **Notification System**: Triggers notifications for badge allotments, follows, and likes. Bell indicator is embedded in navbar with state preservation (doesn't close on action).
* **16-Tier Gamified Progress Frames**: Profile achievement cards dynamically morph their borders and glows (from slate to red, gold, emerald, and up to animated chromatic rainbow loop) based on the number of times a badge has been awarded to a user.
* **Following System**: Users can follow and unfollow participants and organizations with dynamic button toggles.

---

## 2. Installation & Setup

### 2.1. Prerequisites
Ensure you have **Python 3.8+** installed.

### 2.2. Environment Setup
1. Initialize a virtual environment:
   ```bash
   python3 -m venv .venv
   ```
2. Activate the virtual environment:
   - **Linux/macOS**: `source .venv/bin/activate`
   - **Windows**: `.venv\Scripts\activate`
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

---

## 3. Database Initialization & Admin Setup

To run a clean deployment (the pre-seeded database has been removed for pushing):

### 3.1. Apply Database Migrations
Create a fresh SQLite database and generate the schema structures:
```bash
python manage.py migrate
```

### 3.2. Create the Admin User (Superuser)
To access the Admin Panel and approve organizations or badges, create a superuser:
```bash
python manage.py createsuperuser
```
Follow the command line prompts to enter a **username**, **email address**, and **password**.

### 3.3. Seed Mock Development Data (Optional)
If you want to quickly test the application with pre-loaded mock organizations, participants, badges, and likes, run the seed script:
```bash
python scratch/seed_db.py
```
*Note: This creates mock accounts like `alice`, `bob`, `google`, and `mit` (all passwords default to `password123`).*

---

## 4. Running the Application
Start the local Django server:
```bash
python manage.py runserver
```
Visit the portals in your web browser:
* App Portal: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
* Django Native Admin: [http://127.0.0.1:8000/django-admin/](http://127.0.0.1:8000/django-admin/)

---

## 5. Running the Test Suite
The app includes 16 unit and integration tests verifying models, HTMX endpoints, and redirection flows. Run them using:
```bash
python manage.py test
```

For detailed specifications about tests, see [docs/testing.md](file:///home/amitkr/dev/gitprojects/mybadges/docs/testing.md).
