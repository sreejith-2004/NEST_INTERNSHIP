# Import necessary libraries
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.models import User
from django.utils import timezone
import datetime

from .models import Expense, MonthlyBudget


# ─── Helper ───────────────────────────────────────────────────────────────────
MONTH_NAMES = [
    '', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
    'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'
]


def _build_chart_data(user):
    """Return labels, budget amounts and expense totals for the last 6 months."""
    today = datetime.date.today()
    labels, budgets, expenses = [], [], []

    for i in range(5, -1, -1):
        # Work backwards: 5 months ago → current month
        month = (today.month - i - 1) % 12 + 1
        year  = today.year + ((today.month - i - 1) // 12)

        label = f"{MONTH_NAMES[month]} {year}"
        labels.append(label)

        # Budget for that month
        budget_obj = MonthlyBudget.objects.filter(
            user=user, month=month, year=year
        ).first()
        budgets.append(budget_obj.amount if budget_obj else 0)

        # Total expenses for that month
        month_expenses = Expense.objects.filter(
            user=user, month=month, year=year
        )
        expenses.append(sum(e.price for e in month_expenses))

    return labels, budgets, expenses


# ─── Expenses page ────────────────────────────────────────────────────────────
@login_required(login_url='/login/')
def expenses(request):

    today = datetime.date.today()

    if request.method == 'POST':

        data      = request.POST
        salary    = int(data.get('salary', 0))
        name      = data.get('name')
        price     = int(data.get('price', 0))
        date_str  = data.get('date')

        # Parse the submitted date; fall back to today if missing/invalid
        try:
            expense_date = datetime.date.fromisoformat(date_str) if date_str else today
        except ValueError:
            expense_date = today

        Expense.objects.create(
            user=request.user,
            salary=salary,
            name=name,
            price=price,
            date=expense_date,
            month=expense_date.month,
            year=expense_date.year,
        )

        return redirect('/')

    # Show only the logged-in user's expenses
    queryset = Expense.objects.filter(user=request.user)

    if request.GET.get('search'):
        queryset = queryset.filter(
            name__icontains=request.GET.get('search')
        )

    total_sum = sum(expense.price for expense in queryset)

    # Current month budget (for summary display)
    current_budget = MonthlyBudget.objects.filter(
        user=request.user,
        month=today.month,
        year=today.year,
    ).first()
    current_budget_amount = current_budget.amount if current_budget else 0
    remaining = current_budget_amount - total_sum

    # ── Build last-12-months data for the budget month selector ──
    budget_month_choices = []   # [{value, label}, ...]
    budget_month_data    = {}   # {"YYYY-MM": {label, budget, spent}}

    for i in range(11, -1, -1):
        m = (today.month - i - 1) % 12 + 1
        y = today.year + ((today.month - i - 1) // 12)
        key   = f"{y}-{m:02d}"
        label = f"{MONTH_NAMES[m]} {y}"
        budget_obj    = MonthlyBudget.objects.filter(user=request.user, month=m, year=y).first()
        budget_amount = budget_obj.amount if budget_obj else 0
        month_spent   = sum(
            e.price for e in Expense.objects.filter(user=request.user, month=m, year=y)
        )
        budget_month_choices.append({'value': key, 'label': label})
        budget_month_data[key] = {'label': label, 'budget': budget_amount, 'spent': month_spent}

    # Default selected month = current month
    selected_budget_key = f"{today.year}-{today.month:02d}"
    sel_data            = budget_month_data.get(selected_budget_key, {})
    selected_budget     = sel_data.get('budget', 0)
    selected_spent      = sel_data.get('spent', 0)

    # Chart data (last 6 months)
    chart_labels, chart_budgets, chart_expenses = _build_chart_data(request.user)

    context = {
        'expenses': queryset,
        'total_sum': total_sum,
        'current_budget': current_budget_amount,
        'remaining': remaining,
        'chart_labels': chart_labels,
        'chart_budgets': chart_budgets,
        'chart_expenses': chart_expenses,
        'current_month': MONTH_NAMES[today.month],
        'current_year': today.year,
        # budget month selector
        'budget_month_choices': budget_month_choices,
        'budget_month_data':    budget_month_data,
        'selected_budget_key':  selected_budget_key,
        'selected_budget':      selected_budget,
        'selected_spent':       selected_spent,
    }

    return render(request, 'expenses.html', context)


# ─── Set / update monthly budget ──────────────────────────────────────────────
@login_required(login_url='/login/')
def set_budget(request):

    if request.method == 'POST':

        today       = datetime.date.today()
        amount      = int(request.POST.get('budget_amount', 0))
        month_key   = request.POST.get('budget_month', '')   # "YYYY-MM"

        # Parse selected month/year; fall back to current month
        try:
            year, month = int(month_key[:4]), int(month_key[5:7])
            if not (1 <= month <= 12):
                raise ValueError
        except (ValueError, IndexError):
            year, month = today.year, today.month

        MonthlyBudget.objects.update_or_create(
            user=request.user,
            month=month,
            year=year,
            defaults={'amount': amount},
        )

        month_label = f"{MONTH_NAMES[month]} {year}"
        messages.success(request, f"Budget set to ₹{amount} for {month_label}.")

    return redirect('/')


# ─── Update Expense ───────────────────────────────────────────────────────────
@login_required(login_url='/login/')
def update_expense(request, id):

    queryset = get_object_or_404(Expense, id=id, user=request.user)

    if request.method == 'POST':
        data = request.POST
        queryset.name   = data.get('name')
        queryset.price  = int(data.get('price', 0))
        queryset.salary = int(data.get('salary', 0))
        date_str = data.get('date')
        if date_str:
            try:
                queryset.date  = datetime.date.fromisoformat(date_str)
                queryset.month = queryset.date.month
                queryset.year  = queryset.date.year
            except ValueError:
                pass
        queryset.save()
        return redirect('/')

    context = {'expense': queryset}
    return render(request, 'update_expense.html', context)


# ─── Delete Expense ───────────────────────────────────────────────────────────
@login_required(login_url='/login/')
def delete_expense(request, id):

    queryset = get_object_or_404(Expense, id=id, user=request.user)
    queryset.delete()
    return redirect('/')


# ─── Login ────────────────────────────────────────────────────────────────────
def login_page(request):

    if request.method == "POST":

        username = request.POST.get('username')
        password = request.POST.get('password')

        user_obj = User.objects.filter(username=username).first()

        if not user_obj:
            messages.error(request, "Username not found")
            return redirect('/login/')

        user_auth = authenticate(username=username, password=password)

        if user_auth:
            login(request, user_auth)
            return redirect('/')

        messages.error(request, "Wrong Password")
        return redirect('/login/')

    return render(request, "login.html")


# ─── Register ─────────────────────────────────────────────────────────────────
def register_page(request):

    if request.method == "POST":

        username = request.POST.get('username')
        password = request.POST.get('password')

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username is taken")
            return redirect('/register/')

        user_obj = User.objects.create(username=username)
        user_obj.set_password(password)
        user_obj.save()

        messages.success(request, "Account created")
        return redirect('/login/')

    return render(request, "register.html")


# ─── Logout ───────────────────────────────────────────────────────────────────
def custom_logout(request):
    logout(request)
    return redirect('/login/')


# ─── PDF / Report page ────────────────────────────────────────────────────────
@login_required(login_url='/login/')
def pdf(request):

    queryset = Expense.objects.filter(user=request.user)

    if request.GET.get('search'):
        queryset = queryset.filter(
            name__icontains=request.GET.get('search')
        )

    total_sum = sum(expense.price for expense in queryset)
    username  = request.user.username

    context = {
        'expenses': queryset,
        'total_sum': total_sum,
        'username': username,
    }

    return render(request, 'pdf.html', context)
