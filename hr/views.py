import json
from datetime import date, datetime

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.utils import timezone

from accounts.decorators import role_required
from accounts.models import UserProfile, UserRole
from finance.models import Expense

from .models import Department, Attendance, LeaveRequest, Payroll
from .forms import DepartmentForm, EmployeeProfileForm, AttendanceForm, LeaveRequestForm, PayrollForm
from .utils import get_active_leave, close_stale_attendance, WORK_START_TIME, format_late_duration


# ---------- DASHBOARD ----------

@role_required('admin', 'manager')
def hr_dashboard(request):
    today = date.today()

    total_employees = UserProfile.objects.filter(is_active_staff=True).count()
    inactive_employees = UserProfile.objects.filter(is_active_staff=False).count()

    dept_qs = Department.objects.annotate(
        count=Count('employees', filter=Q(employees__is_active_staff=True))
    ).filter(count__gt=0)
    dept_labels = [d.name for d in dept_qs]
    dept_values = [d.count for d in dept_qs]

    role_qs = UserRole.objects.values('role').annotate(count=Count('id'))
    role_display = dict(UserRole.ROLE_CHOICES)
    role_labels = [role_display.get(r['role'], r['role']) for r in role_qs]
    role_values = [r['count'] for r in role_qs]

    attendance_today = Attendance.objects.filter(date=today)
    attendance_present = attendance_today.filter(status='present').count()
    attendance_absent = attendance_today.filter(status='absent').count()
    attendance_late = attendance_today.filter(status='late').count()

    attendance_leave = LeaveRequest.objects.filter(
        status='approved', start_date__lte=today, end_date__gte=today
    ).count()

    pending_leaves = LeaveRequest.objects.filter(status='pending').count()
    recent_leave_requests = LeaveRequest.objects.select_related('user').order_by('-applied_on')[:5]

    pending_payroll = Payroll.objects.filter(paid=False).count()

    context = {
        'total_employees': total_employees,
        'inactive_employees': inactive_employees,
        'pending_leaves': pending_leaves,
        'pending_payroll': pending_payroll,
        'attendance_present': attendance_present,
        'attendance_absent': attendance_absent,
        'attendance_late': attendance_late,
        'attendance_leave': attendance_leave,
        'recent_leave_requests': recent_leave_requests,
        'dept_labels': json.dumps(dept_labels),
        'dept_values': json.dumps(dept_values),
        'role_labels': json.dumps(role_labels),
        'role_values': json.dumps(role_values),
        'today': today,
    }
    return render(request, 'hr/hr_dashboard.html', context)


# ---------- EMPLOYEES ----------

@role_required('admin', 'manager')
def employee_list(request):
    employees = UserProfile.objects.select_related('user', 'department').order_by('user__first_name', 'user__username')
    paginator = Paginator(employees, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'hr/employee_list.html', {'page_obj': page_obj})


@role_required('admin', 'manager')
def employee_edit(request, pk):
    profile = get_object_or_404(UserProfile, pk=pk)
    if request.method == 'POST':
        form = EmployeeProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, f"{profile.user.username}'s employee record updated.")
            return redirect('hr_employee_list')
    else:
        form = EmployeeProfileForm(instance=profile)
    return render(request, 'hr/employee_form.html', {'form': form, 'profile': profile})


@role_required('admin', 'manager')
def employee_toggle_active(request, pk):
    profile = get_object_or_404(UserProfile, pk=pk)
    if request.method == 'POST':
        profile.is_active_staff = not profile.is_active_staff
        profile.save()
        status = "activated" if profile.is_active_staff else "deactivated"
        messages.success(request, f"{profile.user.username} has been {status}.")
    return redirect('hr_employee_list')


# ---------- DEPARTMENTS ----------

@role_required('admin', 'manager')
def department_list(request):
    departments = Department.objects.all()
    return render(request, 'hr/department_list.html', {'departments': departments})


@role_required('admin', 'manager')
def department_create(request):
    if request.method == 'POST':
        form = DepartmentForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Department created successfully.")
            return redirect('hr_department_list')
    else:
        form = DepartmentForm()
    return render(request, 'hr/department_form.html', {'form': form})


@role_required('admin', 'manager')
def department_edit(request, pk):
    department = get_object_or_404(Department, pk=pk)
    if request.method == 'POST':
        form = DepartmentForm(request.POST, instance=department)
        if form.is_valid():
            form.save()
            messages.success(request, "Department updated successfully.")
            return redirect('hr_department_list')
    else:
        form = DepartmentForm(instance=department)
    return render(request, 'hr/department_form.html', {'form': form, 'editing': True, 'department': department})


@role_required('admin', 'manager')
def department_toggle_active(request, pk):
    department = get_object_or_404(Department, pk=pk)
    if request.method == 'POST':
        department.is_active = not department.is_active
        department.save()
        status = "activated" if department.is_active else "deactivated"
        messages.success(request, f"Department {department.name} has been {status}.")
    return redirect('hr_department_list')


# ---------- ATTENDANCE ----------

@role_required('admin', 'manager')
def attendance_list(request):
    selected_date = request.GET.get('date', str(date.today()))
    records = Attendance.objects.select_related('user').filter(date=selected_date)
    return render(request, 'hr/attendance_list.html', {'records': records, 'selected_date': selected_date})


