from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    # Field to differentiate between normal participants and organizations
    is_org = models.BooleanField(default=False)
    
    # Organization approval status by admin
    is_approved_org = models.BooleanField(default=False)
    
    # Organization specific profile fields
    org_name = models.CharField(max_length=255, blank=True, null=True)
    org_description = models.TextField(blank=True, null=True)
    
    # Regular user profile fields
    bio = models.TextField(blank=True, null=True)
    profile_picture = models.ImageField(upload_to='profiles/', blank=True, null=True)

    def __str__(self):
        if self.is_org:
            return self.org_name or self.username
        return self.username

    @property
    def display_name(self):
        if self.is_org:
            return self.org_name or self.username
        return f"{self.first_name} {self.last_name}".strip() or self.username


class Badge(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField()
    image = models.ImageField(upload_to='badges/')
    created_by = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='created_badges'
    )
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class BadgeAssignment(models.Model):
    badge = models.ForeignKey(
        Badge, 
        on_delete=models.CASCADE, 
        related_name='assignments'
    )
    recipient = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='received_badges'
    )
    assigned_by = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='allotted_assignments'
    )
    assigned_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.badge.title} -> {self.recipient.username}"


class Like(models.Model):
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='likes_given'
    )
    badge_assignment = models.ForeignKey(
        BadgeAssignment, 
        on_delete=models.CASCADE, 
        related_name='likes'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # A user can only like a specific badge assignment once
        unique_together = ('user', 'badge_assignment')

    def __str__(self):
        return f"{self.user.username} liked {self.badge_assignment}"


class Notification(models.Model):
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='notifications'
    )
    text = models.TextField()
    link = models.CharField(max_length=500, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    is_dismissed = models.BooleanField(default=False)
    notification_type = models.CharField(max_length=50, default='general')

    def __str__(self):
        return f"Notification for {self.user.username}: {self.text[:30]}"


class Follow(models.Model):
    follower = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='following'
    )
    followed = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='followers'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('follower', 'followed')

    def __str__(self):
        return f"{self.follower.username} follows {self.followed.username}"


