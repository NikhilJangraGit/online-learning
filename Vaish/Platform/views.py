from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Q, Sum, Avg
from .models import Course, Enrollment, Profile, Lesson, LessonCompletion, Review, Certificate
from .forms import CourseForm, CustomUserCreationForm, LessonForm, ReviewForm
from django.contrib.auth.models import User

def home(request):
    query = request.GET.get('q', '')
    courses = Course.objects.all()
    search_results = []
    
    if query:
        search_results = list(courses.filter(
            Q(title__icontains=query) | 
            Q(description__icontains=query) | 
            Q(instructor__username__icontains=query)
        ))
    
    featured = Course.objects.all().order_by('-created_at')[:3]
    
    top_learners = list(Profile.objects.filter(
        is_instructor=False,
        points_xp__gt=0
    ).select_related('user').order_by('-points_xp')[:10])
    
    return render(request, 'Platform/home.html', {
        'courses': courses, 
        'featured': featured, 
        'query': query,
        'search_results': search_results,
        'top_learners': top_learners,
    })


def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        is_instructor = request.POST.get('is_instructor') == 'on'
        if form.is_valid():
            user = form.save()
            profile, created = Profile.objects.get_or_create(user=user)
            profile.is_instructor = is_instructor
            profile.save()
            login(request, user)
            messages.success(request, f'Welcome {user.username}! Your account has been created successfully. 🎉')
            return redirect('home')
        else:
            # Pass form errors to template
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field.replace("_", " ").title()}: {error}')
    else:
        form = CustomUserCreationForm()
    return render(request, 'Platform/register.html', {'form': form})


def user_login(request):
    next_url = request.GET.get('next') or request.POST.get('next') or 'home'
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect(next_url)
        else:
            messages.error(request, 'Invalid credentials')
    return render(request, 'Platform/login.html', {'next': next_url})


def user_logout(request):
    logout(request)
    return redirect('home')


@login_required
def upload_course(request):
    if not request.user.profile.is_instructor:
        return redirect('home')
    if request.method == 'POST':
        form = CourseForm(request.POST, request.FILES)
        if form.is_valid():
            course = form.save(commit=False)
            course.instructor = request.user
            course.save()
            return redirect('instructor_dashboard')
    else:
        form = CourseForm()
    return render(request, 'Platform/upload_course.html', {'form': form})


@login_required
def instructor_dashboard(request):
    if not request.user.profile.is_instructor:
        return redirect('home')
    
    courses = Course.objects.filter(instructor=request.user)
    
    # Statistics for graphs
    total_students = Enrollment.objects.filter(course__instructor=request.user).count()
    total_courses = courses.count()
    total_revenue = Enrollment.objects.filter(course__instructor=request.user).aggregate(
        total=Sum('course__price')
    )['total'] or 0
    
    # Course performance data
    course_stats = []
    for course in courses:
        enrollments = Enrollment.objects.filter(course=course).count()
        course_stats.append({
            'title': course.title[:20] + '...' if len(course.title) > 20 else course.title,
            'enrollments': enrollments,
            'revenue': enrollments * course.price
        })
    
    context = {
        'courses': courses,
        'total_students': total_students,
        'total_courses': total_courses,
        'total_revenue': total_revenue,
        'course_stats': course_stats
    }
    
    return render(request, 'Platform/instructor_dashboard.html', context)


@login_required
def edit_course(request, course_id):
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    if request.method == 'POST':
        form = CourseForm(request.POST, request.FILES, instance=course)
        if form.is_valid():
            form.save()
            return redirect('instructor_dashboard')
    else:
        form = CourseForm(instance=course)
    return render(request, 'Platform/edit_course.html', {'form': form, 'course': course})


@login_required
def delete_course(request, course_id):
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    if request.method == 'POST':
        course.delete()
        return redirect('instructor_dashboard')
    return render(request, 'Platform/delete_course.html', {'course': course})


@login_required
def manage_course(request, course_id):
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    enrollments = Enrollment.objects.filter(course=course).select_related('student')
    blocked_student_ids = list(course.students_blocked.values_list('id', flat=True))
    return render(request, 'Platform/manage_course.html', {
        'course': course,
        'enrollments': enrollments,
        'blocked_student_ids': blocked_student_ids,
    })


