from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseForbidden, HttpResponseRedirect
from django.urls import reverse
from django.db.models import Count, Q
from django.contrib import messages

from .models import User, Badge, BadgeAssignment, Like
from .forms import (
    UserSignUpForm, 
    OrgSignUpForm, 
    UserProfileForm, 
    OrgProfileForm, 
    BadgeForm, 
    BadgeAssignmentForm
)

def home(request):
    """
    Landing Page. Shows description of Aegis Badges,
    options to register as participant or organization, and login links.
    Also showcases most popular badges and organizations.
    """
    popular_badges = Badge.objects.filter(is_approved=True).annotate(
        num_earners=Count('assignments')
    ).select_related('created_by').order_by('-num_earners')[:3]
    
    popular_orgs = User.objects.filter(is_org=True, is_approved_org=True).annotate(
        num_issued=Count('allotted_assignments')
    ).order_by('-num_issued')[:3]
    
    context = {
        'popular_badges': popular_badges,
        'popular_orgs': popular_orgs,
    }
    return render(request, 'home.html', context)


def explore(request):
    """
    Explorer Portal. Shows active badges, list of organizations,
    and participants. Allows searching for badges and participants.
    """
    search_query = request.GET.get('q', '').strip()
    
    # Base Querysets
    badges = Badge.objects.filter(is_approved=True).select_related('created_by')
    participants = User.objects.filter(is_org=False).annotate(badge_count=Count('received_badges'))
    organizations = User.objects.filter(is_org=True, is_approved_org=True)
    
    if search_query:
        badges = badges.filter(
            Q(title__icontains=search_query) | 
            Q(description__icontains=search_query) |
            Q(created_by__org_name__icontains=search_query)
        )
        participants = participants.filter(
            Q(username__icontains=search_query) | 
            Q(first_name__icontains=search_query) | 
            Q(last_name__icontains=search_query) |
            Q(bio__icontains=search_query)
        )
        organizations = organizations.filter(
            Q(org_name__icontains=search_query) |
            Q(org_description__icontains=search_query)
        )

    # Context stats
    stats = {
        'total_badges': Badge.objects.filter(is_approved=True).count(),
        'total_participants': User.objects.filter(is_org=False).count(),
        'total_assignments': BadgeAssignment.objects.count(),
        'total_likes': Like.objects.count()
    }

    context = {
        'badges': badges[:12], # Limit to first 12 for dashboard look
        'participants': participants[:12],
        'organizations': organizations[:12],
        'search_query': search_query,
        'stats': stats,
    }
    return render(request, 'explore.html', context)



def register_user(request):
    """Registration for regular participants."""
    if request.user.is_authenticated:
        return redirect('home')
        
    if request.method == 'POST':
        form = UserSignUpForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome, {user.username}! Your profile has been created.")
            return redirect('home')
    else:
        form = UserSignUpForm()
    return render(request, 'register.html', {'form': form, 'title': 'Register as Participant'})


def register_org(request):
    """Registration for organizations."""
    if request.user.is_authenticated:
        return redirect('home')
        
    if request.method == 'POST':
        form = OrgSignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(
                request, 
                "Registration successful! Your organization account is pending administrator approval."
            )
            return redirect('login')
    else:
        form = OrgSignUpForm()
    return render(request, 'register.html', {'form': form, 'title': 'Register Organization'})


def login_view(request):
    """Login view."""
    if request.user.is_authenticated:
        if request.user.is_superuser:
            return redirect('admin_dashboard')
        elif request.user.is_org:
            return redirect('org_dashboard')
        return redirect('home')
        
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                if user.is_org and not user.is_approved_org:
                    messages.error(request, "Your organization account is still pending administrator approval.")
                    return render(request, 'login.html', {'form': form})
                login(request, user)
                messages.success(request, f"Welcome back, {user.username}!")
                
                # Check for redirect parameter
                next_url = request.GET.get('next') or request.POST.get('next')
                if next_url and next_url.startswith('/'):
                    return redirect(next_url)
                    
                if user.is_superuser:
                    return redirect('admin_dashboard')
                elif user.is_org:
                    return redirect('org_dashboard')
                return redirect('home')
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})



def logout_view(request):
    """Logout view."""
    logout(request)
    messages.info(request, "Logged out successfully.")
    return redirect('login')


