from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal
from datetime import date
import uuid

class Customer(models.Model):
    """Customer model for invoices and receipts"""
    name = models.CharField(max_length=200)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    company = models.CharField(max_length=200, blank=True)
    tax_id = models.CharField(max_length=50, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.company})" if self.company else self.name
    
    def get_absolute_url(self):
        return reverse('finance:customer_detail', kwargs={'pk': self.pk})

class Vendor(models.Model):
    """Vendor model for expenses and receipts"""
    name = models.CharField(max_length=200)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    company = models.CharField(max_length=200, blank=True)
    tax_id = models.CharField(max_length=50, blank=True)
    account_number = models.CharField(max_length=100, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.company})" if self.company else self.name

class Category(models.Model):
    """Categories for transactions"""
    CATEGORY_TYPES = [
        ('income', 'Income'),
        ('expense', 'Expense'),
        ('both', 'Both'),
    ]
    
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    category_type = models.CharField(max_length=10, choices=CATEGORY_TYPES)
    color = models.CharField(max_length=7, default='#007bff')  # Hex color code
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Categories'
    
    def __str__(self):
        return self.name

class PaymentMethod(models.Model):
    """Payment methods"""
    name = models.CharField(max_length=50)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.name

class Invoice(models.Model):
    """Invoice model for outgoing invoices"""
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('sent', 'Sent'),
        ('viewed', 'Viewed'),
        ('paid', 'Paid'),
        ('overdue', 'Overdue'),
        ('cancelled', 'Cancelled'),
    ]
    
    # Invoice identification
    invoice_number = models.CharField(max_length=50, unique=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    
    # Customer information
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
    
    # Invoice details
    invoice_date = models.DateField(default=date.today)
    due_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    
    # Financial details
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    # Additional information
    notes = models.TextField(blank=True)
    terms = models.TextField(blank=True)
    
    # System fields
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # PDF storage
    pdf_file = models.FileField(upload_to='invoices/pdf/', blank=True, null=True)
    
    class Meta:
        ordering = ['-invoice_date', '-invoice_number']
    
    def __str__(self):
        return f"Invoice {self.invoice_number} - {self.customer.name}"
    
    def get_absolute_url(self):
        return reverse('finance:invoice_detail', kwargs={'pk': self.pk})
    
    def calculate_totals(self):
        """Calculate invoice totals"""
        self.subtotal = sum(item.total for item in self.items.all())
        self.tax_amount = (self.subtotal * self.tax_rate) / 100
        self.total_amount = self.subtotal + self.tax_amount - self.discount_amount
        self.save()
    
    @property
    def is_overdue(self):
        """Check if invoice is overdue"""
        return self.due_date < date.today() and self.status not in ['paid', 'cancelled']

class InvoiceItem(models.Model):
    """Invoice line items"""
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='items')
    description = models.CharField(max_length=200)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    
    def save(self, *args, **kwargs):
        self.total = self.quantity * self.unit_price
        super().save(*args, **kwargs)
        # Recalculate invoice totals
        self.invoice.calculate_totals()
    
    def __str__(self):
        return f"{self.description} - {self.quantity} x ${self.unit_price}"

