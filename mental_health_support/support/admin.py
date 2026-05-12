from django.contrib import admin
from .models import Testimony, Photo, AISupport, Session, Post, UserProfile, ChatSession, ChatMessage, DoctorReview

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'is_doctor', 'is_admin', 'anonymous_id')
    list_filter = ('is_doctor', 'is_admin')
    search_fields = ('user__username', 'anonymous_id')

@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('user', 'text', 'is_approved', 'created_at')
    list_filter = ('is_approved', 'created_at')
    search_fields = ('user__username', 'text')
    actions = ['approve_posts']

    def approve_posts(self, request, queryset):
        queryset.update(is_approved=True)
    approve_posts.short_description = "Approve selected posts"

@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display = ('user', 'is_flagged_for_doctor', 'assigned_doctor', 'started_at')
    list_filter = ('is_flagged_for_doctor', 'started_at')
    search_fields = ('user__username',)

@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ('session', 'sender', 'timestamp')
    list_filter = ('sender', 'timestamp')

@admin.register(DoctorReview)
class DoctorReviewAdmin(admin.ModelAdmin):
    list_display = ('session', 'doctor', 'reviewed_at')
    search_fields = ('doctor__username', 'review_notes')

admin.site.register(Testimony)
admin.site.register(Photo)
admin.site.register(AISupport)
admin.site.register(Session)
