"""
Management command: daily_report
Ejecuta: python manage.py daily_report

Envía un email diario a las 8am con:
  - Eventos de Google Calendar del día de hoy
  - Objetivos pendientes del día
  - Próximas entregas académicas (7 días)
  - Resumen de gastos de la semana
  - Tareas UNIEM activas

Automatizado via Windows Task Scheduler (ver: scripts/iniciar_reporte_diario.bat)
"""
from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.db.models import Sum
from datetime import date, timedelta


def _get_calendar_user():
    """
    Encuentra el primer usuario que tiene Google Calendar conectado.
    Para un hub personal es siempre el mismo usuario.
    """
    try:
        from allauth.socialaccount.models import SocialToken
        token = SocialToken.objects.filter(
            account__provider='google'
        ).select_related('account__user').first()
        return token.account.user if token else None
    except Exception:
        return None


def _fetch_calendar_events_for_today(user):
    """Trae los eventos de Google Calendar del user para hoy."""
    if not user:
        return []
    try:
        from calendar_hub.google_calendar import fetch_today_events
        return fetch_today_events(user)
    except Exception as e:
        print(f"[daily_report] Error fetching calendar: {e}")
        return []


def _fetch_upcoming_calendar_events(user, days=7):
    """Trae los próximos N días de eventos del calendario."""
    if not user:
        return []
    try:
        from calendar_hub.google_calendar import fetch_upcoming_events
        return fetch_upcoming_events(user, days=days, max_results=30)
    except Exception as e:
        print(f"[daily_report] Error fetching upcoming calendar: {e}")
        return []


