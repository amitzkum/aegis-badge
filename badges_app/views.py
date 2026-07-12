from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseForbidden, HttpResponseRedirect
from django.urls import reverse
from django.db.models import Count, Q
from django.contrib import messages

from .models import User, Badge, BadgeAssignment, Like, Notification, Follow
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


def get_tier_styles(count):
    """
    Returns border/glow class styles and a level title based on badge allotment count.
    Supports 16 distinct tiers.
    """
    if count == 1:
        return {
            'card': 'border-slate-800 bg-slate-900/50',
            'badge': 'bg-slate-850/80 text-slate-400 border border-slate-800',
            'name': 'Tier 1: Apprentice'
        }
    elif count == 2:
        return {
            'card': 'border-red-500/40 bg-slate-900/60 shadow-lg shadow-red-500/5',
            'badge': 'bg-red-500/10 text-red-400 border border-red-500/20',
            'name': 'Tier 2: Bronze'
        }
    elif count == 3:
        return {
            'card': 'border-emerald-500/40 bg-slate-900/60 shadow-lg shadow-emerald-500/5',
            'badge': 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20',
            'name': 'Tier 3: Emerald'
        }
    elif count == 4:
        return {
            'card': 'border-blue-500/40 bg-slate-900/60 shadow-lg shadow-blue-500/5',
            'badge': 'bg-blue-500/10 text-blue-400 border border-blue-500/20',
            'name': 'Tier 4: Cobalt'
        }
    elif count == 5:
        return {
            'card': 'border-purple-500/40 bg-slate-900/60 shadow-lg shadow-purple-500/5',
            'badge': 'bg-purple-500/10 text-purple-400 border border-purple-500/20',
            'name': 'Tier 5: Amethyst'
        }
    elif count == 6:
        return {
            'card': 'border-yellow-500/40 bg-slate-900/60 shadow-lg shadow-yellow-500/5',
            'badge': 'bg-yellow-500/10 text-yellow-400 border border-yellow-500/20',
            'name': 'Tier 6: Gold'
        }
    elif count == 7:
        return {
            'card': 'border-orange-500/40 bg-slate-900/60 shadow-lg shadow-orange-500/5',
            'badge': 'bg-orange-500/10 text-orange-400 border border-orange-500/20',
            'name': 'Tier 7: Amber'
        }
    elif count == 8:
        return {
            'card': 'border-pink-500/40 bg-slate-900/60 shadow-lg shadow-pink-500/5',
            'badge': 'bg-pink-500/10 text-pink-400 border border-pink-500/20',
            'name': 'Tier 8: Rose'
        }
    elif count == 9:
        return {
            'card': 'border-cyan-500/40 bg-slate-900/60 shadow-lg shadow-cyan-500/5',
            'badge': 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/20',
            'name': 'Tier 9: Cyan'
        }
    elif count == 10:
        return {
            'card': 'border-teal-500/40 bg-slate-900/60 shadow-lg shadow-teal-500/5',
            'badge': 'bg-teal-500/10 text-teal-400 border border-teal-500/20',
            'name': 'Tier 10: Teal'
        }
    elif count == 11:
        return {
            'card': 'border-indigo-500/40 bg-slate-900/60 shadow-lg shadow-indigo-500/5',
            'badge': 'bg-indigo-500/10 text-indigo-400 border border-indigo-500/20',
            'name': 'Tier 11: Electric'
        }
    elif count == 12:
        return {
            'card': 'border-rose-500/40 bg-slate-900/60 shadow-lg shadow-rose-500/5',
            'badge': 'bg-rose-500/10 text-rose-400 border border-rose-500/20',
            'name': 'Tier 12: Ruby'
        }
    elif count == 13:
        return {
            'card': 'border-violet-500/40 bg-slate-900/60 shadow-lg shadow-violet-500/5',
            'badge': 'bg-violet-500/10 text-violet-400 border border-violet-500/20',
            'name': 'Tier 13: Violet'
        }
    elif count == 14:
        return {
            'card': 'border-lime-500/40 bg-slate-900/60 shadow-lg shadow-lime-500/5',
            'badge': 'bg-lime-500/10 text-lime-400 border border-lime-500/20',
            'name': 'Tier 14: Lime'
        }
    elif count == 15:
        return {
            'card': 'border-fuchsia-500/40 bg-slate-900/60 shadow-lg shadow-fuchsia-500/5',
            'badge': 'bg-fuchsia-500/10 text-fuchsia-400 border border-fuchsia-500/20',
            'name': 'Tier 15: Obsidian'
        }
    else:
        return {
            'card': 'bg-slate-900/70 border animate-rainbow',
            'badge': 'bg-gradient-to-r from-red-500 via-green-500 to-blue-500 text-white border-0',
            'name': 'Tier 16: Chromatic Master'
        }


