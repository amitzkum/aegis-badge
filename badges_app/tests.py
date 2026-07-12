import copy
from django.test import TestCase, Client
from django.urls import reverse
from django.db.utils import IntegrityError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.template.context import Context, RequestContext
from badges_app.models import User, Badge, BadgeAssignment, Like, Follow

# Monkeypatch Django template context copying to support pre-release Python 3.14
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


class ModelTests(TestCase):
    def setUp(self):
        # Create a sample participant
        self.participant = User.objects.create_user(
            username='test_participant',
            password='password123',
            email='part@test.com',
            is_org=False
        )
        # Create a sample organization (approved)
        self.org = User.objects.create_user(
            username='test_org',
            password='password123',
            email='org@test.com',
            is_org=True,
            is_approved_org=True,
            org_name='Test Org'
        )

    def test_user_creation(self):
        self.assertEqual(self.participant.username, 'test_participant')
        self.assertFalse(self.participant.is_org)
        self.assertEqual(self.org.org_name, 'Test Org')
        self.assertTrue(self.org.is_org)
        self.assertTrue(self.org.is_approved_org)
        self.assertEqual(str(self.participant), 'test_participant')
        self.assertEqual(str(self.org), 'Test Org')

    def test_badge_creation(self):
        badge = Badge.objects.create(
            title='Test Badge',
            description='Test Badge Description',
            image='badges/test.png',
            created_by=self.org,
            is_approved=False
        )
        self.assertEqual(badge.title, 'Test Badge')
        self.assertFalse(badge.is_approved)
        self.assertEqual(str(badge), 'Test Badge')

    def test_badge_assignment_multiples_allowed(self):
        badge = Badge.objects.create(
            title='Test Badge',
            description='Test',
            image='badges/test.png',
            created_by=self.org,
            is_approved=True
        )
        assignment1 = BadgeAssignment.objects.create(
            badge=badge,
            recipient=self.participant,
            assigned_by=self.org
        )
        assignment2 = BadgeAssignment.objects.create(
            badge=badge,
            recipient=self.participant,
            assigned_by=self.org
        )
        self.assertEqual(BadgeAssignment.objects.filter(badge=badge, recipient=self.participant).count(), 2)

    def test_like_uniqueness(self):
        badge = Badge.objects.create(
            title='Test Badge',
            description='Test',
            image='badges/test.png',
            created_by=self.org,
            is_approved=True
        )
        assignment = BadgeAssignment.objects.create(
            badge=badge,
            recipient=self.participant,
            assigned_by=self.org
        )
        
        like = Like.objects.create(user=self.participant, badge_assignment=assignment)
        self.assertEqual(str(like), f'test_participant liked Test Badge -> test_participant')

        with self.assertRaises(IntegrityError):
            Like.objects.create(user=self.participant, badge_assignment=assignment)


class ViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        
        # Superuser
        self.admin = User.objects.create_superuser(
            username='admin_user',
            password='adminpassword',
            email='admin@test.com'
        )
        
        # Approved Org
        self.org_approved = User.objects.create_user(
            username='org_approved',
            password='password123',
            is_org=True,
            is_approved_org=True,
            org_name='Approved Org'
        )
        
        # Unapproved Org
        self.org_pending = User.objects.create_user(
            username='org_pending',
            password='password123',
            is_org=True,
            is_approved_org=False,
            org_name='Pending Org'
        )
        
        # Participant
        self.participant = User.objects.create_user(
            username='participant_user',
            password='password123',
            is_org=False
        )

        self.badge = Badge.objects.create(
            title='Python Certified',
            description='Expert Python',
            image='badges/py.png',
            created_by=self.org_approved,
            is_approved=True
        )

    def test_public_pages_accessible(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'home.html')

        response = self.client.get(reverse('explore'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'explore.html')

        response = self.client.get(reverse('profile', kwargs={'username': 'participant_user'}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'profile.html')

    def test_badge_detail_page(self):
        response = self.client.get(reverse('badge_detail', kwargs={'badge_id': self.badge.id}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'badge_detail.html')
        self.assertContains(response, 'Python Certified')

        unapproved_badge = Badge.objects.create(
            title='Pending Badge',
            description='Awaiting admin review',
            image='badges/pending.png',
            created_by=self.org_approved,
            is_approved=False
        )
        response = self.client.get(reverse('badge_detail', kwargs={'badge_id': unapproved_badge.id}))
        self.assertEqual(response.status_code, 404)

    def test_org_dashboard_permission_checks(self):
        dashboard_url = reverse('org_dashboard')
        
        # 1. Unauthenticated should redirect (302) to login because of @login_required decorator
        response = self.client.get(dashboard_url)
        self.assertEqual(response.status_code, 302)
        
        # 2. Regular participant should get 403 (Forbidden)
        self.client.login(username='participant_user', password='password123')
        response = self.client.get(dashboard_url)
        self.assertEqual(response.status_code, 403)
        self.client.logout()

        # 3. Unapproved organization should get 403 (Forbidden)
        self.client.login(username='org_pending', password='password123')
        response = self.client.get(dashboard_url)
        self.assertEqual(response.status_code, 403)
        self.client.logout()

        # 4. Approved organization should successfully access dashboard
        self.client.login(username='org_approved', password='password123')
        response = self.client.get(dashboard_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'org_dashboard.html')

    def test_admin_dashboard_permission_checks(self):
        admin_url = reverse('admin_dashboard')
        
        # 1. Unauthenticated should redirect (302) to login due to @login_required decorator
        response = self.client.get(admin_url)
        self.assertEqual(response.status_code, 302)

        # 2. Regular user gets 403
        self.client.login(username='participant_user', password='password123')
        response = self.client.get(admin_url)
        self.assertEqual(response.status_code, 403)
        self.client.logout()

        # 3. Superuser successfully accesses it
        self.client.login(username='admin_user', password='adminpassword')
        response = self.client.get(admin_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'admin_dashboard.html')

    def test_login_redirection_flows(self):
        login_url = reverse('login')
        
        # 1. Login as superuser redirects to admin dashboard
        response = self.client.post(login_url, {
            'username': 'admin_user',
            'password': 'adminpassword'
        })
        self.assertRedirects(response, reverse('admin_dashboard'))
        self.client.logout()

        # 2. Login as approved organization redirects to org dashboard
        response = self.client.post(login_url, {
            'username': 'org_approved',
            'password': 'password123'
        })
        self.assertRedirects(response, reverse('org_dashboard'))
        self.client.logout()

        # 3. Login as regular participant redirects to home
        response = self.client.post(login_url, {
            'username': 'participant_user',
            'password': 'password123'
        })
        self.assertRedirects(response, reverse('home'))
        self.client.logout()

    def test_auto_approve_badge_creation(self):
        self.client.login(username='org_approved', password='password123')
        dashboard_url = reverse('org_dashboard')
        
        # Create a mock image to satisfy required image field
        image_content = b'\x47\x49\x46\x38\x39\x61\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff\x21\xf9\x04\x01\x00\x00\x00\x00\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02\x4c\x01\x00\x3b'
        mock_image = SimpleUploadedFile('test_badge.gif', image_content, content_type='image/gif')

        response = self.client.post(dashboard_url, {
            'action': 'create_badge',
            'title': 'New Auto Approved Badge',
            'description': 'Description',
            'image': mock_image,
        })
        self.assertRedirects(response, dashboard_url)
        
        badge = Badge.objects.get(title='New Auto Approved Badge')
        self.assertTrue(badge.is_approved)
        self.assertEqual(badge.created_by, self.org_approved)

    def test_htmx_badge_liking(self):
        assignment = BadgeAssignment.objects.create(
            badge=self.badge,
            recipient=self.participant,
            assigned_by=self.org_approved
        )
        like_url = reverse('toggle_like', kwargs={'assignment_id': assignment.id})
        
        # 1. Self-liking should return 403 Forbidden
        self.client.login(username='participant_user', password='password123')
        response = self.client.post(like_url)
        self.assertEqual(response.status_code, 403)
        self.client.logout()

        # 2. Liking by another user should succeed (200 OK)
        self.client.login(username='org_approved', password='password123')
        response = self.client.post(like_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '1</span>')
        self.assertTrue(Like.objects.filter(user=self.org_approved, badge_assignment=assignment).exists())

        # 3. Double-liking undoes the like
        response = self.client.post(like_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '0</span>')
        self.assertFalse(Like.objects.filter(user=self.org_approved, badge_assignment=assignment).exists())
        self.client.logout()

    def test_htmx_admin_approval(self):
        self.client.login(username='admin_user', password='adminpassword')
        
        approve_org_url = reverse('approve_org', kwargs={'user_id': self.org_pending.id})
        response = self.client.post(approve_org_url)
        self.assertEqual(response.status_code, 200)
        self.org_pending.refresh_from_db()
        self.assertTrue(self.org_pending.is_approved_org)
        
        pending_badge = Badge.objects.create(
            title='Pending Python',
            description='Description',
            image='badges/pending.png',
            created_by=self.org_approved,
            is_approved=False
        )
        approve_badge_url = reverse('approve_badge', kwargs={'badge_id': pending_badge.id})
        response = self.client.post(approve_badge_url)
        self.assertEqual(response.status_code, 200)
        pending_badge.refresh_from_db()
        self.assertTrue(pending_badge.is_approved)

    def test_htmx_badge_revocation(self):
        assignment = BadgeAssignment.objects.create(
            badge=self.badge,
            recipient=self.participant,
            assigned_by=self.org_approved
        )
        revoke_url = reverse('revoke_badge', kwargs={'assignment_id': assignment.id})

        self.client.login(username='participant_user', password='password123')
        response = self.client.post(revoke_url)
        self.assertEqual(response.status_code, 403)
        self.client.logout()

        self.client.login(username='org_approved', password='password123')
        response = self.client.post(revoke_url)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(BadgeAssignment.objects.filter(id=assignment.id).exists())

    def test_htmx_admin_deletions(self):
        self.client.login(username='admin_user', password='adminpassword')
        
        delete_user_url = reverse('admin_delete_user', kwargs={'user_id': self.participant.id})
        response = self.client.post(delete_user_url)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(id=self.participant.id).exists())

        delete_badge_url = reverse('admin_delete_badge', kwargs={'badge_id': self.badge.id})
        response = self.client.post(delete_badge_url)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Badge.objects.filter(id=self.badge.id).exists())

    def test_notifications_system(self):
        # 1. Create a notification by awarding a badge
        self.client.login(username='org_approved', password='password123')
        allot_url = reverse('org_dashboard')
        response = self.client.post(allot_url, {
            'action': 'assign_badge',
            'recipient': self.participant.id,
            'badge': self.badge.id,
        })
        self.assertEqual(response.status_code, 302)
        self.client.logout()

        # Verify notification was generated for the participant
        notification = self.participant.notifications.first()
        self.assertIsNotNone(notification)
        self.assertEqual(notification.notification_type, 'badge_allotment')
        self.assertIn("allotted the badge", notification.text)

        # 2. Get notification bell html as participant
        self.client.login(username='participant_user', password='password123')
        bell_url = reverse('notification_bell')
        response = self.client.get(bell_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "allotted the badge")
        self.assertContains(response, "to you!")

        # 3. Mark notification as dismissed
        dismiss_url = reverse('dismiss_notification', kwargs={'notification_id': notification.id})
        response = self.client.post(dismiss_url)
        self.assertEqual(response.status_code, 200)
        notification.refresh_from_db()
        self.assertTrue(notification.is_dismissed)
        self.assertTrue(notification.is_read)

    def test_following_system(self):
        # 1. Login as participant and follow approved org
        self.client.login(username='participant_user', password='password123')
        follow_url = reverse('toggle_follow', kwargs={'username': 'org_approved'})
        
        response = self.client.post(follow_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Following')
        self.assertTrue(Follow.objects.filter(follower=self.participant, followed=self.org_approved).exists())

        # Verify notification was generated for org_approved
        notification = self.org_approved.notifications.first()
        self.assertIsNotNone(notification)
        self.assertEqual(notification.notification_type, 'follow')
        self.assertIn("started following you", notification.text)

        # 2. Unfollow the organization
        response = self.client.post(follow_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Follow')
        self.assertFalse(Follow.objects.filter(follower=self.participant, followed=self.org_approved).exists())

        # 3. Prevent self-following (returns 403)
        self.client.logout()
        self.client.login(username='participant_user', password='password123')
        participant_self_follow_url = reverse('toggle_follow', kwargs={'username': 'participant_user'})
        response = self.client.post(participant_self_follow_url)
        self.assertEqual(response.status_code, 403)


