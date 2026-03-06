from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils.translation import gettext_lazy as _
from django.core.validators import FileExtensionValidator
import os

class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError(_('Email обязателен'))
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.pop('username', None)
        extra_fields['is_staff'] = True
        extra_fields['is_superuser'] = True
        extra_fields['role'] = 'admin'
        return self.create_user(email, password, **extra_fields)

class CustomUser(AbstractUser):
    ROLE_CHOICES = (
        ('user', 'Пользователь'), 
        ('staff', 'Сотрудник'), 
        ('admin', 'Администратор')
    )
    username = None
    email = models.EmailField(_('email address'), unique=True)
    phone = models.CharField(max_length=20, blank=True, verbose_name='Телефон')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='user', verbose_name='Роль')
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []
    
    objects = CustomUserManager()
    
    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
        ordering = ['-date_joined']
    
    def __str__(self):
        return self.email

class Equipment(models.Model):
    STATUS_CHOICES = (
        ('active', 'В работе'), 
        ('repair', 'В ремонте'), 
        ('broken', 'Списано')
    )
    owner = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='equipment', verbose_name="Владелец")
    name = models.CharField("Название", max_length=100)
    inventory_number = models.CharField("Инвентарный номер", max_length=50, unique=True)
    status = models.CharField("Статус", max_length=20, choices=STATUS_CHOICES, default='active')
    location = models.CharField("Местоположение", max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Оборудование"
        verbose_name_plural = "Оборудование"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} ({self.owner.email})"

class Service(models.Model):
    name = models.CharField(max_length=200, verbose_name="Название услуги")
    description = models.TextField(verbose_name="Описание", blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена")
    duration = models.CharField(max_length=100, verbose_name="Срок выполнения", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Услуга"
        verbose_name_plural = "Услуги"
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} - {self.price} руб."

class RepairRequest(models.Model):
    STATUS_CHOICES = (
        ('new', 'Новая'), ('in_progress', 'В работе'), 
        ('waiting_parts', 'Ожидание запчастей'), ('completed', 'Выполнена'), 
        ('cancelled', 'Отменена'))
    PRIORITY_CHOICES = (
        ('low', 'Низкий'), ('medium', 'Средний'), 
        ('high', 'Высокий'), ('urgent', 'Срочно'))
    
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='repair_requests', verbose_name="Пользователь")
    equipment = models.ForeignKey(Equipment, on_delete=models.CASCADE, related_name='repair_requests', verbose_name="Оборудование", null=True, blank=True)
    equipment_description = models.CharField(max_length=300, verbose_name="Описание оборудования", blank=True)
    problem_description = models.TextField(verbose_name="Описание проблемы")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new', verbose_name="Статус")
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium', verbose_name="Приоритет")
    assigned_to = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, related_name='assigned_requests', null=True, blank=True, limit_choices_to={'role': 'staff'}, verbose_name="Назначенный сотрудник")
    service = models.ForeignKey(Service, on_delete=models.SET_NULL, null=True, blank=True, related_name='requests', verbose_name="Услуга")
    estimated_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Примерная стоимость")
    actual_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Фактическая стоимость")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        verbose_name = "Заявка на ремонт"
        verbose_name_plural = "Заявки на ремонт"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Заявка #{self.id} - {self.user.email}"

class RequestAttachment(models.Model):
    request = models.ForeignKey(RepairRequest, on_delete=models.CASCADE, related_name='attachments')
    file = models.FileField(
        upload_to='request_attachments/%Y/%m/%d/',
        validators=[FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'gif', 'mp4', 'avi', 'mov', 'pdf'])],
        verbose_name="Файл",
        blank=True,
        null=True
    )
    description = models.CharField(max_length=200, blank=True, verbose_name="Описание")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Вложение"
        verbose_name_plural = "Вложения"
    
    def __str__(self):
        return f"Attachment for request #{self.request.id}"

class Review(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='reviews', verbose_name="Пользователь")
    request = models.ForeignKey(RepairRequest, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviews', verbose_name="Заявка")
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)], verbose_name="Оценка")
    comment = models.TextField(verbose_name="Комментарий")
    created_at = models.DateTimeField(auto_now_add=True)
    is_approved = models.BooleanField(default=False, verbose_name="Одобрено")
    
    class Meta:
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Отзыв от {self.user.email} - {self.rating}★"