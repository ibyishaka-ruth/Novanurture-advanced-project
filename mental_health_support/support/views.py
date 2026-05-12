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
        
        # Clinical Follow-up Status
        active_flagged_session = ChatSession.objects.filter(user=request.user, is_flagged_for_doctor=True).first()
        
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
    return render(request, 'support/chat.html', {'session': session})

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
def save_post(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            post_text = data.get('text')
            if post_text:
                # Posts are NOT approved by default
                post = Post.objects.create(user=request.user, text=post_text, is_approved=False)
                return JsonResponse({'status': 'success', 'message': 'Post submitted for moderation.'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid request'}, status=400)

@csrf_exempt
@login_required
def mind_ai_chat(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user_message = data.get('message', '').lower()
            
            # Simple keyword-based clinical guidance for the demo
            if 'guide' in user_message or 'what can i do' in user_message or 'help' in user_message:
                response_text = "I recommend starting with a gentle grounding exercise: take three deep breaths, focusing only on the air entering and leaving your lungs. You might also find it helpful to record a reflection in your journal about what specifically is weighing on you right now. If you feel overwhelmed, please use the 'Request Doctor Review' button so Dr. Mudenge can provide personal guidance."
            elif 'sad' in user_message or 'depressed' in user_message or 'unhappy' in user_message:
                response_text = "It sounds like you're carrying a heavy burden today. Remember that it's okay not to be okay. Have you been able to sleep or eat well lately? Sometimes small physical comforts can help ground us when our emotions feel stormy."
            elif 'anxious' in user_message or 'scared' in user_message or 'stress' in user_message:
                response_text = "Anxiety can feel like a constant weight. Let's try to focus on the present moment. Can you name three things you can see and two things you can hear right now? This simple practice can help bring you back to the sanctuary of the present."
            else:
                response_text = "Thank you for sharing that with me. Your feelings are valid and important in this sanctuary. Tell me more about what is on your mind, and let's explore it together with kindness."
            
            # 3. Store in history
            session, _ = ChatSession.objects.get_or_create(user=request.user, assigned_doctor__isnull=True)
            ChatMessage.objects.create(session=session, sender='User', message=data.get('message'))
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