def profile_view(request, username):
    """
    Shows a user/org profile. Lists user's badges with like counts.
    Supports profile editing and account deletion for owners.
    """
    profile_user = get_object_or_404(User, username=username)
    is_owner = (request.user == profile_user)
    
    # If the profile is an organization
    if profile_user.is_org:
        badges_created = Badge.objects.filter(created_by=profile_user, is_approved=True)
        context = {
            'profile_user': profile_user,
            'is_owner': is_owner,
            'badges_created': badges_created,
        }
        return render(request, 'profile_org.html', context)
        
    # If the profile is a participant user
    assignments = BadgeAssignment.objects.filter(recipient=profile_user).select_related('badge', 'assigned_by').annotate(like_count=Count('likes'))
    
    # Check which assignments are liked by the current user
    liked_assignments_ids = set()
    if request.user.is_authenticated:
        liked_assignments_ids = set(
            Like.objects.filter(user=request.user, badge_assignment__recipient=profile_user)
            .values_list('badge_assignment_id', flat=True)
        )

    # Attach 'is_liked_by_viewer' dynamic property to each assignment
    for a in assignments:
        a.is_liked_by_viewer = a.id in liked_assignments_ids

    # Forms for profile updates
    edit_form = None
    if is_owner:
        if request.method == 'POST':
            edit_form = UserProfileForm(request.POST, request.FILES, instance=profile_user)
            if edit_form.is_valid():
                edit_form.save()
                messages.success(request, "Profile updated successfully.")
                return redirect('profile', username=username)
        else:
            edit_form = UserProfileForm(instance=profile_user)

    context = {
        'profile_user': profile_user,
        'is_owner': is_owner,
        'assignments': assignments,
        'edit_form': edit_form,
    }
    return render(request, 'profile.html', context)


@login_required
def edit_org_profile(request):
    """Dedicated view for organizations to edit their profile."""
    if not request.user.is_org:
        return HttpResponseForbidden("Access Denied: Organization profiles only.")
        
    if request.method == 'POST':
        form = OrgProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Organization profile updated successfully.")
            return redirect('profile', username=request.user.username)
    else:
        form = OrgProfileForm(instance=request.user)
        
    return render(request, 'edit_org_profile.html', {'form': form})


@login_required
def delete_user(request):
    """Allows a user/org to delete their own account (CRUD)."""
    if request.method == 'POST':
        user = request.user
        logout(request)
        user.delete()
        messages.success(request, "Your account has been deleted successfully.")
        return redirect('login')
    return HttpResponseForbidden("Invalid request method.")


@login_required
def org_dashboard(request):
    """
    Dashboard for approved organizations to:
    1. Propose new badges
    2. Allot badges to participants
    3. View / Revoke allotted badges
    """
    if not request.user.is_org or not request.user.is_approved_org:
        return HttpResponseForbidden("Access Denied: Approved organizations only.")
        
    org = request.user
    
    # Handle forms
    badge_form = BadgeForm()
    assign_form = BadgeAssignmentForm(org=org)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'create_badge':
            badge_form = BadgeForm(request.POST, request.FILES)
            if badge_form.is_valid():
                badge = badge_form.save(commit=False)
                badge.created_by = org
                badge.is_approved = True  # Auto-approved for registered organizations
                badge.save()
                messages.success(
                    request, 
                    f"Badge '{badge.title}' created and activated successfully!"
                )
                return redirect('org_dashboard')
                
        elif action == 'assign_badge':
            assign_form = BadgeAssignmentForm(request.POST, org=org)
            if assign_form.is_valid():
                assignment = assign_form.save(commit=False)
                assignment.assigned_by = org
                
                # Check for duplicate assignment
                if BadgeAssignment.objects.filter(badge=assignment.badge, recipient=assignment.recipient).exists():
                    messages.error(request, "This participant already has this badge.")
                else:
                    assignment.save()
                    messages.success(
                        request, 
                        f"Badge '{assignment.badge.title}' successfully allotted to {assignment.recipient.username}."
                    )
                return redirect('org_dashboard')
    
    # Active allotments by this organization
    allotments = BadgeAssignment.objects.filter(assigned_by=org).select_related('badge', 'recipient')
    # Badges created by this organization
    created_badges = Badge.objects.filter(created_by=org)
    
    context = {
        'badge_form': badge_form,
        'assign_form': assign_form,
        'allotments': allotments,
        'created_badges': created_badges,
    }
    return render(request, 'org_dashboard.html', context)


