from django.db import models
from django.contrib.auth.models import User


class PersonalObjective(models.Model):
    """Objetivo personal con seguimiento de estado."""
    PRIORITY_CHOICES = [
        ('alta', '🔴 Alta'),
        ('media', '🟡 Media'),
        ('baja', '🟢 Baja'),
    ]
    STATUS_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('en_progreso', 'En Progreso'),
        ('completado', 'Completado'),
        ('cancelado', 'Cancelado'),
    ]
    CATEGORY_CHOICES = [
        ('personal', 'Personal'),
        ('academia', 'Academia'),
        ('uniem', 'UNIEM'),
        ('salud', 'Salud'),
        ('finanzas', 'Finanzas'),
        ('otro', 'Otro'),
    ]

    title = models.CharField(max_length=200, verbose_name='Objetivo')
    description = models.TextField(blank=True, verbose_name='Descripción')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='personal')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='media')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='pendiente')
    due_date = models.DateField(null=True, blank=True, verbose_name='Fecha límite')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='objectives')

    class Meta:
        ordering = ['due_date', '-priority']
        verbose_name = 'Objetivo Personal'
        verbose_name_plural = 'Objetivos Personales'

    def __str__(self):
        return f"{self.title} [{self.get_status_display()}]"


class DailyReport(models.Model):
    """Reporte diario generado automáticamente."""
    date = models.DateField(unique=True, verbose_name='Fecha')
    pending_objectives = models.IntegerField(default=0)
    completed_objectives = models.IntegerField(default=0)
    total_expenses = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    expense_summary = models.JSONField(default=dict, blank=True)
    calendar_events = models.JSONField(default=list, blank=True)
    generated_at = models.DateTimeField(auto_now=True)
    email_sent = models.BooleanField(default=False)

    class Meta:
        ordering = ['-date']
        verbose_name = 'Reporte Diario'
        verbose_name_plural = 'Reportes Diarios'

    def __str__(self):
        return f"Reporte {self.date}"
