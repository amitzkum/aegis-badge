from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('explore/', views.explore, name='explore'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_user, name='register_user'),
    path('register/org/', views.register_org, name='register_org'),
    
    path('profile/edit-org/', views.edit_org_profile, name='edit_org_profile'),
    path('profile/delete/', views.delete_user, name='delete_user'),
    path('profile/<str:username>/', views.profile_view, name='profile'),
    
    path('org/dashboard/', views.org_dashboard, name='org_dashboard'),
    path('org/revoke-badge/<int:assignment_id>/', views.revoke_badge, name='revoke_badge'),
    
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/approve-org/<int:user_id>/', views.approve_org, name='approve_org'),
    path('admin/approve-badge/<int:badge_id>/', views.approve_badge, name='approve_badge'),
    path('admin/stats/', views.admin_stats_fragment, name='admin_stats'),
    path('admin/delete-user/<int:user_id>/', views.admin_delete_user, name='admin_delete_user'),
    path('admin/delete-badge/<int:badge_id>/', views.admin_delete_badge, name='admin_delete_badge'),
    
    path('notifications/bell/', views.notification_bell, name='notification_bell'),
    path('notifications/dismiss/<int:notification_id>/', views.dismiss_notification, name='dismiss_notification'),
    path('notifications/mark-read/', views.mark_all_read, name='mark_all_read'),
    
    path('assignment/<int:assignment_id>/like/', views.toggle_like, name='toggle_like'),
    path('user/<str:username>/toggle-follow/', views.toggle_follow, name='toggle_follow'),
    path('badge/<int:badge_id>/', views.badge_detail, name='badge_detail'),
    path('privacy-policy/', views.privacy_policy, name='privacy_policy'),
    path('terms-of-service/', views.terms_of_service, name='terms_of_service'),
]