@login_required
def admin_dashboard(request):
    """
    Dashboard for superusers to approve badge creations and organization signups,
    and manage all registered users and badges.
    """
    if not request.user.is_superuser:
        return HttpResponseForbidden("Access Denied: Superusers only.")
        
    pending_orgs = User.objects.filter(is_org=True, is_approved_org=False)
    pending_badges = Badge.objects.filter(is_approved=False).select_related('created_by')
    
    # Query all records for administration listings
    all_participants = User.objects.filter(is_org=False).annotate(badge_count=Count('received_badges'))
    all_orgs = User.objects.filter(is_org=True).annotate(created_count=Count('created_badges'))
    all_badges = Badge.objects.all().select_related('created_by')
    
    # Statistics
    stats = {
        'total_users': User.objects.count(),
        'participants_count': User.objects.filter(is_org=False).count(),
        'orgs_count': User.objects.filter(is_org=True).count(),
        'approved_orgs_count': User.objects.filter(is_org=True, is_approved_org=True).count(),
        'total_badges': Badge.objects.count(),
        'approved_badges_count': Badge.objects.filter(is_approved=True).count(),
        'assignments_count': BadgeAssignment.objects.count(),
    }
    
    context = {
        'pending_orgs': pending_orgs,
        'pending_badges': pending_badges,
        'all_participants': all_participants,
        'all_orgs': all_orgs,
        'all_badges': all_badges,
        'stats': stats,
    }
    return render(request, 'admin_dashboard.html', context)



# --- HTMX / AJAX Views ---

@login_required
def toggle_like(request, assignment_id):
    """
    Toggles a like on a BadgeAssignment on user profiles.
    Returns a small HTML fragment for HTMX swap.
    """
    assignment = get_object_or_404(BadgeAssignment, id=assignment_id)
    like_obj = Like.objects.filter(user=request.user, badge_assignment=assignment)
    
    if like_obj.exists():
        like_obj.delete()
        liked = False
    else:
        Like.objects.create(user=request.user, badge_assignment=assignment)
        liked = True
        
    like_count = assignment.likes.count()
    
    # Return HTML fragment for HTMX
    # Heart design (SVG)
    color_class = "text-red-500 fill-current" if liked else "text-slate-400 group-hover:text-red-500 fill-none"
    
    html = f"""
    <button hx-post="/assignment/{assignment_id}/like/" 
            hx-target="this" 
            hx-swap="outerHTML" 
            hx-headers='{{"X-CSRFToken": "{request.META.get('CSRF_COOKIE', '')}"}}'
            class="flex items-center gap-1 text-sm bg-slate-800/80 hover:bg-slate-700/80 px-2 py-1 rounded-full border border-slate-700 transition duration-200 group">
        <svg xmlns="http://www.w3.org/2000/svg" class="h-4.5 w-4.5 {color_class} transition duration-200" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318a4.5 4.5 0 00-6.364 0z" />
        </svg>
        <span class="text-slate-300 group-hover:text-white font-medium">{like_count}</span>
    </button>
    """
    return HttpResponse(html)


@login_required
def approve_org(request, user_id):
    """
    Approves an organization. Accessible only by Superuser.
    Returns HTMX success message or empty HTML to remove row from table.
    """
    if not request.user.is_superuser:
        return HttpResponseForbidden("Unauthorized")
        
    user = get_object_or_404(User, id=user_id, is_org=True)
    user.is_approved_org = True
    user.save()
    
    # Return empty response to remove the row from pending list (hx-target="closest tr" hx-swap="outerHTML")
    return HttpResponse(
        '<td colspan="4" class="px-6 py-4 text-center text-emerald-400 font-semibold bg-emerald-950/20 border-emerald-900 border-t border-b">Approved successfully!</td>',
        headers={"HX-Trigger": "refreshStats"}
    )


@login_required
def approve_badge(request, badge_id):
    """
    Approves a badge. Accessible only by Superuser.
    Returns HTMX response.
    """
    if not request.user.is_superuser:
        return HttpResponseForbidden("Unauthorized")
        
    badge = get_object_or_404(Badge, id=badge_id)
    badge.is_approved = True
    badge.save()
    
    return HttpResponse(
        '<td colspan="5" class="px-6 py-4 text-center text-emerald-400 font-semibold bg-emerald-950/20 border-emerald-900 border-t border-b">Badge approved!</td>',
        headers={"HX-Trigger": "refreshStats"}
    )


