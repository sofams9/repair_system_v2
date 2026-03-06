from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Avg
from .models import Equipment, RepairRequest, Service, Review, CustomUser
from .forms import EquipmentForm, RepairRequestForm, CustomUserCreationForm, CustomAuthenticationForm, AttachmentForm 

def landing(request):
    services = Service.objects.filter()[:3]
    reviews = Review.objects.filter(is_approved=True)[:3]
    return render(request, 'tracker/landing.html', {'services': services, 'reviews': reviews})

@login_required
def equipment_list(request):
    equipment = Equipment.objects.filter(owner=request.user)
    return render(request, 'tracker/equipment_list.html', {'equipment_list': equipment})

@login_required
def equipment_create(request):
    if request.method == 'POST':
        form = EquipmentForm(request.POST)
        if form.is_valid():
            eq = form.save(commit=False)
            eq.owner = request.user
            eq.save()
            messages.success(request, 'Оборудование добавлено!')
            return redirect('equipment_list')
    else:
        form = EquipmentForm()
    return render(request, 'tracker/form.html', {'form': form, 'title': 'Добавить оборудование'})

@login_required
def request_list(request):
    if request.user.role == 'admin':
        requests = RepairRequest.objects.all()
    else:
        requests = RepairRequest.objects.filter(user=request.user)
    
    return render(request, 'tracker/request_list.html', {'request_list': requests})

@login_required
def request_create(request):
    if request.method == 'POST':
        request_form = RepairRequestForm(request.POST)
        attachment_form = AttachmentForm(request.POST, request.FILES)
        
        if request_form.is_valid():
            req = request_form.save(commit=False)
            req.user = request.user
            req.save()
            
            if request.FILES.get('file'):
                attachment = attachment_form.save(commit=False)
                attachment.request = req
                attachment.save()
            
            messages.success(request, 'Заявка создана!')
            return redirect('request_list')
    else:
        request_form = RepairRequestForm()
        attachment_form = AttachmentForm()
    
    return render(request, 'tracker/request_form.html', {
        'request_form': request_form,
        'attachment_form': attachment_form,
        'title': 'Создать заявку'
    })

def services(request):
    services = Service.objects.all()
    return render(request, 'tracker/services.html', {'services': services})

def reviews(request):
    reviews_list = Review.objects.filter(is_approved=True).order_by('-created_at')
    
    average_rating = reviews_list.aggregate(Avg('rating'))['rating__avg'] or 0
    total_reviews = reviews_list.count()
    
    user_has_review = False
    if request.user.is_authenticated:
        user_has_review = reviews_list.filter(user=request.user).exists()

    if request.method == 'POST' and request.user.is_authenticated:
        rating = request.POST.get('rating')
        comment = request.POST.get('comment')
        
        if rating and comment:
            Review.objects.create(
                user=request.user,
                rating=rating,
                comment=comment,
                is_approved=True 
            )
            messages.success(request, 'Отзыв успешно добавлен!')
            return redirect('reviews')
    
    return render(request, 'tracker/reviews.html', {
        'reviews': reviews_list,
        'average_rating': average_rating,
        'total_reviews': total_reviews,
        'user_has_review': user_has_review
    })

def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Регистрация успешна!')
            return redirect('landing')
    else:
        form = CustomUserCreationForm()
    return render(request, 'tracker/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = CustomAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, 'Вход выполнен!')
            return redirect('landing')
    else:
        form = CustomAuthenticationForm()
    return render(request, 'tracker/login.html', {'form': form})

@login_required
def logout_view(request):
    logout(request)
    messages.success(request, 'Вы вышли из системы')
    return redirect('landing')

@login_required
def dashboard(request):
    context = {}
    
    if request.user.role == 'admin':
        context['total_requests'] = RepairRequest.objects.count()
        context['new_requests'] = RepairRequest.objects.filter(status='new').count()
        context['in_progress'] = RepairRequest.objects.filter(status='in_progress').count()
        context['completed'] = RepairRequest.objects.filter(status='completed').count()
        context['recent_requests'] = RepairRequest.objects.all().order_by('-created_at')[:5]
        
    elif request.user.role == 'staff':
        context['assigned_requests'] = RepairRequest.objects.filter(assigned_to=request.user)[:5]
        
    else:
        context['user_requests'] = RepairRequest.objects.filter(user=request.user)[:5]
    
    return render(request, 'tracker/dashboard.html', context)

@login_required
def profile(request):
    if request.method == 'POST':
        pass
    return render(request, 'tracker/profile.html')

@login_required
def request_detail(request, pk):
    req = get_object_or_404(RepairRequest, pk=pk)

    if request.user.role == 'admin':
        pass
    elif request.user.role == 'staff':
        if req.assigned_to_id != request.user.id:
            messages.error(request, 'У вас нет доступа к этой заявке')
            return redirect('dashboard')
    else:
        if req.user_id != request.user.id:
            messages.error(request, 'У вас нет доступа к этой заявке')
            return redirect('dashboard')
    
    staff_members = CustomUser.objects.filter(role='staff', is_active=True)
    
    return render(request, 'tracker/request_detail.html', {
        'request': req,
        'staff_members': staff_members if request.user.role == 'admin' else [],
        'statuses': RepairRequest.STATUS_CHOICES if request.user.role == 'admin' else [],
    })

@login_required
def request_update(request, pk):
    req = get_object_or_404(RepairRequest, pk=pk, user=request.user)
    if request.method == 'POST':
        form = RepairRequestForm(request.POST, instance=req)
        if form.is_valid():
            form.save()
            messages.success(request, 'Заявка обновлена!')
            return redirect('request_list')
    else:
        form = RepairRequestForm(instance=req)
    return render(request, 'tracker/request_form.html', {
        'form': form,
        'title': 'Редактировать заявку',
        'request_form': form,
        'attachment_form': None
    })


@login_required
def request_assign(request, pk):
    if request.user.role != 'admin':
        messages.error(request, 'Доступ запрещён')
        return redirect('landing')
    
    req = get_object_or_404(RepairRequest, pk=pk)
    
    if request.method == 'POST':
        staff_id = request.POST.get('assigned_to')
        if staff_id:
            staff = get_object_or_404(CustomUser, id=staff_id, role='staff')
            req.assigned_to = staff
            req.assigned_at = timezone.now()
            req.status = 'in_progress'
            req.save()
            messages.success(request, f'Сотрудник {staff.email} назначен!')
        return redirect('request_detail', pk=pk)
    
    return redirect('request_detail', pk=pk)

@login_required
def request_update_status(request, pk):
    if request.user.role != 'admin':
        messages.error(request, 'Доступ запрещён')
        return redirect('landing')
    
    req = get_object_or_404(RepairRequest, pk=pk)
    
    if request.method == 'POST':
        status = request.POST.get('status')
        if status:
            req.status = status
            req.save()
            messages.success(request, 'Статус изменён!')
        return redirect('request_detail', pk=pk)
    
    return redirect('request_detail', pk=pk)

@login_required
def request_complete(request, pk):
    req = get_object_or_404(RepairRequest, pk=pk)

    if request.user != req.assigned_to and request.user.role != 'admin':
        messages.error(request, 'Доступ запрещён')
        return redirect('landing')
    
    if request.method == 'POST':
        req.status = 'completed'
        req.save()
        messages.success(request, 'Заявка завершена!')
        return redirect('request_detail', pk=pk)
    
    return redirect('request_detail', pk=pk)