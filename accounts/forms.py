from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import User, StudentProfile, ParentProfile, FacultyProfile, PrincipalProfile, Stream


class UserRegistrationForm(UserCreationForm):
    """User registration form"""
    email = forms.EmailField(required=True)
    phone = forms.CharField(max_length=15, required=False)
    address = forms.CharField(widget=forms.Textarea, required=False)
    role = forms.ChoiceField(choices=User.ROLE_CHOICES)
    
    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'phone', 'address', 'role', 'password1', 'password2']
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.role = self.cleaned_data['role']
        user.phone = self.cleaned_data.get('phone', '')
        user.address = self.cleaned_data.get('address', '')
        
        if commit:
            user.save()
            # Create profile based on role
            if user.role == 'student':
                StudentProfile.objects.create(user=user)
            elif user.role == 'parent':
                ParentProfile.objects.create(user=user)
            elif user.role == 'faculty':
                FacultyProfile.objects.create(user=user)
            elif user.role == 'principal':
                PrincipalProfile.objects.create(user=user)
        
        return user


class UserLoginForm(AuthenticationForm):
    """User login form"""
    username = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'}))


class StudentProfileForm(forms.ModelForm):
    """Student profile form with stream selection for MPC/BIPC"""
    stream = forms.ModelChoiceField(
        queryset=Stream.objects.all(),
        required=False,
        empty_label="Select Stream (MPC/BIPC)",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    class Meta:
        model = StudentProfile
        fields = ['student_id', 'date_of_birth', 'grade', 'section', 'stream', 'parent', 'admission_date']
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'admission_date': forms.DateInput(attrs={'type': 'date'}),
        }


class ParentProfileForm(forms.ModelForm):
    """Parent profile form"""
    class Meta:
        model = ParentProfile
        fields = ['occupation', 'children']


class FacultyProfileForm(forms.ModelForm):
    """Faculty profile form"""
    class Meta:
        model = FacultyProfile
        fields = ['employee_id', 'department', 'qualification', 'specialization', 'date_of_joining']
        widgets = {
            'date_of_joining': forms.DateInput(attrs={'type': 'date'}),
        }


class PrincipalProfileForm(forms.ModelForm):
    """Principal profile form"""
    class Meta:
        model = PrincipalProfile
        fields = ['employee_id', 'qualification', 'date_of_joining']
        widgets = {
            'date_of_joining': forms.DateInput(attrs={'type': 'date'}),
        }


class UserUpdateForm(forms.ModelForm):
    """User update form"""
    email = forms.EmailField(required=True)
    
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone', 'address', 'profile_picture']
        widgets = {
            'profile_picture': forms.FileInput(),
        }