@login_required
def revoke_badge(request, assignment_id):
    """
    Revokes a badge assignment. Accessible only by the issuing organization.
    Returns HTMX response to delete row.
    """
    assignment = get_object_or_404(BadgeAssignment, id=assignment_id)
    
    # Check permissions: must be the organization who allotted it
    if request.user != assignment.assigned_by:
        return HttpResponseForbidden("Access Denied")
        
    assignment.delete()
    return HttpResponse("")  # Empty response deletes the row from table


def admin_stats_fragment(request):
    """
    HTMX trigger to live-refresh stats in admin dashboard.
    """
    if not request.user.is_superuser:
        return HttpResponseForbidden()
        
    stats = {
        'total_users': User.objects.count(),
        'participants_count': User.objects.filter(is_org=False).count(),
        'orgs_count': User.objects.filter(is_org=True).count(),
        'approved_orgs_count': User.objects.filter(is_org=True, is_approved_org=True).count(),
        'total_badges': Badge.objects.count(),
        'approved_badges_count': Badge.objects.filter(is_approved=True).count(),
        'assignments_count': BadgeAssignment.objects.count(),
    }
    
    html = f"""
    <div id="stats-panel" class="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8" hx-get="/admin/stats/" hx-trigger="refreshStats from:body" hx-swap="outerHTML">
        <div class="bg-slate-900/60 backdrop-blur-md p-5 rounded-2xl border border-slate-800">
            <p class="text-slate-400 text-xs font-semibold uppercase tracking-wider">Total Participants</p>
            <h3 class="text-3xl font-bold text-white mt-1">{stats['participants_count']}</h3>
        </div>
        <div class="bg-slate-900/60 backdrop-blur-md p-5 rounded-2xl border border-slate-800">
            <p class="text-slate-400 text-xs font-semibold uppercase tracking-wider">Organizations (Appr.)</p>
            <h3 class="text-3xl font-bold text-indigo-400 mt-1">{stats['approved_orgs_count']}<span class="text-slate-500 text-lg">/{stats['orgs_count']}</span></h3>
        </div>
        <div class="bg-slate-900/60 backdrop-blur-md p-5 rounded-2xl border border-slate-800">
            <p class="text-slate-400 text-xs font-semibold uppercase tracking-wider">Badges (Appr.)</p>
            <h3 class="text-3xl font-bold text-amber-400 mt-1">{stats['approved_badges_count']}<span class="text-slate-500 text-lg">/{stats['total_badges']}</span></h3>
        </div>
        <div class="bg-slate-900/60 backdrop-blur-md p-5 rounded-2xl border border-slate-800">
            <p class="text-slate-400 text-xs font-semibold uppercase tracking-wider">Total Assignments</p>
            <h3 class="text-3xl font-bold text-emerald-400 mt-1">{stats['assignments_count']}</h3>
        </div>
    </div>
    """
    return HttpResponse(html)


def badge_detail(request, badge_id):
    """
    Renders the details of a specific badge, showing total holder count,
    creation date, creator organization, and a list of participant holders.
    """
    badge = get_object_or_404(Badge, id=badge_id, is_approved=True)
    holders = BadgeAssignment.objects.filter(badge=badge).select_related('recipient')
    
    context = {
        'badge': badge,
        'holders': holders,
        'holder_count': holders.count(),
    }
    return render(request, 'badge_detail.html', context)


@login_required
def admin_delete_user(request, user_id):
    """
    Deletes a participant or organization. Accessible only by Superuser.
    Returns HTMX empty response to remove the row.
    """
    if not request.user.is_superuser:
        return HttpResponseForbidden("Unauthorized")
        
    user = get_object_or_404(User, id=user_id)
    if user == request.user:
        return HttpResponseForbidden("Cannot delete current logged-in administrator.")
        
    user.delete()
    return HttpResponse("", headers={"HX-Trigger": "refreshStats"})


@login_required
def admin_delete_badge(request, badge_id):
    """
    Deletes a badge template. Accessible only by Superuser.
    Returns HTMX empty response.
    """
    if not request.user.is_superuser:
        return HttpResponseForbidden("Unauthorized")
        
    badge = get_object_or_404(Badge, id=badge_id)
    badge.delete()
    return HttpResponse("", headers={"HX-Trigger": "refreshStats"})



def privacy_policy(request):
    """
    Renders the privacy policy page.
    """
    return render(request, 'privacy_policy.html')


def terms_of_service(request):
    """
    Renders the terms of service page.
    """
    return render(request, 'terms_of_service.html')