def profile_view(request, username):
    """
    Shows a user/org profile. Lists user's badges with like counts.
    Supports profile editing and account deletion for owners.
    """
    profile_user = get_object_or_404(User, username=username)
    is_owner = (request.user == profile_user)
    
    is_following = False
    if request.user.is_authenticated and not is_owner:
        is_following = Follow.objects.filter(follower=request.user, followed=profile_user).exists()
    
    # If the profile is an organization
    if profile_user.is_org:
        badges_created = Badge.objects.filter(created_by=profile_user, is_approved=True)
        context = {
            'profile_user': profile_user,
            'is_owner': is_owner,
            'badges_created': badges_created,
            'is_following': is_following,
        }
        return render(request, 'profile_org.html', context)
        
    # If the profile is a participant user
    raw_assignments = BadgeAssignment.objects.filter(recipient=profile_user).select_related('badge', 'assigned_by')
    
    # Group by badge in Python
    grouped = {}
    for a in raw_assignments:
        badge_id = a.badge_id
        if badge_id not in grouped:
            grouped[badge_id] = {
                'badge': a.badge,
                'count': 0,
                'assigned_by_list': [],
                'assigned_at_latest': a.assigned_at,
                'all_assignment_ids': [],
                'like_count': 0,
                'is_liked_by_viewer': False,
                'primary_assignment_id': a.id
            }
        
        g = grouped[badge_id]
        g['count'] += 1
        display_name = a.assigned_by.display_name
        if display_name not in g['assigned_by_list']:
            g['assigned_by_list'].append(display_name)
        if a.assigned_at > g['assigned_at_latest']:
            g['assigned_at_latest'] = a.assigned_at
        g['all_assignment_ids'].append(a.id)

    # Calculate likes and styles
    achievements = []
    for badge_id, g in grouped.items():
        g['like_count'] = Like.objects.filter(badge_assignment_id__in=g['all_assignment_ids']).count()
        if request.user.is_authenticated:
            g['is_liked_by_viewer'] = Like.objects.filter(user=request.user, badge_assignment_id__in=g['all_assignment_ids']).exists()
        
        # Inject styling dictionary based on count
        styles = get_tier_styles(g['count'])
        g['card_class'] = styles['card']
        g['badge_class'] = styles['badge']
        g['tier_name'] = styles['name']
        achievements.append(g)

    # Sort achievements: highest count first, then latest assigned
    achievements.sort(key=lambda x: (x['count'], x['assigned_at_latest']), reverse=True)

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
        'assignments': achievements,  # Map achievements array to assignments key to preserve HTML loop
        'edit_form': edit_form,
        'is_following': is_following,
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
                
                assignment.save()
                # Trigger notification to recipient
                Notification.objects.create(
                    user=assignment.recipient,
                    text=f"Organization '{org.display_name}' allotted the badge '{assignment.badge.title}' to you!",
                    link=reverse('badge_detail', args=[assignment.badge.id]),
                    notification_type='badge_allotment'
                )
                messages.success(
                    request, 
                    f"Badge '{assignment.badge.title}' successfully allotted to {assignment.recipient.username}."
                )
                return redirect('org_dashboard')
    
    # Active allotments by this organization
    raw_allotments = BadgeAssignment.objects.filter(assigned_by=org).select_related('badge', 'recipient')
    
    # Group by (recipient_id, badge_id) to show count and avoid duplicates
    grouped_allotments = {}
    for a in raw_allotments:
        key = (a.recipient_id, a.badge_id)
        if key not in grouped_allotments:
            grouped_allotments[key] = {
                'recipient': a.recipient,
                'badge': a.badge,
                'count': 0,
                'assigned_at_latest': a.assigned_at,
                'primary_assignment_id': a.id,
            }
        g = grouped_allotments[key]
        g['count'] += 1
        if a.assigned_at > g['assigned_at_latest']:
            g['assigned_at_latest'] = a.assigned_at
            g['primary_assignment_id'] = a.id

    allotments_list = list(grouped_allotments.values())
    allotments_list.sort(key=lambda x: x['assigned_at_latest'], reverse=True)
    
    # Badges created by this organization
    created_badges = Badge.objects.filter(created_by=org).annotate(allotment_count=Count('assignments'))
    
    context = {
        'badge_form': badge_form,
        'assign_form': assign_form,
        'allotments': allotments_list,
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
    
    if request.user == assignment.recipient:
        return HttpResponseForbidden("You cannot like your own badge achievements.")
        
    like_obj = Like.objects.filter(user=request.user, badge_assignment=assignment)
    
    if like_obj.exists():
        like_obj.delete()
        liked = False
    else:
        Like.objects.create(user=request.user, badge_assignment=assignment)
        liked = True
        Notification.objects.create(
            user=assignment.recipient,
            text=f"User @{request.user.username} liked your achievement: '{assignment.badge.title}'!",
            link=reverse('profile', args=[assignment.recipient.username]),
            notification_type='like'
        )
        
    # Aggregate likes of all assignments of the same badge for this recipient
    all_related_assignments = BadgeAssignment.objects.filter(
        badge=assignment.badge,
        recipient=assignment.recipient
    )
    like_count = Like.objects.filter(badge_assignment__in=all_related_assignments).count()
    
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
    Revokes all assignments of a badge for a participant by the issuing organization.
    Returns HTMX response to delete the row.
    """
    assignment = get_object_or_404(BadgeAssignment, id=assignment_id)
    
    # Check permissions: must be the organization who allotted it
    if request.user != assignment.assigned_by:
        return HttpResponseForbidden("Access Denied")
        
    BadgeAssignment.objects.filter(
        badge=assignment.badge,
        recipient=assignment.recipient,
        assigned_by=request.user
    ).delete()
    
    return HttpResponse("")  # Empty response deletes the row from the table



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



@login_required
def notification_bell(request):
    """
    Renders the notification bell component (HTMX fragment).
    """
    device = request.GET.get('device', 'desktop')
    container_id = 'notification-bell-container-mobile' if device == 'mobile' else 'notification-bell-container'
    
    unread_notifications = request.user.notifications.filter(is_dismissed=False).order_by('-created_at')
    unread_count = unread_notifications.filter(is_read=False).count()
    context = {
        'notifications': unread_notifications[:10],
        'unread_count': unread_count,
        'container_id': container_id,
        'device': device,
    }
    return render(request, 'partials/notification_bell.html', context)


@login_required
def dismiss_notification(request, notification_id):
    """
    Dismisses (hides but keeps in DB) a notification.
    Returns HTTP 200 with HX-Trigger header to refresh count.
    """
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.is_dismissed = True
    notification.is_read = True
    notification.save()
    return HttpResponse("", headers={"HX-Trigger": "refreshNotifications"})


@login_required
def mark_all_read(request):
    """
    Marks all notifications for this user as read.
    Returns HTTP 200 with HX-Trigger header.
    """
    request.user.notifications.filter(is_dismissed=False, is_read=False).update(is_read=True)
    return HttpResponse("", headers={"HX-Trigger": "refreshNotifications"})



@login_required
def toggle_follow(request, username):
    """
    Toggles follow status for a user or organization.
    Returns HTMX HTML button fragment.
    """
    target_user = get_object_or_404(User, username=username)
    if target_user == request.user:
        return HttpResponseForbidden("You cannot follow yourself.")
        
    follow_qs = Follow.objects.filter(follower=request.user, followed=target_user)
    if follow_qs.exists():
        follow_qs.delete()
        following = False
    else:
        Follow.objects.create(follower=request.user, followed=target_user)
        following = True
        
        # Trigger notification to target_user
        Notification.objects.create(
            user=target_user,
            text=f"User @{request.user.username} started following you!",
            link=reverse('profile', args=[request.user.username]),
            notification_type='follow'
        )
        
    # Return HTML button fragment
    if following:
        button_html = f"""
        <button hx-post="/user/{username}/toggle-follow/" 
                hx-swap="outerHTML" 
                hx-headers='{{"X-CSRFToken": "{request.META.get('CSRF_COOKIE', '')}"}}'
                class="flex-1 md:flex-none bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 px-5 py-2.5 rounded-xl text-sm font-semibold transition text-center focus:outline-none">
            Following
        </button>
        """
    else:
        button_html = f"""
        <button hx-post="/user/{username}/toggle-follow/" 
                hx-swap="outerHTML" 
                hx-headers='{{"X-CSRFToken": "{request.META.get('CSRF_COOKIE', '')}"}}'
                class="flex-1 md:flex-none bg-indigo-600 hover:bg-indigo-500 text-white font-bold px-5 py-2.5 rounded-xl text-sm transition text-center shadow-lg shadow-indigo-500/10 focus:outline-none">
            Follow
        </button>
        """
    return HttpResponse(button_html)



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


