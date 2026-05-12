from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'), 
    path('testimonies/', views.testimonies, name='testimonies'), 
    path('gallery/', views.gallery, name='gallery'),  
    path('faq/', views.faq, name='faq'),  
    path('contact-us/', views.contact_us, name='contact_us'), 
    path('login/', views.login_view, name='login'),  
    path('register/', views.register_view, name='register'),  
    path('userdash/', views.dashboard, name='userdash'),
    path('chat/', views.chat_view, name='chat'),
    path('reflect/', views.reflect, name='reflect'),
    path('post/', views.post, name='post'),
    path('save_post/', views.save_post, name='save_post'),
    path('get-posts/', views.get_posts, name='get_posts'),
    path('mind-ai-chat/', views.mind_ai_chat, name='mind_ai_chat'),
    path('logout/', views.logout_view, name='logout'),
    
    # Role Specific Actions
    path('approve-post/<int:post_id>/', views.approve_post, name='approve_post'),
    path('claim-case/<int:session_id>/', views.claim_case, name='claim_case'),
    path('review-case/<int:session_id>/', views.review_case, name='review_case'),
    path('appointments/', views.appointments, name='appointments'),
]