@role_required('admin', 'manager')
def attendance_edit(request, pk):
    record = get_object_or_404(Attendance, pk=pk)
    if request.method == 'POST':
        form = AttendanceForm(request.POST, instance=record)
        if form.is_valid():
            form.save()
            messages.success(request, "Attendance record updated.")
            return redirect('hr_attendance_list')
    else:
        form = AttendanceForm(instance=record)
    return render(request, 'hr/attendance_form.html', {'form': form, 'editing': True})


@login_required
def attendance_sign_in(request):
    if request.method == 'POST':
        today = date.today()
        close_stale_attendance(user=request.user)

        active_leave = get_active_leave(request.user, today)
        if active_leave:
            messages.error(
                request,
                f"You are on approved leave until {active_leave.end_date}. "
                "Attendance sign-in is disabled until then."
            )
            return redirect('dashboard')

        record, created = Attendance.objects.get_or_create(
            user=request.user,
            date=today,
        )

        if record.check_in:
            messages.info(request, "You've already signed in today.")
            return redirect('dashboard')

        now_time = timezone.localtime().time()
        record.check_in = now_time
        record.recorded_by = request.user

        if now_time > WORK_START_TIME:
            late_minutes = (
                datetime.combine(today, now_time) - datetime.combine(today, WORK_START_TIME)
            ).seconds // 60
            record.status = 'late'
            record.notes = f"Late by {format_late_duration(late_minutes)}"
        else:
            record.status = 'present'

        record.save()
        messages.success(request, "Signed in successfully.")
    return redirect('dashboard')


@login_required
def attendance_sign_out(request):
    if request.method == 'POST':
        today = date.today()
        try:
            record = Attendance.objects.get(user=request.user, date=today)
        except Attendance.DoesNotExist:
            messages.error(request, "You need to sign in first before signing out.")
            return redirect('dashboard')

        if not record.check_in:
            messages.error(request, "You need to sign in first before signing out.")
        elif record.check_out:
            messages.info(request, "You've already signed out today.")
        else:
            record.check_out = timezone.localtime().time()
            record.save()
            messages.success(request, "Signed out successfully. Have a great day!")
    return redirect('dashboard')


# ---------- LEAVE REQUESTS ----------

@role_required('admin', 'manager')
def leave_request_list(request):
    requests_qs = LeaveRequest.objects.select_related('user').order_by('-applied_on')
    paginator = Paginator(requests_qs, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'hr/leave_request_list.html', {'page_obj': page_obj})


@role_required('admin', 'manager')
def leave_request_create(request):
    if request.method == 'POST':
        form = LeaveRequestForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Leave request logged successfully.")
            return redirect('hr_leave_request_list')
    else:
        form = LeaveRequestForm()
    return render(request, 'hr/leave_request_form.html', {'form': form})


@role_required('admin', 'manager')
def leave_request_approve(request, pk):
    leave = get_object_or_404(LeaveRequest, pk=pk)
    if request.method == 'POST':
        leave.status = 'approved'
        leave.approved_by = request.user
        leave.decided_on = timezone.now()
        leave.save()
        messages.success(request, f"Leave request for {leave.user.username} approved.")
    return redirect('hr_leave_request_list')


@role_required('admin', 'manager')
def leave_request_reject(request, pk):
    leave = get_object_or_404(LeaveRequest, pk=pk)
    if request.method == 'POST':
        leave.status = 'rejected'
        leave.approved_by = request.user
        leave.decided_on = timezone.now()
        leave.save()
        messages.success(request, f"Leave request for {leave.user.username} rejected.")
    return redirect('hr_leave_request_list')


# ---------- PAYROLL ----------

@role_required('admin', 'manager')
def payroll_list(request):
    records = Payroll.objects.select_related('user').order_by('-year', '-month')
    paginator = Paginator(records, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'hr/payroll_list.html', {'page_obj': page_obj})


@role_required('admin', 'manager')
def payroll_create(request):
    if request.method == 'POST':
        form = PayrollForm(request.POST)
        if form.is_valid():
            payroll = form.save(commit=False)
            payroll.generated_by = request.user
            payroll.save()
            messages.success(request, f"Payroll generated for {payroll.user.username} - {payroll.get_month_display()} {payroll.year}.")
            return redirect('hr_payroll_list')
    else:
        form = PayrollForm()
    return render(request, 'hr/payroll_form.html', {'form': form})


@role_required('admin', 'manager')
def payroll_mark_paid(request, pk):
    payroll = get_object_or_404(Payroll, pk=pk)
    if request.method == 'POST' and not payroll.paid:
        payroll.paid = True
        payroll.paid_on = timezone.now()
        payroll.save()

        Expense.objects.create(
            category='wages',
            description=f"Salary - {payroll.user.get_full_name() or payroll.user.username} - {payroll.get_month_display()} {payroll.year}",
            amount=payroll.net_pay,
            expense_date=date.today(),
            recorded_by=request.user,
            notes=f"Auto-generated from Payroll #{payroll.id}",
        )
        messages.success(request, "Payroll marked as paid and recorded in Finance Expenses.")
    return redirect('hr_payroll_list')
