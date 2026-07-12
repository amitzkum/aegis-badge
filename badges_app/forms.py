from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, Badge, BadgeAssignment

class UserSignUpForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)
    bio = forms.CharField(widget=forms.Textarea, required=False)
    profile_picture = forms.ImageField(required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('first_name', 'last_name', 'email', 'bio', 'profile_picture')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_org = False
        user.is_approved_org = False
        if commit:
            user.save()
        return user


class OrgSignUpForm(UserCreationForm):
    org_name = forms.CharField(max_length=255, required=True, label="Organization Name")
    email = forms.EmailField(required=True)
    org_description = forms.CharField(widget=forms.Textarea, required=False, label="Organization Description")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('org_name', 'email', 'org_description')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_org = True
        user.is_approved_org = False  # requires admin approval
        if commit:
            user.save()
        return user


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'bio', 'profile_picture']
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3, 'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring focus:border-indigo-500 bg-slate-800 text-white border-slate-700'}),
            'first_name': forms.TextInput(attrs={'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring focus:border-indigo-500 bg-slate-800 text-white border-slate-700'}),
            'last_name': forms.TextInput(attrs={'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring focus:border-indigo-500 bg-slate-800 text-white border-slate-700'}),
            'email': forms.EmailInput(attrs={'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring focus:border-indigo-500 bg-slate-800 text-white border-slate-700'}),
        }


class OrgProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['org_name', 'email', 'org_description']
        widgets = {
            'org_name': forms.TextInput(attrs={'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring focus:border-indigo-500 bg-slate-800 text-white border-slate-700'}),
            'email': forms.EmailInput(attrs={'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring focus:border-indigo-500 bg-slate-800 text-white border-slate-700'}),
            'org_description': forms.Textarea(attrs={'rows': 3, 'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring focus:border-indigo-500 bg-slate-800 text-white border-slate-700'}),
        }


class BadgeForm(forms.ModelForm):
    class Meta:
        model = Badge
        fields = ['title', 'description', 'image']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring focus:border-indigo-500 bg-slate-800 text-white border-slate-700'}),
            'description': forms.Textarea(attrs={'rows': 3, 'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring focus:border-indigo-500 bg-slate-800 text-white border-slate-700'}),
        }


class BadgeAssignmentForm(forms.ModelForm):
    recipient = forms.ModelChoiceField(
        queryset=User.objects.filter(is_org=False),
        label="Recipient Participant",
        empty_label="Select a participant",
        widget=forms.Select(attrs={'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring focus:border-indigo-500 bg-slate-800 text-white border-slate-700'})
    )
    badge = forms.ModelChoiceField(
        queryset=Badge.objects.none(),  # will be dynamically set in view
        label="Badge to Allot",
        empty_label="Select an approved badge",
        widget=forms.Select(attrs={'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring focus:border-indigo-500 bg-slate-800 text-white border-slate-700'})
    )

    class Meta:
        model = BadgeAssignment
        fields = ['recipient', 'badge']

    def __init__(self, *args, **kwargs):
        org = kwargs.pop('org', None)
        super().__init__(*args, **kwargs)
        if org:
            # Only show badges created by this organization that are approved by admin
            self.fields['badge'].queryset = Badge.objects.filter(created_by=org, is_approved=True)