def course_detail(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    enrolled = request.user.is_authenticated and Enrollment.objects.filter(student=request.user, course=course).exists()
    reviews = Review.objects.filter(course=course)
    avg_rating = reviews.aggregate(avg=Avg('rating'))['avg'] or 0
    total_reviews = reviews.count()
    lessons_count = course.lessons.count()
    
    return render(request, 'Platform/course_detail.html', {
        'course': course,
        'enrolled': enrolled,
        'avg_rating': avg_rating,
        'total_reviews': total_reviews,
        'lessons_count': lessons_count,
    })


@login_required
def buy_course(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    if not Enrollment.objects.filter(student=request.user, course=course).exists():
        Enrollment.objects.create(student=request.user, course=course)
    return redirect('watch_course', course_id=course_id)


@login_required
def watch_course(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    enrollment = Enrollment.objects.filter(student=request.user, course=course).first()
    
    if not enrollment:
        return redirect('course_detail', course_id=course_id)
    
    # Check if student is blocked
    if course.students_blocked.filter(id=request.user.id).exists():
        messages.error(request, 'You have been blocked from this course.')
        return redirect('my_courses')
    
    lessons = course.lessons.all()
    completed_lesson_ids = set(
        LessonCompletion.objects.filter(student=request.user, lesson__course=course)
        .values_list('lesson_id', flat=True)
    )

    selected_lesson = None
    lesson_id = request.GET.get('lesson')
    if lesson_id:
        selected_lesson = lessons.filter(id=lesson_id).first()
    if not selected_lesson:
        selected_lesson = lessons.first()

    allowed_lessons = []
    allowed = True
    for lesson in lessons:
        if allowed:
            allowed_lessons.append(lesson.id)
        if lesson.id not in completed_lesson_ids:
            allowed = False

    if selected_lesson and selected_lesson.id not in allowed_lessons:
        messages.warning(request, 'Please complete earlier lessons before watching this one.')
        selected_lesson = lessons.filter(id__in=allowed_lessons).first() if allowed_lessons else None

    certificate = Certificate.objects.filter(student=request.user, course=course).first()
    all_completed = lessons.exists() and lessons.count() == len(completed_lesson_ids)

    return render(request, 'Platform/watch_course.html', {
        'course': course,
        'lessons': lessons,
        'completed_lessons': completed_lesson_ids,
        'selected_lesson': selected_lesson,
        'allowed_lessons': allowed_lessons,
        'certificate': certificate,
        'all_completed': all_completed,
    })


@login_required
def my_courses(request):
    enrollments = Enrollment.objects.filter(student=request.user).select_related('course')
    return render(request, 'Platform/my_courses.html', {'enrollments': enrollments})


@login_required
def profile(request):
    courses_taught = []
    if request.user.profile.is_instructor:
        courses_taught = Course.objects.filter(instructor=request.user)
    enrollments = Enrollment.objects.filter(student=request.user).select_related('course')
    return render(request, 'Platform/profile.html', {
        'courses_taught': courses_taught,
        'enrollments': enrollments,
    })


def code_playground(request):
    return render(request, 'Platform/code_playground.html')


# ===== BLOCKING FUNCTIONALITY =====

@login_required
def block_student(request, course_id, student_id):
    """Instructor can block a student from their course"""
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    student = get_object_or_404(User, id=student_id)
    
    course.students_blocked.add(student)
    messages.success(request, f'{student.username} has been blocked from this course.')
    return redirect('manage_course', course_id=course_id)


@login_required
def unblock_student(request, course_id, student_id):
    """Instructor can unblock a student"""
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    student = get_object_or_404(User, id=student_id)
    
    course.students_blocked.remove(student)
    messages.success(request, f'{student.username} has been unblocked.')
    return redirect('manage_course', course_id=course_id)


# ===== LESSONS MANAGEMENT =====

@login_required
def add_lesson(request, course_id):
    """Instructor adds a lesson to their course"""
    course = get_object_or_404(Course, id=course_id, instructor=request.user)
    
    if request.method == 'POST':
        form = LessonForm(request.POST, request.FILES)
        if form.is_valid():
            lesson = form.save(commit=False)
            lesson.course = course
            lesson.save()
            messages.success(request, f'Lesson "{lesson.title}" added successfully.')
            return redirect('manage_course', course_id=course_id)
    else:
        form = LessonForm()
    
    return render(request, 'Platform/add_lesson.html', {'form': form, 'course': course})


@login_required
def complete_lesson(request, lesson_id):
    """Mark lesson as complete and award XP points"""
    lesson = get_object_or_404(Lesson, id=lesson_id)
    course = lesson.course
    
    # Check if student is enrolled
    if not Enrollment.objects.filter(student=request.user, course=course).exists():
        return redirect('home')
    
    # Check if already completed
    completion, created = LessonCompletion.objects.get_or_create(
        student=request.user,
        lesson=lesson
    )
    
    if created:
        # Award XP points for completing a lesson (50 XP per lesson)
        profile = request.user.profile
        profile.points_xp += 50
        profile.save()

        messages.success(request, f'Lesson marked as complete! +50 XP 🎉 (Total: {profile.points_xp} XP)')
        
        total_lessons = Lesson.objects.filter(course=course).count()
        completed_lessons_count = LessonCompletion.objects.filter(student=request.user, lesson__course=course).count()
        if total_lessons > 0 and completed_lessons_count == total_lessons:
            Certificate.objects.get_or_create(student=request.user, course=course)
            messages.success(request, 'Congratulations! You have completed the full course and earned a certificate 🏆')
    else:
        messages.info(request, 'You have already completed this lesson.')
    
    return redirect('watch_course', course_id=course.id)


# ===== ADMIN DASHBOARD =====

def admin_required(view_func):
    """Decorator to check if user is admin/staff"""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            messages.error(request, 'Access denied.')
            return redirect('home')
        return view_func(request, *args, **kwargs)
    return wrapper


@login_required
@admin_required
def admin_dashboard(request):
    """Admin dashboard with statistics"""
    total_students = User.objects.filter(profile__is_instructor=False).count()
    total_instructors = User.objects.filter(profile__is_instructor=True).count()
    total_courses = Course.objects.count()
    total_enrollments = Enrollment.objects.count()
    
    recent_enrollments = Enrollment.objects.select_related('student', 'course')[:10]
    popular_courses = Course.objects.annotate(
        student_count=Count('enrollments')
    ).order_by('-student_count')[:5]
    
    context = {
        'total_students': total_students,
        'total_instructors': total_instructors,
        'total_courses': total_courses,
        'total_enrollments': total_enrollments,
        'recent_enrollments': recent_enrollments,
        'popular_courses': popular_courses,
    }
    
    return render(request, 'Platform/admin_dashboard.html', context)


@login_required
@admin_required
def admin_manage_users(request):
    """Admin manage users - enable/disable instructors"""
    users = User.objects.select_related('profile').all()
    
    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        action = request.POST.get('action')
        
        user = get_object_or_404(User, id=user_id)
        
        if action == 'make_instructor':
            user.profile.is_instructor = True
            user.profile.save()
            messages.success(request, f'{user.username} is now an instructor.')
        elif action == 'make_student':
            user.profile.is_instructor = False
            user.profile.save()
            messages.success(request, f'{user.username} is now a student.')
        elif action == 'deactivate':
            user.is_active = False
            user.save()
            messages.success(request, f'{user.username} has been deactivated.')
        elif action == 'activate':
            user.is_active = True
            user.save()
            messages.success(request, f'{user.username} has been activated.')
        
        return redirect('admin_manage_users')
    
    return render(request, 'Platform/admin_manage_users.html', {'users': users})


@login_required
@admin_required
def admin_manage_courses(request):
    """Admin manage courses"""
    courses = Course.objects.annotate(
        student_count=Count('enrollments')
    ).select_related('instructor')
    
    if request.method == 'POST':
        course_id = request.POST.get('course_id')
        action = request.POST.get('action')
        
        course = get_object_or_404(Course, id=course_id)
        
        if action == 'delete':
            course.delete()
            messages.success(request, f'Course "{course.title}" has been deleted.')
        
        return redirect('admin_manage_courses')
    
    return render(request, 'Platform/admin_manage_courses.html', {'courses': courses})


# ===== REVIEWS & RATINGS =====

@login_required
def add_review(request, course_id):
    """Student can add/edit a review for a course"""
    course = get_object_or_404(Course, id=course_id)
    
    # Check if student is enrolled
    enrollment = Enrollment.objects.filter(student=request.user, course=course).first()
    if not enrollment:
        messages.error(request, 'You must be enrolled in this course to review it.')
        return redirect('course_detail', course_id=course_id)
    
    # Get existing review if it exists
    review = Review.objects.filter(student=request.user, course=course).first()
    
    if request.method == 'POST':
        form = ReviewForm(request.POST, instance=review)
        if form.is_valid():
            existed = review is not None
            review = form.save(commit=False)
            review.student = request.user
            review.course = course
            review.save()
            action = 'updated' if existed else 'created'
            messages.success(request, f'Your review has been {action} successfully!')
            return redirect('course_detail', course_id=course_id)
    else:
        form = ReviewForm(instance=review)
    
    return render(request, 'Platform/add_review.html', {'form': form, 'course': course})


@login_required
def course_reviews(request, course_id):
    """View all reviews for a course"""
    course = get_object_or_404(Course, id=course_id)
    reviews = Review.objects.filter(course=course).select_related('student')
    
    # Calculate average rating
    avg_rating = reviews.aggregate(avg=Avg('rating'))['avg'] or 0
    
    context = {
        'course': course,
        'reviews': reviews,
        'avg_rating': avg_rating,
        'total_reviews': reviews.count(),
    }
    
    return render(request, 'Platform/course_reviews.html', context)


@login_required
def certificates(request):
    """Display certificates earned by the current student"""
    certificates = Certificate.objects.filter(student=request.user).select_related('course').order_by('-issued_at')
    return render(request, 'Platform/certificates.html', {
        'certificates': certificates,
    })


# ===== LEADERBOARD & GAMIFICATION =====

def leaderboard(request):
    """Display top learners based on XP points"""
    # Get top 50 learners (students only)
    top_learners = Profile.objects.filter(
        is_instructor=False,
        points_xp__gt=0
    ).select_related('user').order_by('-points_xp')[:50]
    
    context = {
        'top_learners': top_learners,
    }
    
    return render(request, 'Platform/leaderboard.html', context)
