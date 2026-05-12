from django.db import models
from django.contrib.auth.models import User

class Testimony(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    date = models.DateTimeField(auto_now_add=True)

class Photo(models.Model):  
    url = models.URLField()
    description = models.TextField()
    date = models.DateTimeField(auto_now_add=True)

class AISupport(models.Model):  
    user = models.ForeignKey(User, on_delete=models.CASCADE)  
    issue_detected = models.TextField()
    suggested_solutions = models.TextField()
    date = models.DateTimeField(auto_now_add=True)

class Session(models.Model):  
    user = models.ForeignKey(User, on_delete=models.CASCADE)  
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    feedback = models.TextField()

class Post(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField()
    is_approved = models.BooleanField(default=False)
    mood = models.IntegerField(default=5) # 1-10 scale
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

# User Roles & Privacy
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    is_doctor = models.BooleanField(default=False)
    is_admin = models.BooleanField(default=False)
    # Adding a pseudonym/anonymous ID to protect privacy until a doctor intervenes
    anonymous_id = models.CharField(max_length=50, unique=True, null=True, blank=True)

# New Models for the AI/Doctor System
class ChatSession(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    started_at = models.DateTimeField(auto_now_add=True)
    is_flagged_for_doctor = models.BooleanField(default=False)
    # Once a doctor picks up the case, it is assigned here to maintain privacy
    assigned_doctor = models.ForeignKey(User, related_name='assigned_cases', null=True, blank=True, on_delete=models.SET_NULL)

class ChatMessage(models.Model):
    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE)
    sender = models.CharField(max_length=10) # 'User' or 'AI'
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

class DoctorReview(models.Model):
    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE)
    doctor = models.ForeignKey(User, on_delete=models.CASCADE)
    review_notes = models.TextField()
    reviewed_at = models.DateTimeField(auto_now_add=True)
