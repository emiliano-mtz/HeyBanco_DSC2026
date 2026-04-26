from django.urls import path
from . import views
from .notifications import activity_feed, mark_task_status

app_name = 'wellness'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('objectives/', views.objectives, name='objectives'),
    # Notification / activity API
    path('api/activity/', activity_feed, name='activity_feed'),
    path('api/mark-status/', mark_task_status, name='mark_status'),

    # AI Insights
    path('ai-insights/', views.get_wellness_ai_insights, name='ai_insights'),
]
