from django import forms
from django.forms import inlineformset_factory
from datetime import date, timedelta
from .models import (
    Invoice, InvoiceItem, Receipt, Customer, Vendor, 
    Category, PaymentMethod, DailySales
)

class CustomerForm(forms.ModelForm):
    """Form for creating/editing customers"""
    class Meta:
        model = Customer
        fields = ['name', 'email', 'phone', 'company', 'address', 'tax_id']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'company': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'tax_id': forms.TextInput(attrs={'class': 'form-control'}),
        }

class VendorForm(forms.ModelForm):
    """Form for creating/editing vendors"""
    class Meta:
        model = Vendor
        fields = ['name', 'email', 'phone', 'company', 'address', 'tax_id', 'account_number']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'company': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'tax_id': forms.TextInput(attrs={'class': 'form-control'}),
            'account_number': forms.TextInput(attrs={'class': 'form-control'}),
        }

class CategoryForm(forms.ModelForm):
    """Form for creating/editing categories"""
    class Meta:
        model = Category
        fields = ['name', 'description', 'category_type', 'color']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'category_type': forms.Select(attrs={'class': 'form-select'}),
            'color': forms.TextInput(attrs={'class': 'form-control', 'type': 'color'}),
        }

class InvoiceForm(forms.ModelForm):
    """Form for creating/editing invoices"""
    
    class Meta:
        model = Invoice
        fields = [
            'customer', 'invoice_date', 'due_date', 'tax_rate', 
            'discount_amount', 'notes', 'terms', 'status'
        ]
        widgets = {
            'customer': forms.Select(attrs={'class': 'form-select'}),
            'invoice_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'due_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'tax_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', 'max': '100'}),
            'discount_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'terms': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['customer'].queryset = Customer.objects.filter(is_active=True)
        
        # Set default dates
        if not self.instance.pk:
            self.fields['invoice_date'].initial = date.today()
            self.fields['due_date'].initial = date.today() + timedelta(days=30)
        
        # Set default terms
        if not self.instance.pk or not self.instance.terms:
            self.fields['terms'].initial = "Payment is due within 30 days of invoice date."

