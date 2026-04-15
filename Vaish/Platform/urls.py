from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('upload/', views.upload_course, name='upload_course'),
    path('dashboard/instructor/', views.instructor_dashboard, name='instructor_dashboard'),
    path('dashboard/student/', views.my_courses, name='my_courses'),
    path('course/<int:course_id>/', views.course_detail, name='course_detail'),
    path('course/<int:course_id>/manage/', views.manage_course, name='manage_course'),
    path('course/<int:course_id>/edit/', views.edit_course, name='edit_course'),
    path('course/<int:course_id>/delete/', views.delete_course, name='delete_course'),
    path('buy/<int:course_id>/', views.buy_course, name='buy_course'),
    path('watch/<int:course_id>/', views.watch_course, name='watch_course'),
    path('profile/', views.profile, name='profile'),
    path('playground/', views.code_playground, name='playground'),
    
    # Blocking features
    path('course/<int:course_id>/block/<int:student_id>/', views.block_student, name='block_student'),
    path('course/<int:course_id>/unblock/<int:student_id>/', views.unblock_student, name='unblock_student'),
    
    # Lessons management
    path('course/<int:course_id>/add-lesson/', views.add_lesson, name='add_lesson'),
    path('lesson/<int:lesson_id>/complete/', views.complete_lesson, name='complete_lesson'),
    
    # Admin dashboard
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/users/', views.admin_manage_users, name='admin_manage_users'),
    path('admin/courses/', views.admin_manage_courses, name='admin_manage_courses'),
    
    # Reviews and ratings
    path('course/<int:course_id>/review/', views.add_review, name='add_review'),
    path('course/<int:course_id>/reviews/', views.course_reviews, name='course_reviews'),
    path('certificates/', views.certificates, name='certificates'),
    
    # Leaderboard
    path('leaderboard/', views.leaderboard, name='leaderboard'),
]

