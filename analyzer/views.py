# views.py
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from .models import Statement, Transaction
from django.core.paginator import Paginator
from django.db.models import Sum, Count
from django.db.models.functions import TruncDate
from .pdf_parser import parse_mpesa_statement
import json
from decimal import Decimal

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)

@login_required
def upload_statement(request):
    if request.method == "POST":
        pdf_file = request.FILES.get("statement")
        password = request.POST.get("phone_number")

        if not pdf_file or not password:
            return render(request, "upload.html", {"error": "Both fields required."})

        # Parse in memory — PDF is never saved to disk
        transactions = parse_mpesa_statement(pdf_file, password=password)

        if not transactions:
            return render(request, "upload.html", {"error": "No transactions found. Check your password."})

        # Save to DB
        statement = Statement.objects.create(
            user=request.user,
            total_rows=len(transactions)
        )

        Transaction.objects.bulk_create([
            Transaction(
                statement=statement,
                receipt_no=t["receipt_no"],
                transacted_at=t["transacted_at"],
                details=t["details"],
                paid_in=t["paid_in"],
                withdrawn=t["withdrawn"],
                balance=t["balance"],
                category=t["category"],
            )
            for t in transactions
        ])

        return redirect("dashboard")

    return render(request, "upload.html")

@login_required
def dashboard(request):
    # ── Fetch this user's transactions ──
    transactions = Transaction.objects.filter(
        statement__user=request.user
    ).order_by("-transacted_at")

    # ── Summary stats ──
    total_spent = transactions.filter(
        withdrawn__isnull=False
    ).aggregate(t=Sum("withdrawn"))["t"] or 0

    total_received = transactions.filter(
        paid_in__isnull=False
    ).aggregate(t=Sum("paid_in"))["t"] or 0

    latest_balance = transactions.first().balance if transactions.exists() else 0

    # ── Category totals ──
    cats = (
        transactions.filter(withdrawn__isnull=False)
        .values("category")
        .annotate(total=Sum("withdrawn"))
        .order_by("-total")
    )

    category_totals = []
    for cat in cats:
        percent = (float(cat["total"]) / float(total_spent) * 100) if total_spent else 0
        category_totals.append({
            "category": cat["category"],
            "total":    cat["total"],
            "percent":  round(percent, 1),
        })

    # ── Daily spending ──
    daily = (
        transactions.filter(withdrawn__isnull=False)
        .annotate(day=TruncDate("transacted_at"))
        .values("day")
        .annotate(total=Sum("withdrawn"))
        .order_by("day")
    )
    daily_labels = [str(d["day"]) for d in daily]
    daily_data   = [float(d["total"]) for d in daily]

    # ── Pagination ──
    paginator = Paginator(transactions, 20)
    page_obj  = paginator.get_page(request.GET.get("page"))

    # ── Context ──
    context = {
        "transactions":    transactions,
        "page_obj":        page_obj,
        "total_spent":     total_spent,
        "total_received":  total_received,
        "latest_balance":  latest_balance,
        "category_totals": category_totals,
        "category_labels": json.dumps([c["category"] for c in category_totals], cls=DecimalEncoder),
        "category_data":   json.dumps([c["total"] for c in category_totals],    cls=DecimalEncoder),
        "daily_labels":    json.dumps(daily_labels,                              cls=DecimalEncoder),
        "daily_data":      json.dumps(daily_data,                                cls=DecimalEncoder),
    }

    return render(request, "dashboard.html", context)

def register(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("upload_statement")
    
    else:
        form = UserCreationForm()
    
    return render(request, "registration/register.html", {"form": form})

@login_required
def delete_account(request):
    if request.method == "POST":
        user = request.user
        user.delete()
        return redirect("login")
    return render(request, "delete_account.html")