from django.db import models
from django.contrib.auth.models import User


class Expense(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        default=1
    )

    salary = models.IntegerField(default=0)

    name = models.CharField(
        max_length=100,
        default='something'
    )

    price = models.IntegerField(default=0)

    date  = models.DateField(null=True, blank=True)

    # Track which month/year the expense belongs to
    month = models.IntegerField(default=1)   # 1–12
    year  = models.IntegerField(default=2024)


class MonthlyBudget(models.Model):
    """One budget entry per user per month/year."""

    user   = models.ForeignKey(User, on_delete=models.CASCADE)
    month  = models.IntegerField()   # 1–12
    year   = models.IntegerField()
    amount = models.IntegerField(default=0)

    class Meta:
        unique_together = ('user', 'month', 'year')

    def __str__(self):
        return f"{self.user.username} – {self.month}/{self.year}: ₹{self.amount}"
