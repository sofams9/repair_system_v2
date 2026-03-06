from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing, name='landing'),
    path('equipment/', views.equipment_list, name='equipment_list'),
    path('equipment/create/', views.equipment_create, name='equipment_create'),
    path('requests/', views.request_list, name='request_list'),
    path('requests/create/', views.request_create, name='request_create'),
    path('services/', views.services, name='services'),
    path('reviews/', views.reviews, name='reviews'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('profile/', views.profile, name='profile'),
    path('requests/<int:pk>/', views.request_detail, name='request_detail'),
    path('requests/<int:pk>/update/', views.request_update, name='request_update'),
    path('request/<int:pk>/assign/', views.request_assign, name='request_assign'),
    path('request/<int:pk>/update_status/', views.request_update_status, name='request_update_status'),
    path('request/<int:pk>/complete/', views.request_complete, name='request_complete'),
]