class Command(BaseCommand):
    help = 'Envia el reporte de estatus personal diario por email.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--email', type=str, default=None,
            help='Email destino (sobreescribe la config del .env)'
        )
        parser.add_argument(
            '--dry-run', action='store_true',
            help='Solo imprime el reporte, no envia email.'
        )

    def handle(self, *args, **options):
        from wellness.models import PersonalObjective, DailyReport
        from academia.models import Assignment
        from finances.models import Transaction
        from uniem.models import ProjectTask

        today = date.today()
        now   = timezone.now()

        # ── Buscar usuario con Google Calendar ──────────────────────────
        google_user    = _get_calendar_user()
        today_events   = _fetch_calendar_events_for_today(google_user)
        upcoming_events= _fetch_upcoming_calendar_events(google_user, days=30)

        # ── 1. Objetivos pendientes ──────────────────────────────────────
        # Filtrar por usuario si está disponible, si no todos
        obj_filter = {'status__in': ['pendiente', 'en_progreso']}
        if google_user:
            obj_filter['user'] = google_user
        objectives = PersonalObjective.objects.filter(
            **obj_filter
        ).order_by('-priority', 'due_date')

        # ── 2. Entregas académicas próximas (7 días) ─────────────────────
        week_ahead  = now + timedelta(days=7)
        assignments = Assignment.objects.filter(
            due_date__gte=now,
            due_date__lte=week_ahead,
            status='pendiente'
        ).select_related('subject').order_by('due_date')

        # ── 3. Gastos de la semana ────────────────────────────────────────
        week_start    = today - timedelta(days=7)
        week_expenses = Transaction.objects.filter(
            date__gte=week_start,
            transaction_type='gasto'
        ).aggregate(total=Sum('amount'))['total'] or 0

        month_start  = today.replace(day=1)
        cat_expenses = Transaction.objects.filter(
            date__gte=month_start,
            transaction_type='gasto'
        ).values('category__name', 'category__icon').annotate(
            total=Sum('amount')
        ).order_by('-total')[:5]

        # ── 4. Tareas UNIEM ───────────────────────────────────────────────
        uniem_tasks = ProjectTask.objects.filter(
            status__in=['pendiente', 'en_progreso']
        ).select_related('project', 'assigned_to').order_by('-priority')[:5]

        # ── 5. Construir contenido ─────────────────────────────────────────
        body = self._build_email_body(
            today, today_events, upcoming_events,
            objectives, assignments,
            week_expenses, cat_expenses, uniem_tasks
        )

        if options['dry_run']:
            self.stdout.write(self.style.SUCCESS("[DRY RUN] Reporte generado:"))
            import sys
            sys.stdout.buffer.write(body.encode('utf-8', errors='replace'))
            sys.stdout.buffer.write(b'\n')
            cal_status = f"Google Calendar: {'conectado (' + google_user.email + ')' if google_user else 'no conectado'}"
            sys.stdout.buffer.write(f"\n[INFO] {cal_status}\n".encode('utf-8'))
            sys.stdout.buffer.write(f"[INFO] Eventos hoy: {len(today_events)} | Proximos 7 dias: {len(upcoming_events)}\n".encode('utf-8'))
            return

        to_email = options['email'] or getattr(settings, 'WELLNESS_NOTIFICATION_EMAIL', None)
        if not to_email:
            self.stderr.write(self.style.ERROR(
                'No hay email destino. Configura WELLNESS_NOTIFICATION_EMAIL en .env '
                'o usa --email tu@correo.com'
            ))
            return

        subject_line = f"Wellness Hub - Reporte del {today.strftime('%A %d de %B')}"

        send_mail(
            subject=subject_line,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[to_email],
            html_message=self._build_html_email(
                today, today_events, upcoming_events,
                objectives, assignments,
                week_expenses, cat_expenses, uniem_tasks
            ),
            fail_silently=False,
        )

        # Guardar reporte en BD
        DailyReport.objects.update_or_create(
            date=today,
            defaults={
                'pending_objectives':   objectives.count(),
                'completed_objectives': PersonalObjective.objects.filter(
                    status='completado'
                ).count(),
                'total_expenses': week_expenses,
                'email_sent':     True,
            }
        )

        self.stdout.write(self.style.SUCCESS(f"[OK] Reporte enviado a {to_email}"))

    # ─────────────────────────────────────────────────────────────────────────
    # Texto plano
    # ─────────────────────────────────────────────────────────────────────────
    def _build_email_body(self, today, today_events, upcoming_events,
                          objectives, assignments,
                          week_expenses, cat_expenses, uniem_tasks):
        lines = [
            f"Reporte Wellness Hub - {today.strftime('%d/%m/%Y')}",
            "=" * 50,
            "",
        ]

        # Google Calendar - hoy
        lines += [f"CALENDARIO - HOY ({len(today_events)} eventos)", "-" * 30]
        if today_events:
            for e in today_events:
                hora = e['start'].strftime('%H:%M') if e.get('start') else 'Todo el dia'
                lines.append(f"  {hora}  {e['title']}")
        else:
            lines.append("  Sin eventos en Google Calendar hoy.")

        # Próximos 30 días del calendario
        lines += ["", "PROXIMOS 30 DIAS (Google Calendar)", "-" * 30]
        if upcoming_events:
            for e in upcoming_events[:25]:
                start = e.get('start')
                if start:
                    fecha = start.strftime('%d/%m %H:%M') if not e.get('is_all_day') else start.strftime('%d/%m (dia completo)')
                else:
                    fecha = e.get('start_raw', '')
                lines.append(f"  {fecha}  {e['title']}")
        else:
            lines.append("  Sin proximos eventos en el calendario.")

        # Objetivos
        lines += ["", f"OBJETIVOS PENDIENTES ({objectives.count()})", "-" * 30]
        for obj in objectives[:8]:
            due  = f" (vence {obj.due_date.strftime('%d/%m')})" if obj.due_date else ""
            prio = "[ALTA]" if obj.priority == 'alta' else "[med]" if obj.priority == 'media' else "[baja]"
            lines.append(f"  {prio} {obj.title}{due}")
        if not objectives:
            lines.append("  Sin objetivos pendientes.")

        # Entregas
        lines += ["", "PROXIMAS ENTREGAS ACADEMICAS (7 dias)", "-" * 30]
        for a in assignments:
            lines.append(f"  {a.subject.code} - {a.title} -> {a.due_date.strftime('%d/%m %H:%M')}")
        if not assignments:
            lines.append("  Sin entregas proximas.")

        # Finanzas
        lines += ["", "GASTOS SEMANA", "-" * 30, f"  Total: ${week_expenses:,.2f} MXN", ""]
        lines.append("  Top categorias del mes:")
        for c in cat_expenses:
            lines.append(f"    {c['category__icon'] or '?'} {c['category__name'] or 'Otros'}: ${c['total']:,.2f}")

        # UNIEM
        lines += ["", "TAREAS UNIEM ACTIVAS", "-" * 30]
        for t in uniem_tasks:
            prio = "[ALTA]" if t.priority == 'alta' else "[med]"
            lines.append(f"  {prio} [{t.project.name}] {t.title}")
        if not uniem_tasks:
            lines.append("  Sin tareas pendientes.")

        lines += ["", "-" * 50, "Generado automaticamente por Wellness Hub"]
        return "\n".join(lines)

    # ─────────────────────────────────────────────────────────────────────────
    # HTML
    # ─────────────────────────────────────────────────────────────────────────
    def _build_html_email(self, today, today_events, upcoming_events,
                          objectives, assignments,
                          week_expenses, cat_expenses, uniem_tasks):
        def section(emoji, title, color, content):
            return f"""
            <div style="margin:20px 0;background:#0f1526;border-radius:12px;border:1px solid rgba(255,255,255,0.08);overflow:hidden;">
              <div style="padding:14px 20px;border-bottom:1px solid rgba(255,255,255,0.06);">
                <span style="font-size:1.1rem;">{emoji}</span>
                <strong style="color:{color};font-size:0.9rem;margin-left:8px;">{title}</strong>
              </div>
              <div style="padding:16px 20px;">{content}</div>
            </div>"""

        def event_row(hora, title, url='', color='#4f8ef7'):
            link_start = f'<a href="{url}" style="color:#e2e8f0;text-decoration:none;">' if url else ''
            link_end   = '</a>' if url else ''
            return f"""<div style="display:flex;gap:10px;padding:7px 0;border-bottom:1px solid rgba(255,255,255,0.04);">
              <span style="color:{color};font-size:0.75rem;font-weight:700;min-width:44px;padding-top:2px;">{hora}</span>
              {link_start}<span style="color:#e2e8f0;font-size:0.875rem;">{title}</span>{link_end}
            </div>"""

        # ── Google Calendar hoy ──
        cal_html = ""
        if today_events:
            for e in today_events:
                hora = e['start'].strftime('%H:%M') if e.get('start') else 'Día'
                cal_html += event_row(hora, e['title'], e.get('url', ''), '#4f8ef7')
        else:
            cal_html = "<p style='color:#64748b;margin:0;'>Sin eventos en Google Calendar hoy — ¡día libre!</p>"

        # ── Próximos 30 días ──
        upcoming_html = ""
        if upcoming_events:
            for e in upcoming_events[:25]:
                start = e.get('start')
                if start:
                    if e.get('is_all_day'):
                        fecha = start.strftime('%d/%m todo el día')
                    else:
                        fecha = start.strftime('%d/%m %H:%M')
                else:
                    fecha = e.get('start_raw', '')
                upcoming_html += event_row(fecha, e['title'], e.get('url', ''), '#a78bfa')
        else:
            upcoming_html = "<p style='color:#64748b;margin:0;'>Sin próximos eventos en el calendario.</p>"

        # ── Objetivos ──
        obj_html = ""
        for obj in objectives[:8]:
            dot = '#f87171' if obj.priority == 'alta' else '#fbbf24' if obj.priority == 'media' else '#00d4aa'
            due = f"<span style='color:#64748b;font-size:0.78rem;'> · {obj.due_date.strftime('%d/%m')}</span>" if obj.due_date else ""
            obj_html += f"""<div style="display:flex;align-items:center;gap:8px;padding:6px 0;border-bottom:1px solid rgba(255,255,255,0.04);">
              <div style="width:8px;height:8px;border-radius:50%;background:{dot};flex-shrink:0;"></div>
              <span style="color:#e2e8f0;font-size:0.875rem;">{obj.title}</span>{due}
            </div>"""
        if not obj_html:
            obj_html = "<p style='color:#00d4aa;margin:0;'>¡Sin objetivos pendientes! ✓</p>"

        # ── Entregas ──
        assign_html = ""
        for a in assignments:
            assign_html += f"""<div style="padding:6px 0;border-bottom:1px solid rgba(255,255,255,0.04);">
              <span style="color:#e2e8f0;font-size:0.875rem;"><strong>{a.subject.code}</strong> — {a.title}</span>
              <span style="color:#fbbf24;font-size:0.78rem;margin-left:8px;">{a.due_date.strftime('%d/%m %H:%M')}</span>
            </div>"""
        if not assign_html:
            assign_html = "<p style='color:#00d4aa;margin:0;'>✓ Sin entregas próximas.</p>"

        # ── Finanzas ──
        finance_html = f"<div style='font-size:1.5rem;font-weight:700;color:#f87171;margin-bottom:4px;'>${week_expenses:,.2f} <span style='font-size:0.9rem;color:#94a3b8;'>MXN</span></div><div style='color:#64748b;font-size:0.78rem;margin-bottom:10px;'>Semana actual</div>"
        for c in cat_expenses:
            finance_html += f"<div style='display:flex;justify-content:space-between;padding:4px 0;border-bottom:1px solid rgba(255,255,255,0.04);'><span style='color:#94a3b8;font-size:0.8rem;'>{c['category__icon'] or '?'} {c['category__name'] or 'Otros'}</span><span style='color:#e2e8f0;font-size:0.8rem;font-weight:600;'>${c['total']:,.2f}</span></div>"

        # ── UNIEM ──
        uniem_html = ""
        for t in uniem_tasks:
            dot = '#f87171' if t.priority == 'alta' else '#fbbf24'
            uniem_html += f"<div style='display:flex;align-items:center;gap:8px;padding:6px 0;border-bottom:1px solid rgba(255,255,255,0.04);'><div style='width:8px;height:8px;border-radius:50%;background:{dot};'></div><span style='color:#94a3b8;font-size:0.75rem;'>[{t.project.name}]</span><span style='color:#e2e8f0;font-size:0.875rem;'>{t.title}</span></div>"
        if not uniem_html:
            uniem_html = "<p style='color:#00d4aa;margin:0;'>✓ Sin tareas activas.</p>"

        day_greeting = today.strftime('%A %d de %B de %Y').capitalize()

        return f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8">