class Receipt(models.Model):
    """Receipt model for incoming payments and expenses"""
    RECEIPT_TYPES = [
        ('income', 'Income'),
        ('expense', 'Expense'),
        ('refund', 'Refund'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    # Receipt identification
    receipt_number = models.CharField(max_length=50, unique=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    
    # Receipt details
    receipt_type = models.CharField(max_length=10, choices=RECEIPT_TYPES)
    date = models.DateField(default=date.today)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    
    # Related entities
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True)
    vendor = models.ForeignKey(Vendor, on_delete=models.SET_NULL, null=True, blank=True)
    invoice = models.ForeignKey(Invoice, on_delete=models.SET_NULL, null=True, blank=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True)
    payment_method = models.ForeignKey(PaymentMethod, on_delete=models.SET_NULL, null=True)
    
    # Details
    description = models.CharField(max_length=200)
    notes = models.TextField(blank=True)
    reference_number = models.CharField(max_length=100, blank=True)
    
    # Status and approval
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_receipts')
    approved_at = models.DateTimeField(null=True, blank=True)
    
    # File attachments
    attachment = models.FileField(upload_to='receipts/attachments/', blank=True, null=True)
    pdf_file = models.FileField(upload_to='receipts/pdf/', blank=True, null=True)
    
    # System fields
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date', '-receipt_number']
    
    def __str__(self):
        return f"Receipt {self.receipt_number} - ${self.amount}"
    
    def get_absolute_url(self):
        return reverse('finance:receipt_detail', kwargs={'pk': self.pk})

class DailySales(models.Model):
    """Daily sales summary"""
    date = models.DateField(unique=True)
    total_sales = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    total_receipts = models.IntegerField(default=0)
    total_invoices = models.IntegerField(default=0)
    total_expenses = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    net_income = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    # Cash flow
    cash_in = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    cash_out = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    # Updated automatically
    last_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date']
        verbose_name_plural = 'Daily Sales'
    
    def __str__(self):
        return f"Sales {self.date} - ${self.total_sales}"
    
    @classmethod
    def update_daily_sales(cls, target_date):
        """Update daily sales for a specific date"""
        # Get or create daily sales record
        daily_sales, created = cls.objects.get_or_create(date=target_date)
        
        # Calculate income from receipts
        income_receipts = Receipt.objects.filter(
            date=target_date,
            receipt_type='income',
            status='approved'
        )
        daily_sales.total_sales = sum(r.amount for r in income_receipts)
        daily_sales.total_receipts = income_receipts.count()
        daily_sales.cash_in = daily_sales.total_sales
        
        # Calculate expenses
        expense_receipts = Receipt.objects.filter(
            date=target_date,
            receipt_type='expense',
            status='approved'
        )
        daily_sales.total_expenses = sum(r.amount for r in expense_receipts)
        daily_sales.cash_out = daily_sales.total_expenses
        
        # Calculate invoices created (not necessarily paid)
        daily_sales.total_invoices = Invoice.objects.filter(
            invoice_date=target_date
        ).count()
        
        # Net income
        daily_sales.net_income = daily_sales.total_sales - daily_sales.total_expenses
        
        daily_sales.save()
        return daily_sales

class BudgetCategory(models.Model):
    """Budget categories and limits"""
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    year = models.IntegerField()
    month = models.IntegerField(null=True, blank=True)  # Null for yearly budgets
    budget_amount = models.DecimalField(max_digits=12, decimal_places=2)
    spent_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('category', 'year', 'month')
        ordering = ['year', 'month', 'category']
    
    def __str__(self):
        period = f"{self.year}-{self.month:02d}" if self.month else str(self.year)
        return f"{self.category.name} Budget {period}"
    
    @property
    def remaining_amount(self):
        return self.budget_amount - self.spent_amount
    
    @property
    def percentage_used(self):
        if self.budget_amount == 0:
            return 0
        return (self.spent_amount / self.budget_amount) * 100

class FinancialReport(models.Model):
    """Generated financial reports"""
    REPORT_TYPES = [
        ('income_statement', 'Income Statement'),
        ('balance_sheet', 'Balance Sheet'),
        ('cash_flow', 'Cash Flow Statement'),
        ('sales_report', 'Sales Report'),
        ('expense_report', 'Expense Report'),
        ('tax_report', 'Tax Report'),
    ]
    
    name = models.CharField(max_length=200)
    report_type = models.CharField(max_length=20, choices=REPORT_TYPES)
    start_date = models.DateField()
    end_date = models.DateField()
    generated_by = models.ForeignKey(User, on_delete=models.CASCADE)
    generated_at = models.DateTimeField(auto_now_add=True)
    
    # Report data (JSON format)
    report_data = models.JSONField()
    
    # Generated files
    pdf_file = models.FileField(upload_to='reports/pdf/', blank=True, null=True)
    excel_file = models.FileField(upload_to='reports/excel/', blank=True, null=True)
    
    class Meta:
        ordering = ['-generated_at']
    
    def __str__(self):
        return f"{self.get_report_type_display()} - {self.start_date} to {self.end_date}"
    
    def get_absolute_url(self):
        return reverse('finance:report_detail', kwargs={'pk': self.pk})

# Signal to auto-update daily sales
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

@receiver([post_save, post_delete], sender=Receipt)
def update_daily_sales_on_receipt_change(sender, instance, **kwargs):
    """Update daily sales when receipt is created/updated/deleted"""
    DailySales.update_daily_sales(instance.date)