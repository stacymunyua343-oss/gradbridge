"""Forms for collecting student profile details, academic units, and interests."""

import re

from django import forms
from django.utils.text import slugify

from .models import CourseUnit, Interest, Student, StudentCustomCertification


class EmailLoginForm(forms.Form):
    email = forms.EmailField(
        label="Email address",
        widget=forms.EmailInput(attrs={"autocomplete": "email", "placeholder": "you@example.com"}),
    )


class OnboardingForm(forms.ModelForm):
    full_name = forms.CharField(max_length=150, label="Full name")
    personal_email = forms.EmailField(
        label="Email address",
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )
    phone_number = forms.CharField(
        max_length=30,
        label="Phone number",
        widget=forms.TextInput(attrs={"autocomplete": "tel", "placeholder": "+254 700 000 000"}),
    )
    course = forms.CharField(max_length=180, label="Course of study")
    university = forms.CharField(max_length=180, label="University")

    class Meta:
        model = Student
        fields = ("full_name", "personal_email", "phone_number", "course", "university")
        widgets = {
            "full_name": forms.TextInput(attrs={"autocomplete": "name"}),
            "course": forms.TextInput(attrs={"placeholder": "e.g. Bachelor of Laws"}),
            "university": forms.TextInput(attrs={"placeholder": "Your university"}),
        }

    def clean_phone_number(self):
        phone = re.sub(r"[\s().-]", "", self.cleaned_data["phone_number"])
        if not re.fullmatch(r"\+?\d{7,15}", phone):
            raise forms.ValidationError("Enter a valid phone number with 7 to 15 digits.")
        return phone


class OnboardingForm(forms.ModelForm):
    personal_email = forms.EmailField(
        label="Email address",
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )
    phone_number = forms.CharField(
        max_length=30,
        label="Phone number",
        widget=forms.TextInput(attrs={"autocomplete": "tel", "placeholder": "+254 700 000 000"}),
    )

    class Meta:
        model = Student
        fields = ("full_name", "personal_email", "phone_number", "course", "university")
        widgets = {
            "full_name": forms.TextInput(attrs={"autocomplete": "name"}),
            "course": forms.TextInput(attrs={"placeholder": "e.g. Bachelor of Laws"}),
            "university": forms.TextInput(attrs={"placeholder": "Your university"}),
        }

    def clean_phone_number(self):
        phone = re.sub(r"[\s().-]", "", self.cleaned_data["phone_number"])
        if not re.fullmatch(r"\+?\d{7,15}", phone):
            raise forms.ValidationError("Enter a valid phone number with 7 to 15 digits.")
        return phone


class InterestSelectionForm(forms.Form):
    interests = forms.ModelMultipleChoiceField(
        queryset=Interest.objects.order_by("name"),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="Choose the areas you want to explore",
    )
    custom_interests = forms.CharField(
        required=False,
        label="Add your own interests",
        help_text="Separate multiple interests with commas.",
        widget=forms.TextInput(attrs={"placeholder": "e.g. Legal Tech, Climate Policy"}),
    )

    def save_for(self, student):
        selected = list(self.cleaned_data["interests"])
        custom = self.cleaned_data["custom_interests"]
        for name in custom.split(","):
            name = name.strip()[:100]
            if not name:
                continue
            slug = slugify(name)
            if slug:
                interest, _ = Interest.objects.get_or_create(
                    slug=slug,
                    defaults={"name": name},
                )
                selected.append(interest)
        student.interests.set({interest.pk: interest for interest in selected}.values())


class StudentForm(forms.ModelForm):
    full_name = forms.CharField(
        required=False,
        max_length=150,
        label="Full name",
        widget=forms.TextInput(attrs={"placeholder": "e.g. Amina Wanjiku"}),
    )
    course = forms.CharField(
        required=False,
        max_length=180,
        label="Course / Degree programme",
        widget=forms.TextInput(attrs={"placeholder": "e.g. BSc Computer Science, BCom Finance"}),
    )
    phone_number = forms.CharField(
        required=False,
        max_length=30,
        label="Phone number",
        widget=forms.TextInput(attrs={"autocomplete": "tel"}),
    )
    university = forms.CharField(
        required=False,
        max_length=180,
        label="University",
    )
    year_of_study = forms.ChoiceField(
        required=False,
        choices=(("", "Select your year of study"),) + Student.YEAR_OF_STUDY_CHOICES,
        label="Year of study",
    )
    student_email = forms.EmailField(
        required=False,
        label="Student email",
        widget=forms.EmailInput(attrs={"placeholder": "e.g. name@students.university.ac.ke"}),
    )
    personal_email = forms.EmailField(
        required=False,
        label="Personal email",
        widget=forms.EmailInput(attrs={"placeholder": "e.g. name@gmail.com"}),
    )
    interests = forms.ModelMultipleChoiceField(
        queryset=Interest.objects.order_by("name"),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="Select your interests",
    )

    class Meta:
        model = Student
        fields = (
            "full_name",
            "course",
            "phone_number",
            "university",
            "year_of_study",
            "student_email",
            "personal_email",
            "interests",
        )


class CourseUnitForm(forms.ModelForm):
    class Meta:
        model = CourseUnit
        fields = ("code", "name", "semester", "credits", "grade")
        widgets = {
            "code": forms.TextInput(attrs={"placeholder": "e.g. CSC 301"}),
            "name": forms.TextInput(attrs={"placeholder": "e.g. Data Structures & Algorithms"}),
            "semester": forms.TextInput(attrs={"placeholder": "e.g. Year 2 · Semester 1"}),
            "credits": forms.NumberInput(attrs={"step": "0.5", "min": "0.5", "max": "12"}),
        }


class StudentCustomCertificationForm(forms.ModelForm):
    class Meta:
        model = StudentCustomCertification
        fields = ("name", "provider", "url")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g. Data Protection Practitioner"}),
            "provider": forms.TextInput(attrs={"placeholder": "Provider (optional)"}),
            "url": forms.URLInput(attrs={"placeholder": "https://"}),
        }
