from django.shortcuts import render, redirect, get_object_or_404
from .models import Testimony, Photo, AISupport, UserProfile, Post, ChatSession, ChatMessage, DoctorReview
from django.contrib.auth.models import User
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
import uuid
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json

def home(request):
    testimonies = Testimony.objects.all()
    photos = Photo.objects.all()
    return render(request, 'support/home.html', {'testimonies': testimonies, 'photos': photos})

def about(request):
    return render(request, 'support/about.html')

def testimonies(request):
    testimonies = Testimony.objects.all()
    return render(request, 'support/testimonies.html', {'testimonies': testimonies})

def gallery(request):
    photos = Photo.objects.all()
    return render(request, 'support/gallery.html', {'photos': photos})  

def logout_view(request):
    logout(request)
    return redirect('login')

def faq(request):
    return render(request, 'support/faq.html')  

def contact_us(request):
    return render(request, 'support/contact.html')  

def login_view(request):
    if request.user.is_authenticated:
        return redirect('userdash')
        
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        user = authenticate(request, username=email, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, "Welcome back to your sanctuary.")
            return redirect('userdash')
        else:
            messages.error(request, "Invalid credentials. Please try again.")
            return redirect('login')
    return render(request, 'support/login.html')

def register_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if not email or not password:
            messages.error(request, 'Please fill in all fields.')
            return redirect('register')

        if password == confirm_password:
            if User.objects.filter(username=email).exists():
                messages.error(request, 'This email is already registered.')
                return redirect('register')
            
            try:
                user = User.objects.create_user(username=email, email=email, password=password)
                user.save()
                # Create UserProfile
                UserProfile.objects.create(user=user, anonymous_id=uuid.uuid4().hex[:12])
                messages.success(request, 'Registration successful! Welcome to Novanurture.')
                return redirect('login')
            except Exception as e:
                messages.error(request, f'Registration error: {str(e)}')
        else:
            messages.error(request, 'Passwords do not match.')
    return render(request, 'support/register.html')