<style>
  body {{ margin:0;padding:0;background:#0a0e1a;font-family:Arial,sans-serif; }}
  a:hover {{ text-decoration:underline; }}
</style>
</head>
<body>
<div style="max-width:600px;margin:0 auto;padding:24px 16px;background:#0a0e1a;">

  <!-- Header -->
  <div style="text-align:center;margin-bottom:24px;padding:24px;background:linear-gradient(135deg,rgba(0,212,170,0.1),rgba(79,142,247,0.1));border-radius:16px;border:1px solid rgba(0,212,170,0.2);">
    <div style="background:linear-gradient(135deg,#00d4aa,#4f8ef7);width:52px;height:52px;border-radius:12px;display:inline-flex;align-items:center;justify-content:center;font-size:1.5rem;margin-bottom:12px;">🌿</div>
    <h1 style="color:#f1f5f9;font-size:1.3rem;font-weight:700;margin:0 0 4px;">Reporte Diario</h1>
    <p style="color:#64748b;font-size:0.85rem;margin:0;">{day_greeting}</p>
  </div>

  {section('📅', f'Hoy en tu Google Calendar ({len(today_events)} eventos)', '#4f8ef7', cal_html)}
  {section('🗓️', f'Próximos 30 días', '#a78bfa', upcoming_html)}
  {section('🎯', f'Objetivos Pendientes ({objectives.count()})', '#00d4aa', obj_html)}
  {section('🎓', f'Próximas Entregas Académicas', '#4f8ef7', assign_html)}
  {section('💰', 'Gastos — Últimos 7 días', '#f87171', finance_html)}
  {section('🏛️', 'Tareas UNIEM Activas', '#a78bfa', uniem_html)}

  <p style="text-align:center;color:#1e293b;font-size:0.75rem;margin-top:24px;">
    Generado automáticamente por Wellness Hub · {today.strftime('%d/%m/%Y')}
  </p>
</div>
</body></html>"""
