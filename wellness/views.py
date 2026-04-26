from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse
from datetime import date, timedelta
import json

from wellness.models import PersonalObjective, DailyReport
from academia.models import Assignment, Subject
from finances.models import Transaction
from uniem.models import ProjectTask
from calendar_hub.google_calendar import fetch_upcoming_events


def login_view(request):
    if request.user.is_authenticated:
        return redirect('wellness:dashboard')
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('wellness:dashboard')
        messages.error(request, 'Usuario o contraseña incorrectos.')
    return render(request, 'wellness/login.html')


def logout_view(request):
    logout(request)
    return redirect('wellness:login')


@login_required
def dashboard(request):
    today = date.today()
    user = request.user

    # Objetivos del día
    pending_objectives = PersonalObjective.objects.filter(
        user=user, status__in=['pendiente', 'en_progreso']
    ).order_by('due_date', '-priority')[:5]

    # Próximas actividades académicas
    upcoming_assignments = Assignment.objects.filter(
        due_date__gte=timezone.now(),
        status='pendiente'
    ).order_by('due_date')[:5]

    # Gastos de la semana
    week_start = today - timedelta(days=7)
    recent_transactions = Transaction.objects.filter(
        date__gte=week_start,
        transaction_type='gasto'
    ).order_by('-date')[:6]

    week_expenses = sum(t.amount for t in Transaction.objects.filter(
        date__gte=week_start, transaction_type='gasto'
    ))

    # Tareas UNIEM pendientes
    uniem_tasks = ProjectTask.objects.filter(
        status__in=['pendiente', 'en_progreso']
    ).order_by('-priority', 'due_date')[:5]

    # Gastos por categoría (último mes)
    month_start = today.replace(day=1)
    monthly_transactions = Transaction.objects.filter(
        date__gte=month_start, transaction_type='gasto'
    ).select_related('category')

    category_expenses = {}
    for t in monthly_transactions:
        cat_name = t.category.name if t.category else 'Otros'
        cat_color = t.category.color if t.category else '#6B7280'
        if cat_name not in category_expenses:
            category_expenses[cat_name] = {'total': 0, 'color': cat_color}
        category_expenses[cat_name]['total'] += float(t.amount)

    chart_labels = list(category_expenses.keys())
    chart_data = [v['total'] for v in category_expenses.values()]
    chart_colors = [v['color'] for v in category_expenses.values()]

    # Stats rápidas
    total_objectives = PersonalObjective.objects.filter(user=user).count()
    completed_objectives = PersonalObjective.objects.filter(user=user, status='completado').count()
    objective_progress = round((completed_objectives / total_objectives * 100) if total_objectives else 0)

    # Interfaz con Google Calendar
    calendar_events = fetch_upcoming_events(user, days=7, max_results=8) if user.is_authenticated else []

    context = {
        'calendar_events': calendar_events,
        'pending_objectives': pending_objectives,
        'upcoming_assignments': upcoming_assignments,
        'recent_transactions': recent_transactions,
        'uniem_tasks': uniem_tasks,
        'week_expenses': week_expenses,
        'chart_labels': json.dumps(chart_labels),
        'chart_data': json.dumps(chart_data),
        'chart_colors': json.dumps(chart_colors),
        'total_objectives': total_objectives,
        'completed_objectives': completed_objectives,
        'objective_progress': objective_progress,
        'today': today,
    }
    return render(request, 'wellness/dashboard.html', context)


@login_required
def objectives(request):
    user = request.user
    status_filter = request.GET.get('status', '')
    category_filter = request.GET.get('category', '')

    objs = PersonalObjective.objects.filter(user=user)
    if status_filter:
        objs = objs.filter(status=status_filter)
    if category_filter:
        objs = objs.filter(category=category_filter)

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create':
            PersonalObjective.objects.create(
                user=user,
                title=request.POST['title'],
                description=request.POST.get('description', ''),
                category=request.POST.get('category', 'personal'),
                priority=request.POST.get('priority', 'media'),
                due_date=request.POST.get('due_date') or None,
            )
            messages.success(request, '✅ Objetivo creado exitosamente.')
            return redirect('wellness:objectives')

        elif action == 'update_status':
            obj_id = request.POST.get('obj_id')
            new_status = request.POST.get('status')
            obj = get_object_or_404(PersonalObjective, id=obj_id, user=user)
            obj.status = new_status
            obj.save()
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'success': True})
            return redirect('wellness:objectives')

        elif action == 'delete':
            obj_id = request.POST.get('obj_id')
            PersonalObjective.objects.filter(id=obj_id, user=user).delete()
            messages.success(request, 'Objetivo eliminado.')
            return redirect('wellness:objectives')

    context = {
        'objectives': objs,
        'status_choices': PersonalObjective.STATUS_CHOICES,
        'category_choices': PersonalObjective.CATEGORY_CHOICES,
        'priority_choices': PersonalObjective.PRIORITY_CHOICES,
        'current_status': status_filter,
        'current_category': category_filter,
    }
    return render(request, 'wellness/objectives.html', context)


@login_required
def get_wellness_ai_insights(request):
    import os
    try:
        from google import genai
    except ImportError:
        return JsonResponse({'error': 'La librería google-genai no está instalada.'}, status=500)

    from django.conf import settings
    api_key = getattr(settings, 'GEMINI_API_KEY', os.getenv('GEMINI_API_KEY'))
    if not api_key:
        return JsonResponse({'error': '⚠️ API Key de Gemini no configurada.'}, status=400)
    
    try:
        client = genai.Client(api_key=api_key)
        user = request.user
        today = date.today()
        
        # Recopilar métricas
        pending_objs = PersonalObjective.objects.filter(user=user, status__in=['pendiente', 'en_progreso']).count()
        completed_objs = PersonalObjective.objects.filter(user=user, status='completado').count()
        
        overdue_uniem = ProjectTask.objects.filter(
            status__in=['pendiente', 'en_progreso'], 
            due_date__lt=today
        ).count()
        
        entregas = Assignment.objects.filter(due_date__gte=timezone.now(), status='pendiente').count()
        semana = today - timedelta(days=7)
        gastos_semana = sum(t.amount for t in Transaction.objects.filter(date__gte=semana, transaction_type='gasto'))
        
        events = fetch_upcoming_events(user, days=1, max_results=5) if user.is_authenticated else []
        calendar_text = "Sin eventos hoy." if not events else ", ".join([e.get('title', 'Evento') for e in events])
        
        prompt = (
            f"Eres un analista experto para Wellness Hub. "
            f"Contexto de {user.username} hoy: \n"
            f"- Salud financiera: Gastó ${gastos_semana:,.2f} MXN en los últimos 7 días. \n"
            f"- Objetivos completados: {completed_objs} (pendientes: {pending_objs}). \n"
            f"- UNIEM: Tareas vencidas: {overdue_uniem}. \n"
            f"- Horario: {calendar_text}. "
            f"Genera un análisis interactivo combinando su rendimiento y recomendaciones. "
            f"Asegúrate de mencionar explícitamente su salud financiera, cuántos objetivos ha completado, si tiene tareas vencidas de la UNIEM y su horario. "
            f"Manténlo en máximo 3 párrafos cortos y en formato HTML válido (usando <p>, <strong>, etc.)."
        )
        
        response = client.models.generate_content(
            model='gemini-flash-latest',
            contents=prompt,
        )
        return JsonResponse({'insights': response.text})
    except Exception as e:
        return JsonResponse({'error': f'Error de análisis IA: {str(e)}'}, status=500)
