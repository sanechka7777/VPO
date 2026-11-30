"""Отклики на вакансии: модель, серверная форма и обработчик без JavaScript."""
from django import forms
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db import models
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods


class VacancyApplication(models.Model):
    """Отклик, доступный для последующей проверки в административной панели."""
    vacancy = models.ForeignKey(
        'core.Vacancy',
        on_delete=models.CASCADE,
        related_name='applications',
    )
    user = models.ForeignKey(
        get_user_model(),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    full_name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=40, blank=True)
    cover_letter = models.TextField(max_length=2000)
    consent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'core'
        ordering = ['-created_at']
        verbose_name = 'Отклик на вакансию'
        verbose_name_plural = 'Отклики на вакансии'

    def __str__(self):
        return f'{self.full_name} — {self.vacancy.title}'


class VacancyApplicationForm(forms.ModelForm):
    consent = forms.BooleanField(
        required=True,
        label='Согласен(на) на обработку данных для рассмотрения отклика',
    )

    class Meta:
        model = VacancyApplication
        fields = ('full_name', 'email', 'phone', 'cover_letter', 'consent')
        labels = {
            'full_name': 'ФИО',
            'email': 'Электронная почта',
            'phone': 'Телефон (необязательно)',
            'cover_letter': 'Кратко о себе',
        }
        widgets = {
            'full_name': forms.TextInput(attrs={'autocomplete': 'name'}),
            'email': forms.EmailInput(attrs={'autocomplete': 'email'}),
            'phone': forms.TextInput(attrs={'autocomplete': 'tel'}),
            'cover_letter': forms.Textarea(attrs={'rows': 5}),
        }


@require_http_methods(['GET', 'POST'])
def apply_to_vacancy(request, pk):
    """Отображает форму и сохраняет валидный POST в базе данных."""
    from core.models import Vacancy

    vacancy = get_object_or_404(Vacancy, pk=pk, is_active=True)
    initial = {}
    if request.user.is_authenticated:
        initial = {
            'full_name': request.user.get_full_name() or request.user.username,
            'email': request.user.email,
        }
    form = VacancyApplicationForm(request.POST or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        application = form.save(commit=False)
        application.vacancy = vacancy
        if request.user.is_authenticated:
            application.user = request.user
        application.save()
        messages.success(request, 'Ваш отклик сохранён и ожидает рассмотрения.')
        return redirect('vacancies')
    return render(request, 'core/vacancy_apply.html', {
        'vacancy': vacancy,
        'form': form,
    })