@login_required
def dashboard(request):
    try:
        profile, created = UserProfile.objects.get_or_create(user=request.user)
        
        # Handle flagging from chat or dashboard
        if request.method == 'POST' and 'flag_session' in request.POST:
            session_id = request.POST.get('flag_session')
            session = get_object_or_404(ChatSession, id=session_id, user=request.user)
            session.is_flagged_for_doctor = True
            session.save()
            messages.success(request, "A request has been sent to Dr. Charles Mudenge. He will review your case shortly.")
            return redirect('userdash')

        # Calculate Real Stats
        all_user_posts = Post.objects.filter(user=request.user)
        journal_count = all_user_posts.count()
        sanctuary_level = (journal_count // 5) + 1
        
        # AI Insights (Messages from AI in latest session)
        latest_session = ChatSession.objects.filter(user=request.user).order_by('-started_at').first()
        ai_insights_count = ChatMessage.objects.filter(session=latest_session, sender='AI').count() if latest_session else 0
        
        # Mood History (Last 7 Days)
        mood_history = list(all_user_posts.order_by('-created_at')[:7].values_list('mood', flat=True))
        mood_history.reverse() # Chronological
        
        # Clinical Follow-up Status (Get the absolute latest flagged session to ensure we show the most recent doctor response)
        active_flagged_session = ChatSession.objects.filter(user=request.user, is_flagged_for_doctor=True).order_by('-started_at').first()
        
        display_name = request.user.username.split('@')[0] if '@' in request.user.username else request.user.username
        placeholder_range = range(7 - len(mood_history))

        context = {
            'profile': profile,
            'display_name': display_name,
            'journal_count': journal_count,
            'sanctuary_level': sanctuary_level,
            'ai_insights_count': ai_insights_count,
            'mood_history': mood_history,
            'placeholder_range': placeholder_range,
            'active_flagged_session': active_flagged_session,
            'recent_posts': all_user_posts.order_by('-created_at')[:5],
        }
        
        if profile.is_admin:
            # Admin sees pending posts for moderation
            context['pending_posts'] = Post.objects.filter(is_approved=False).order_by('-created_at')
            return render(request, 'support/admin_dash.html', context)
        
        if profile.is_doctor:
            # Doctor sees flagged chat sessions
            context['flagged_sessions'] = ChatSession.objects.filter(is_flagged_for_doctor=True, assigned_doctor__isnull=True)
            context['my_cases'] = ChatSession.objects.filter(assigned_doctor=request.user)
            return render(request, 'support/doctor_dash.html', context)
        
        # Regular User
        context['recent_posts'] = Post.objects.filter(user=request.user).order_by('-created_at')[:5]
        return render(request, 'support/userdash.html', context)
    except Exception as e:
        print(f"DASHBOARD ERROR: {str(e)}")
        messages.error(request, f"An error occurred in the sanctuary dashboard: {str(e)}")
        return render(request, 'support/userdash.html', {'error': True})

@login_required
def chat_view(request):
    # Ensure a ChatSession exists for the user
    session, created = ChatSession.objects.get_or_create(user=request.user, assigned_doctor__isnull=True)
    chat_history = ChatMessage.objects.filter(session=session).order_by('timestamp')
    return render(request, 'support/chat.html', {'session': session, 'chat_history': chat_history})

@login_required
def reflect(request):
    return render(request, 'support/reflect.html')  

@csrf_exempt
@login_required
def save_post(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            text = data.get('text')
            mood = data.get('mood', 5)
            if text:
                Post.objects.create(user=request.user, text=text, mood=mood)
                return JsonResponse({'status': 'success', 'message': 'Reflection saved.'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid request'}, status=400)

@login_required
def post(request):
    # Users only see approved posts. Admins see everything.
    profile = UserProfile.objects.get(user=request.user)
    if profile.is_admin:
        posts = Post.objects.all().order_by('-created_at')
    else:
        posts = Post.objects.filter(is_approved=True).order_by('-created_at')
    
    return render(request, 'support/post.html', {'posts': posts})

@csrf_exempt
@login_required
def mind_ai_chat(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            original_message = data.get('message', '')
            user_message = original_message.lower()
            
            # 1. Strict Health Filter
            health_keywords = ['sad', 'depressed', 'unhappy', 'cry', 'lonely', 'miserable', 
                               'anxious', 'scared', 'stress', 'worried', 'panic', 'nervous',
                               'angry', 'mad', 'frustrated', 'hate', 'annoyed',
                               'hello', 'hi', 'hey', 'anybody', 'help', 'guide', 'advice', 'how to', 'feel']
            
            # If no health keywords are found, the AI remains silent or redirects strictly
            if not any(k in user_message for k in health_keywords):
                response_text = "I am specialized strictly in emotional wellness and mental health. I cannot assist with non-health topics, as my purpose is to maintain this sanctuary for your mind. How are you feeling emotionally?"
            
            # 2. Clinical Responses (Intense & Varied)
            if any(k in user_message for k in ['guide', 'what can i do', 'help', 'advice', 'how to']):
                guides = [
                    "I recommend starting with a grounding exercise: find 5 things you can see, 4 you can touch, and 3 you can hear. How does your body feel as you do this?",
                    "Try this: breathe in for 4 seconds, hold for 4, and exhale for 4. It's a clinical technique to reset your nervous system. What do you feel is the biggest obstacle to your peace today?",
                    "Sometimes the best first step is simply naming the feeling. If you had to give your current emotion a color or a shape, what would it be? Let's explore why that is."
                ]
                response_text = random.choice(guides)
            
            elif any(k in user_message for k in ['sad', 'depressed', 'unhappy', 'cry', 'lonely', 'miserable']):
                sad_responses = [
                    "It sounds like you're carrying a heavy burden today. In this sanctuary, you don't have to carry it alone. When was the last time you felt truly heard? I'm listening now.",
                    "Deep sadness can feel like an ocean. It's okay to just float for a while. What is one small thing—even something tiny—that brought a flicker of light to your day?",
                    "I hear the pain in your words. Your emotions are valid and deserve space. If you could say one thing to your sadness right now, what would it be?"
                ]
                response_text = random.choice(sad_responses)
            
            elif any(k in user_message for k in ['anxious', 'scared', 'stress', 'worried', 'panic', 'nervous']):
                anxious_responses = [
                    "Anxiety often lives in the future, but you are here, safe in this moment. Close your eyes and tell me: what is the very first sensation you feel in your feet?",
                    "That tightness in your chest is your body trying to protect you, but you are safe here. Can we try to slow down your thoughts together? What is the loudest worry in your mind right now?",
                    "I understand how overwhelming this feels. Let's break it down—if you could change just one small thing about your environment right now to feel safer, what would it be?"
                ]
                response_text = random.choice(anxious_responses)
            
            elif any(k in user_message for k in ['angry', 'mad', 'frustrated', 'hate', 'annoyed']):
                angry_responses = [
                    "Anger is often just a shield for a deeper hurt. It's safe to lower that shield here. What feels most unfair to you in this moment?",
                    "I can feel the intensity of your frustration. Instead of pushing it away, let's look at it. Where in your body do you feel this heat the most?",
                    "It is healthy to express your anger. Tell me: if this frustration had a voice, what would it be shouting right now? I am here to witness it without judgment."
                ]
                response_text = random.choice(angry_responses)

            elif any(k in user_message for k in ['hello', 'hi', 'hey', 'anybody']):
                greetings = [
                    "Welcome back to your sanctuary. I've been holding this space for you. How has your heart been since we last spoke?",
                    "Hello. I'm so glad you've returned. Take a deep breath—you are safe here. What is the most important thing on your mind right now?",
                    "Greetings. I am Mind AI, and I am fully present with you. How are you processing your world today?"
                ]
                response_text = random.choice(greetings)

            else:
                fallbacks = [
                    "That's a profound reflection. How does that thought sit with your inner sense of peace?",
                    "I appreciate your honesty. In our sanctuary, truth is the first step to healing. Tell me more—what lies beneath that thought?",
                    "I hear you clearly. Let's dive deeper: how is this specific situation affecting your ability to find calm today?",
                    "Thank you for sharing that. It takes courage to be open. How can we work together in this moment to make you feel more grounded?"
                ]
                response_text = random.choice(fallbacks)
            
            # 3. Store in history
            session, _ = ChatSession.objects.get_or_create(user=request.user, assigned_doctor__isnull=True)
            ChatMessage.objects.create(session=session, sender='User', message=original_message)
            ChatMessage.objects.create(session=session, sender='AI', message=response_text)
            
            return JsonResponse({'status': 'success', 'reply': response_text})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid request'}, status=400)

@login_required
def get_posts(request):
    posts = Post.objects.filter(is_approved=True).order_by('-created_at')
    post_data = [{'user': {'username': post.user.username}, 'text': post.text, 'created_at': post.created_at} for post in posts]
    return JsonResponse(post_data, safe=False)

# Role Specific Views
@login_required
def approve_post(request, post_id):
    profile = UserProfile.objects.get(user=request.user)
    if not profile.is_admin:
        return redirect('userdash')
    
    post = get_object_or_404(Post, id=post_id)
    post.is_approved = True
    post.save()
    messages.success(request, "Post approved.")
    return redirect('userdash')

@login_required
def claim_case(request, session_id):
    profile = UserProfile.objects.get(user=request.user)
    if not profile.is_doctor:
        return redirect('userdash')
    
    session = get_object_or_404(ChatSession, id=session_id)
    session.assigned_doctor = request.user
    session.save()
    messages.success(request, "Case claimed. You can now review the conversation.")
    return redirect('userdash')

@login_required
def review_case(request, session_id):
    profile = UserProfile.objects.get(user=request.user)
    if not profile.is_doctor:
        return redirect('userdash')
    
    session = get_object_or_404(ChatSession, id=session_id, assigned_doctor=request.user)
    chat_history = ChatMessage.objects.filter(session=session).order_by('timestamp')
    
    if request.method == 'POST':
        clinical_notes = request.POST.get('clinical_notes')
        user_message = request.POST.get('user_message')
        
        # Save the follow-up
        from .models import DoctorFollowUp
        DoctorFollowUp.objects.create(
            session=session,
            doctor=request.user,
            clinical_notes=clinical_notes,
            user_message=user_message
        )
        
        # Mark session as no longer needing urgent flag if you wish, 
        # but keep it flagged for history. 
        messages.success(request, "Clinical follow-up submitted successfully.")
        return redirect('userdash')

    return render(request, 'support/review_case.html', {
        'session': session,
        'chat_history': chat_history
    })

@login_required
def appointments(request):
    latest_flagged = ChatSession.objects.filter(user=request.user, is_flagged_for_doctor=True).order_by('-started_at').first()
    return render(request, 'support/appointments.html', {'latest_flagged': latest_flagged})
