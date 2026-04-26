from django.contrib import admin
from .models import PersonalObjective, DailyReport


@admin.register(PersonalObjective)
class PersonalObjectiveAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'priority', 'status', 'due_date']
    list_filter = ['status', 'priority', 'category']
    search_fields = ['title', 'description']
    list_editable = ['status', 'priority']


@admin.register(DailyReport)
class DailyReportAdmin(admin.ModelAdmin):
    list_display = ['date', 'pending_objectives', 'completed_objectives', 'total_expenses', 'email_sent']
    list_filter = ['email_sent']