class InvoiceItemForm(forms.ModelForm):
    """Form for invoice line items"""
    
    class Meta:
        model = InvoiceItem
        fields = ['description', 'quantity', 'unit_price', 'category']
        widgets = {
            'description': forms.TextInput(attrs={'class': 'form-control'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'unit_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = Category.objects.filter(
            category_type__in=['income', 'both'], 
            is_active=True
        )
        self.fields['category'].required = False

# Create formset for invoice items
InvoiceItemFormSet = inlineformset_factory(
    Invoice, 
    InvoiceItem, 
    form=InvoiceItemForm,
    extra=3,  # Number of empty forms
    can_delete=True,
    min_num=1,
    validate_min=True
)

class ReceiptForm(forms.ModelForm):
    """Form for creating/editing receipts"""
    
    class Meta:
        model = Receipt
        fields = [
            'receipt_type', 'date', 'amount', 'description', 'category',
            'customer', 'vendor', 'invoice', 'payment_method',
            'reference_number', 'notes', 'attachment'
        ]
        widgets = {
            'receipt_type': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'description': forms.TextInput(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'customer': forms.Select(attrs={'class': 'form-select'}),
            'vendor': forms.Select(attrs={'class': 'form-select'}),
            'invoice': forms.Select(attrs={'class': 'form-select'}),
            'payment_method': forms.Select(attrs={'class': 'form-select'}),
            'reference_number': forms.TextInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'attachment': forms.FileInput(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Set default date
        if not self.instance.pk:
            self.fields['date'].initial = date.today()
        
        # Set up querysets
        self.fields['customer'].queryset = Customer.objects.filter(is_active=True)
        self.fields['vendor'].queryset = Vendor.objects.filter(is_active=True)
        self.fields['category'].queryset = Category.objects.filter(is_active=True)
        self.fields['payment_method'].queryset = PaymentMethod.objects.filter(is_active=True)
        self.fields['invoice'].queryset = Invoice.objects.filter(
            status__in=['sent', 'viewed', 'overdue']
        ).order_by('-invoice_date')
        
        # Make fields optional
        optional_fields = ['customer', 'vendor', 'invoice', 'payment_method', 'reference_number', 'notes', 'attachment']
        for field in optional_fields:
            self.fields[field].required = False
    
    def clean(self):
        cleaned_data = super().clean()
        receipt_type = cleaned_data.get('receipt_type')
        customer = cleaned_data.get('customer')
        vendor = cleaned_data.get('vendor')
        
        # Validation based on receipt type
        if receipt_type == 'income' and not customer:
            raise forms.ValidationError("Customer is required for income receipts.")
        
        if receipt_type == 'expense' and not vendor:
            raise forms.ValidationError("Vendor is required for expense receipts.")
        
        return cleaned_data

class DailySalesReportForm(forms.Form):
    """Form for daily sales report parameters"""
    start_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        initial=lambda: date.today().replace(day=1)
    )
    end_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        initial=date.today
    )
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        
        if start_date and end_date and start_date > end_date:
            raise forms.ValidationError("Start date must be before end date.")
        
        return cleaned_data

class FinancialReportForm(forms.Form):
    """Form for generating financial reports"""
    REPORT_CHOICES = [
        ('income_statement', 'Income Statement'),
        ('cash_flow', 'Cash Flow Statement'),
        ('sales_report', 'Sales Report'),
        ('expense_report', 'Expense Report'),
        ('tax_report', 'Tax Report'),
    ]
    
    report_type = forms.ChoiceField(
        choices=REPORT_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    report_name = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    start_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        initial=lambda: date.today().replace(day=1)
    )
    end_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        initial=date.today
    )
    
    include_charts = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        
        if start_date and end_date and start_date > end_date:
            raise forms.ValidationError("Start date must be before end date.")
        
        return cleaned_data

class QuickReceiptForm(forms.ModelForm):
    """Simplified form for quick receipt entry"""
    
    class Meta:
        model = Receipt
        fields = ['receipt_type', 'amount', 'description', 'category']
        widgets = {
            'receipt_type': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'step': '0.01'}),
            'description': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'category': forms.Select(attrs={'class': 'form-select form-select-sm'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = Category.objects.filter(is_active=True)

class DateRangeForm(forms.Form):
    """Reusable form for date range selection"""
    start_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        required=False
    )
    end_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        required=False
    )
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        
        if start_date and end_date and start_date > end_date:
            raise forms.ValidationError("Start date must be before end date.")
        
        return cleaned_data

class BudgetForm(forms.ModelForm):
    """Form for budget categories"""
    
    class Meta:
        model = Category  # We'll use this for budget planning
        fields = ['name', 'description']
    
    budget_amount = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'})
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['budget_amount'].label = "Monthly Budget Amount"

# Search Forms
class InvoiceSearchForm(forms.Form):
    """Search form for invoices"""
    search = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search invoices...'
        })
    )
    status = forms.ChoiceField(
        choices=[('', 'All Statuses')] + Invoice.STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    customer = forms.ModelChoiceField(
        queryset=Customer.objects.filter(is_active=True),
        required=False,
        empty_label="All Customers",
        widget=forms.Select(attrs={'class': 'form-select'})
    )

class ReceiptSearchForm(forms.Form):
    """Search form for receipts"""
    search = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search receipts...'
        })
    )
    receipt_type = forms.ChoiceField(
        choices=[('', 'All Types')] + Receipt.RECEIPT_TYPES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    status = forms.ChoiceField(
        choices=[('', 'All Statuses')] + Receipt.STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.filter(is_active=True),
        required=False,
        empty_label="All Categories",
        widget=forms.Select(attrs={'class': 'form-select'})
    )