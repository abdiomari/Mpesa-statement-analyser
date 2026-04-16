from django.db import models
from django.contrib.auth.models import User

# Create your models here.
class Statement(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    total_rows = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.user.username} {self.uploaded_at.date()}"
    
class Transaction(models.Model):
    CATEGORY_CHOICES = [
        ("food", "Food & Groceries"),
        ("transport", "Transport"),
        ("utilities", "Utilities"),
        ("savings ", "Savings"),
        ("airtime", "Airtime & Bundles"),
        ("transfer", "Transfer"),
        ("charge", "Charges & Fees"),
        ("other", "Other"),
    ]

    statement     = models.ForeignKey(Statement, on_delete=models.CASCADE, related_name="transactions")
    receipt_no    = models.CharField(max_length=50)
    transacted_at = models.DateTimeField()
    details       = models.TextField()
    paid_in       = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    withdrawn     = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    balance       = models.DecimalField(max_digits=12, decimal_places=2)
    category      = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default="other")

    class Meta:
        ordering = ["-transacted_at"]

    def __str__(self):
        return f"{self.receipt_no} — {self.transacted_at.date()}"