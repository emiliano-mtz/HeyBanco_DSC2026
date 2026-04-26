"""
API endpoint para notificaciones de progreso en tiempo real.
Devuelve actividades recientes y cambios de estado.
"""
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.db.models import Count, Q
from datetime import timedelta
import json


@login_required
def activity_feed(request):
    """
    Polling endpoint para notificaciones en tiempo real.
    El frontend lo llama cada 30 segundos.
    Retorna: cambios de tareas UNIEM, objetivos, y entregas urgentes.
    """
    from uniem.models import ProjectTask
    from wellness.models import PersonalObjective
    from academia.models import Assignment

    user    = request.user
    now     = timezone.now()
    since   = now - timedelta(minutes=5)   # Actividad de los últimos 5 min

    notifications = []

    # ── 1. Tareas UNIEM actualizadas recientemente ──────────────────────
    recent_tasks = ProjectTask.objects.filter(
        updated_at__gte=since
    ).select_related('project', 'assigned_to').order_by('-updated_at')[:5]

    for t in recent_tasks:
        status_emoji = {
            'pendiente': '⏸️', 'en_progreso': '🔵', 'revision': '🔍', 'completado': '✅'
        }.get(t.status, '📋')
        notifications.append({
            'type':    'task_update',
            'title':   f'{status_emoji} {t.title}',
            'body':    f'[{t.project.name}] — {t.get_status_display()}',
            'color':   '#4f8ef7',
            'time':    t.updated_at.strftime('%H:%M'),
            'url':     f'/uniem/kanban/?project={t.project.id}',
        })

    # ── 2. Entregas académicas urgentes (próximas 24h) ────────────────
    urgent_deadline = now + timedelta(hours=24)
    urgent = Assignment.objects.filter(
        due_date__gte=now,
        due_date__lte=urgent_deadline,
        status='pendiente'
    ).select_related('subject')[:3]

    for a in urgent:
        notifications.append({
            'type':  'urgent_assignment',
            'title': f'⚠️ Entrega próxima: {a.title}',
            'body':  f'{a.subject.code} — {a.due_date.strftime("%d/%m %H:%M")}',
            'color': '#fbbf24',
            'time':  a.due_date.strftime('%H:%M'),
            'url':   f'/academia/materia/{a.subject.id}/',
        })

    # ── 3. Objetivos personales vencidos ──────────────────────────────
    overdue_objectives = PersonalObjective.objects.filter(
        user=user,
        status__in=['pendiente', 'en_progreso'],
        due_date__lt=now.date(),
    )[:2]

    for obj in overdue_objectives:
        notifications.append({
            'type':  'overdue_objective',
            'title': f'⏰ Objetivo vencido',
            'body':  obj.title,
            'color': '#f87171',
            'time':  obj.due_date.strftime('%d/%m') if obj.due_date else '',
            'url':   '/wellness/objectives/',
        })

    # ── 4. Stats resumen para actualizar contadores en el dashboard ───
    stats = {
        'pending_objectives': PersonalObjective.objects.filter(
            user=user, status__in=['pendiente', 'en_progreso']
        ).count(),
        'active_uniem_tasks': ProjectTask.objects.filter(
            status__in=['pendiente', 'en_progreso']
        ).count(),
        'urgent_assignments': urgent.count(),
    }

    return JsonResponse({
        'notifications': notifications,
        'stats':         stats,
        'timestamp':     now.isoformat(),
    })


@login_required
@require_http_methods(['POST'])
def mark_task_status(request):
    """
    AJAX endpoint para mover tareas Kanban y objetivos.
    Retorna el nuevo estado para actualizar el contador de notificaciones.
    """
    data      = json.loads(request.body)
    item_type = data.get('type', 'task')
    item_id   = data.get('id')
    new_status= data.get('status')

    try:
        if item_type == 'task':
            from uniem.models import ProjectTask
            task = ProjectTask.objects.get(id=item_id)
            old_status = task.status
            task.status = new_status
            task.save(update_fields=['status', 'updated_at'])
            return JsonResponse({
                'success': True,
                'old_status': old_status,
                'new_status': new_status,
                'message': f'Tarea "{task.title}" → {task.get_status_display()}',
            })

        elif item_type == 'objective':
            from wellness.models import PersonalObjective
            obj = PersonalObjective.objects.get(id=item_id, user=request.user)
            obj.status = new_status
            obj.save(update_fields=['status', 'updated_at'])
            return JsonResponse({
                'success': True,
                'new_status': new_status,
                'message': f'Objetivo "{obj.title}" → {obj.get_status_display()}',
            })

    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

    return JsonResponse({'success': False, 'error': 'Tipo inválido'}, status=400)
