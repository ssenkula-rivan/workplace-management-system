from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.models import Q, Sum, Count
from django.core.paginator import Paginator
from django.utils import timezone
from django.template.loader import render_to_string
from datetime import date, datetime, timedelta
import json
from decimal import Decimal

from .models import (
    Customer, Vendor, Invoice, InvoiceItem, Receipt, DailySales, 
    Category, PaymentMethod, BudgetCategory, FinancialReport
)
from .forms import (
    InvoiceForm, InvoiceItemFormSet, ReceiptForm, CustomerForm, 
    VendorForm, CategoryForm, DailySalesReportForm
)
from .utils import generate_invoice_pdf, generate_receipt_pdf, generate_financial_report

@login_required
def finance_dashboard(request):
    """Main financial dashboard"""
    # Get current month data
    today = date.today()
    current_month_start = today.replace(day=1)
    
    # Calculate key metrics
    monthly_income = Receipt.objects.filter(
        date__gte=current_month_start,
        receipt_type='income',
        status='approved'
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    
    monthly_expenses = Receipt.objects.filter(
        date__gte=current_month_start,
        receipt_type='expense',
        status='approved'
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    
    outstanding_invoices = Invoice.objects.filter(
        status__in=['sent', 'viewed', 'overdue']
    ).aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
    
    pending_receipts = Receipt.objects.filter(status='pending').count()
    
    # Recent transactions
    recent_receipts = Receipt.objects.select_related('customer', 'vendor', 'category').order_by('-date')[:5]
    recent_invoices = Invoice.objects.select_related('customer').order_by('-invoice_date')[:5]
    
    # Daily sales for chart (last 30 days)
    thirty_days_ago = today - timedelta(days=30)
    daily_sales = DailySales.objects.filter(date__gte=thirty_days_ago).order_by('date')
    
    # Income vs Expense chart data
    chart_data = {
        'dates': [ds.date.strftime('%Y-%m-%d') for ds in daily_sales],
        'income': [float(ds.total_sales) for ds in daily_sales],
        'expenses': [float(ds.total_expenses) for ds in daily_sales],
        'net_income': [float(ds.net_income) for ds in daily_sales]
    }
    
    # Category breakdown
    income_by_category = Receipt.objects.filter(
        date__gte=current_month_start,
        receipt_type='income',
        status='approved'
    ).values('category__name', 'category__color').annotate(
        total=Sum('amount')
    ).order_by('-total')
    
    expense_by_category = Receipt.objects.filter(
        date__gte=current_month_start,
        receipt_type='expense',
        status='approved'
    ).values('category__name', 'category__color').annotate(
        total=Sum('amount')
    ).order_by('-total')
    
    context = {
        'monthly_income': monthly_income,
        'monthly_expenses': monthly_expenses,
        'monthly_profit': monthly_income - monthly_expenses,
        'outstanding_invoices': outstanding_invoices,
        'pending_receipts': pending_receipts,
        'recent_receipts': recent_receipts,
        'recent_invoices': recent_invoices,
        'chart_data': json.dumps(chart_data),
        'income_by_category': income_by_category,
        'expense_by_category': expense_by_category,
        'current_month': current_month_start.strftime('%B %Y'),
    }
    
    return render(request, 'finance/dashboard.html', context)

# Invoice Views
@login_required
def invoice_list(request):
    """List all invoices"""
    invoices = Invoice.objects.select_related('customer').all()
    
    # Filters
    status_filter = request.GET.get('status')
    customer_filter = request.GET.get('customer')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    search = request.GET.get('search')
    
    if status_filter:
        invoices = invoices.filter(status=status_filter)
    
    if customer_filter:
        invoices = invoices.filter(customer_id=customer_filter)
    
    if date_from:
        invoices = invoices.filter(invoice_date__gte=date_from)
    
    if date_to:
        invoices = invoices.filter(invoice_date__lte=date_to)
    
    if search:
        invoices = invoices.filter(
            Q(invoice_number__icontains=search) |
            Q(customer__name__icontains=search) |
            Q(notes__icontains=search)
        )
    
    # Pagination
    paginator = Paginator(invoices, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get filter options
    customers = Customer.objects.filter(is_active=True)
    status_choices = Invoice.STATUS_CHOICES
    
    context = {
        'page_obj': page_obj,
        'customers': customers,
        'status_choices': status_choices,
        'status_filter': status_filter,
        'customer_filter': customer_filter,
        'date_from': date_from,
        'date_to': date_to,
        'search': search,
    }
    
    return render(request, 'finance/invoice_list.html', context)

@login_required
def invoice_detail(request, pk):
    """Invoice detail view"""
    invoice = get_object_or_404(Invoice, pk=pk)
    return render(request, 'finance/invoice_detail.html', {'invoice': invoice})

@login_required
def invoice_create(request):
    """Create new invoice"""
    if request.method == 'POST':
        form = InvoiceForm(request.POST)
        formset = InvoiceItemFormSet(request.POST)
        
        if form.is_valid() and formset.is_valid():
            invoice = form.save(commit=False)
            invoice.created_by = request.user
            
            # Generate invoice number
            last_invoice = Invoice.objects.filter(
                invoice_date__year=invoice.invoice_date.year
            ).order_by('-invoice_number').first()
            
            if last_invoice and last_invoice.invoice_number:
                try:
                    last_number = int(last_invoice.invoice_number.split('-')[-1])
                    new_number = last_number + 1
                except (ValueError, IndexError):
                    new_number = 1
            else:
                new_number = 1
            
            invoice.invoice_number = f"INV-{invoice.invoice_date.year}-{new_number:04d}"
            invoice.save()
            
            # Save invoice items
            formset.instance = invoice
            formset.save()
            
            # Calculate totals
            invoice.calculate_totals()
            
            messages.success(request, f'Invoice {invoice.invoice_number} created successfully!')
            return redirect('finance:invoice_detail', pk=invoice.pk)
    else:
        form = InvoiceForm()
        formset = InvoiceItemFormSet()
    
    context = {
        'form': form,
        'formset': formset,
        'title': 'Create Invoice'
    }
    
    return render(request, 'finance/invoice_form.html', context)

@login_required
def invoice_edit(request, pk):
    """Edit existing invoice"""
    invoice = get_object_or_404(Invoice, pk=pk)
    
    if request.method == 'POST':
        form = InvoiceForm(request.POST, instance=invoice)
        formset = InvoiceItemFormSet(request.POST, instance=invoice)
        
        if form.is_valid() and formset.is_valid():
            invoice = form.save()
            formset.save()
            invoice.calculate_totals()
            
            messages.success(request, f'Invoice {invoice.invoice_number} updated successfully!')
            return redirect('finance:invoice_detail', pk=invoice.pk)
    else:
        form = InvoiceForm(instance=invoice)
        formset = InvoiceItemFormSet(instance=invoice)
    
    context = {
        'form': form,
        'formset': formset,
        'invoice': invoice,
        'title': f'Edit Invoice {invoice.invoice_number}'
    }
    
    return render(request, 'finance/invoice_form.html', context)

@login_required
def invoice_pdf(request, pk):
    """Generate and download invoice PDF"""
    invoice = get_object_or_404(Invoice, pk=pk)
    
    # Generate PDF
    pdf_buffer = generate_invoice_pdf(invoice)
    
    # Create HTTP response
    response = HttpResponse(pdf_buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="invoice_{invoice.invoice_number}.pdf"'
    
    return response

# Receipt Views
@login_required
def receipt_list(request):
    """List all receipts"""
    receipts = Receipt.objects.select_related('customer', 'vendor', 'category').all()
    
    # Filters
    receipt_type = request.GET.get('type')
    status_filter = request.GET.get('status')
    category_filter = request.GET.get('category')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    search = request.GET.get('search')
    
    if receipt_type:
        receipts = receipts.filter(receipt_type=receipt_type)
    
    if status_filter:
        receipts = receipts.filter(status=status_filter)
    
    if category_filter:
        receipts = receipts.filter(category_id=category_filter)
    
    if date_from:
        receipts = receipts.filter(date__gte=date_from)
    
    if date_to:
        receipts = receipts.filter(date__lte=date_to)
    
    if search:
        receipts = receipts.filter(
            Q(receipt_number__icontains=search) |
            Q(description__icontains=search) |
            Q(customer__name__icontains=search) |
            Q(vendor__name__icontains=search)
        )
    
    # Pagination
    paginator = Paginator(receipts, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Summary statistics
    total_income = receipts.filter(receipt_type='income', status='approved').aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')
    
    total_expenses = receipts.filter(receipt_type='expense', status='approved').aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')
    
    # Get filter options
    categories = Category.objects.filter(is_active=True)
    
    context = {
        'page_obj': page_obj,
        'categories': categories,
        'receipt_types': Receipt.RECEIPT_TYPES,
        'status_choices': Receipt.STATUS_CHOICES,
        'receipt_type': receipt_type,
        'status_filter': status_filter,
        'category_filter': category_filter,
        'date_from': date_from,
        'date_to': date_to,
        'search': search,
        'total_income': total_income,
        'total_expenses': total_expenses,
        'net_income': total_income - total_expenses,
    }
    
    return render(request, 'finance/receipt_list.html', context)

@login_required
def receipt_detail(request, pk):
    """Receipt detail view"""
    receipt = get_object_or_404(Receipt, pk=pk)
    return render(request, 'finance/receipt_detail.html', {'receipt': receipt})

@login_required
def receipt_create(request):
    """Create new receipt"""
    if request.method == 'POST':
        form = ReceiptForm(request.POST, request.FILES)
        
        if form.is_valid():
            receipt = form.save(commit=False)
            receipt.created_by = request.user
            
            # Generate receipt number
            today = date.today()
            last_receipt = Receipt.objects.filter(
                date__year=today.year
            ).order_by('-receipt_number').first()
            
            if last_receipt and last_receipt.receipt_number:
                try:
                    last_number = int(last_receipt.receipt_number.split('-')[-1])
                    new_number = last_number + 1
                except (ValueError, IndexError):
                    new_number = 1
            else:
                new_number = 1
            
            receipt.receipt_number = f"REC-{today.year}-{new_number:04d}"
            receipt.save()
            
            messages.success(request, f'Receipt {receipt.receipt_number} created successfully!')
            return redirect('finance:receipt_detail', pk=receipt.pk)
    else:
        form = ReceiptForm()
    
    return render(request, 'finance/receipt_form.html', {
        'form': form,
        'title': 'Create Receipt'
    })

@login_required
def receipt_approve(request, pk):
    """Approve or reject receipt"""
    receipt = get_object_or_404(Receipt, pk=pk)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        if action in ['approved', 'rejected']:
            receipt.status = action
            receipt.approved_by = request.user
            receipt.approved_at = timezone.now()
            receipt.save()
            
            # Update daily sales
            DailySales.update_daily_sales(receipt.date)
            
            messages.success(request, f'Receipt {receipt.receipt_number} {action} successfully!')
        
        return redirect('finance:receipt_detail', pk=receipt.pk)
    
    return render(request, 'finance/receipt_approve.html', {'receipt': receipt})

# Daily Sales Views
@login_required
def daily_sales_view(request):
    """Daily sales dashboard"""
    # Get date range from request or default to current month
    end_date = date.today()
    start_date = end_date.replace(day=1)
    
    if request.GET.get('start_date'):
        start_date = datetime.strptime(request.GET.get('start_date'), '%Y-%m-%d').date()
    
    if request.GET.get('end_date'):
        end_date = datetime.strptime(request.GET.get('end_date'), '%Y-%m-%d').date()
    
    # Get daily sales data
    daily_sales = DailySales.objects.filter(
        date__gte=start_date,
        date__lte=end_date
    ).order_by('date')
    
    # Calculate totals
    total_sales = sum(ds.total_sales for ds in daily_sales)
    total_expenses = sum(ds.total_expenses for ds in daily_sales)
    total_net_income = total_sales - total_expenses
    avg_daily_sales = total_sales / max(len(daily_sales), 1)
    
    # Chart data
    chart_data = {
        'dates': [ds.date.strftime('%Y-%m-%d') for ds in daily_sales],
        'sales': [float(ds.total_sales) for ds in daily_sales],
        'expenses': [float(ds.total_expenses) for ds in daily_sales],
        'net_income': [float(ds.net_income) for ds in daily_sales]
    }
    
    # Top performing days
    top_sales_days = daily_sales.order_by('-total_sales')[:5]
    
    context = {
        'daily_sales': daily_sales,
        'start_date': start_date,
        'end_date': end_date,
        'total_sales': total_sales,
        'total_expenses': total_expenses,
        'total_net_income': total_net_income,
        'avg_daily_sales': avg_daily_sales,
        'chart_data': json.dumps(chart_data),
        'top_sales_days': top_sales_days,
    }
    
    return render(request, 'finance/daily_sales.html', context)

# Reports Views
@login_required
def reports_dashboard(request):
    """Financial reports dashboard"""
    # Recent reports
    recent_reports = FinancialReport.objects.order_by('-generated_at')[:10]
    
    # Quick stats for different report types
    report_stats = {}
    for report_type, display_name in FinancialReport.REPORT_TYPES:
        count = FinancialReport.objects.filter(report_type=report_type).count()
        report_stats[report_type] = {
            'name': display_name,
            'count': count
        }
    
    context = {
        'recent_reports': recent_reports,
        'report_stats': report_stats,
        'report_types': FinancialReport.REPORT_TYPES,
    }
    
    return render(request, 'finance/reports_dashboard.html', context)

@login_required
def generate_report(request):
    """Generate financial reports"""
    if request.method == 'POST':
        report_type = request.POST.get('report_type')
        start_date = datetime.strptime(request.POST.get('start_date'), '%Y-%m-%d').date()
        end_date = datetime.strptime(request.POST.get('end_date'), '%Y-%m-%d').date()
        report_name = request.POST.get('report_name')
        
        # Generate report
        report = generate_financial_report(
            report_type=report_type,
            start_date=start_date,
            end_date=end_date,
            name=report_name,
            generated_by=request.user
        )
        
        messages.success(request, f'Report "{report.name}" generated successfully!')
        return redirect('finance:report_detail', pk=report.pk)
    
    context = {
        'report_types': FinancialReport.REPORT_TYPES,
        'default_start_date': date.today().replace(day=1),
        'default_end_date': date.today(),
    }
    
    return render(request, 'finance/generate_report.html', context)

@login_required
def report_detail(request, pk):
    """Financial report detail"""
    report = get_object_or_404(FinancialReport, pk=pk)
    return render(request, 'finance/report_detail.html', {'report': report})

# Customer and Vendor Views
@login_required
def customer_list(request):
    """List customers"""
    customers = Customer.objects.filter(is_active=True).order_by('name')
    
    search = request.GET.get('search')
    if search:
        customers = customers.filter(
            Q(name__icontains=search) |
            Q(company__icontains=search) |
            Q(email__icontains=search)
        )
    
    paginator = Paginator(customers, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'finance/customer_list.html', {
        'page_obj': page_obj,
        'search': search
    })

@login_required
def customer_create(request):
    """Create customer"""
    if request.method == 'POST':
        form = CustomerForm(request.POST)
        if form.is_valid():
            customer = form.save(commit=False)
            customer.created_by = request.user
            customer.save()
            
            messages.success(request, f'Customer "{customer.name}" created successfully!')
            return redirect('finance:customer_detail', pk=customer.pk)
    else:
        form = CustomerForm()
    
    return render(request, 'finance/customer_form.html', {
        'form': form,
        'title': 'Add Customer'
    })

# API Views for AJAX
@login_required
def chart_data_api(request):
    """API endpoint for chart data"""
    chart_type = request.GET.get('type', 'daily_sales')
    days = int(request.GET.get('days', 30))
    
    end_date = date.today()
    start_date = end_date - timedelta(days=days)
    
    if chart_type == 'daily_sales':
        daily_sales = DailySales.objects.filter(
            date__gte=start_date,
            date__lte=end_date
        ).order_by('date')
        
        data = {
            'labels': [ds.date.strftime('%m/%d') for ds in daily_sales],
            'datasets': [
                {
                    'label': 'Sales',
                    'data': [float(ds.total_sales) for ds in daily_sales],
                    'backgroundColor': 'rgba(54, 162, 235, 0.2)',
                    'borderColor': 'rgba(54, 162, 235, 1)',
                },
                {
                    'label': 'Expenses',
                    'data': [float(ds.total_expenses) for ds in daily_sales],
                    'backgroundColor': 'rgba(255, 99, 132, 0.2)',
                    'borderColor': 'rgba(255, 99, 132, 1)',
                }
            ]
        }
    
    elif chart_type == 'category_breakdown':
        current_month_start = end_date.replace(day=1)
        
        income_by_category = Receipt.objects.filter(
            date__gte=current_month_start,
            receipt_type='income',
            status='approved'
        ).values('category__name', 'category__color').annotate(
            total=Sum('amount')
        ).order_by('-total')
        
        data = {
            'labels': [item['category__name'] for item in income_by_category],
            'datasets': [{
                'data': [float(item['total']) for item in income_by_category],
                'backgroundColor': [item['category__color'] or '#007bff' for item in income_by_category]
            }]
        }
    
    else:
        data = {'error': 'Invalid chart type'}
    
    return JsonResponse(data)

@login_required
def dashboard_stats_api(request):
    """API endpoint for dashboard statistics"""
    today = date.today()
    current_month_start = today.replace(day=1)
    
    # This month stats
    monthly_income = Receipt.objects.filter(
        date__gte=current_month_start,
        receipt_type='income',
        status='approved'
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    
    monthly_expenses = Receipt.objects.filter(
        date__gte=current_month_start,
        receipt_type='expense',
        status='approved'
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    
    # Today's stats
    today_income = Receipt.objects.filter(
        date=today,
        receipt_type='income',
        status='approved'
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    
    today_expenses = Receipt.objects.filter(
        date=today,
        receipt_type='expense',
        status='approved'
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    
    # Outstanding amounts
    outstanding_invoices = Invoice.objects.filter(
        status__in=['sent', 'viewed', 'overdue']
    ).aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
    
    overdue_invoices = Invoice.objects.filter(
        status='overdue'
    ).aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
    
    data = {
        'monthly_income': float(monthly_income),
        'monthly_expenses': float(monthly_expenses),
        'monthly_profit': float(monthly_income - monthly_expenses),
        'today_income': float(today_income),
        'today_expenses': float(today_expenses),
        'today_profit': float(today_income - today_expenses),
        'outstanding_invoices': float(outstanding_invoices),
        'overdue_invoices': float(overdue_invoices),
        'pending_receipts': Receipt.objects.filter(status='pending').count(),
    }
    
    return JsonResponse(data)

# Utility Views
@login_required
def update_daily_sales_view(request):
    """Manual update of daily sales (admin function)"""
    if request.method == 'POST':
        target_date = request.POST.get('date')
        if target_date:
            target_date = datetime.strptime(target_date, '%Y-%m-%d').date()
            daily_sales = DailySales.update_daily_sales(target_date)
            
            messages.success(request, f'Daily sales updated for {target_date}')
        else:
            # Update all dates with receipts
            receipt_dates = Receipt.objects.values_list('date', flat=True).distinct()
            for receipt_date in receipt_dates:
                DailySales.update_daily_sales(receipt_date)
            
            messages.success(request, f'Daily sales updated for {len(receipt_dates)} dates')
    
    return redirect('finance:daily_sales')

@login_required
def financial_summary_api(request):
    """API endpoint for financial summary"""
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    if start_date and end_date:
        start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
    else:
        end_date = date.today()
        start_date = end_date.replace(day=1)
    
    # Get receipts in date range
    receipts = Receipt.objects.filter(
        date__gte=start_date,
        date__lte=end_date,
        status='approved'
    )
    
    # Calculate totals
    income_total = receipts.filter(receipt_type='income').aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')
    
    expense_total = receipts.filter(receipt_type='expense').aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')
    
    # Category breakdown
    income_by_category = receipts.filter(receipt_type='income').values(
        'category__name'
    ).annotate(total=Sum('amount')).order_by('-total')
    
    expense_by_category = receipts.filter(receipt_type='expense').values(
        'category__name'
    ).annotate(total=Sum('amount')).order_by('-total')
    
    data = {
        'period': {
            'start_date': start_date.strftime('%Y-%m-%d'),
            'end_date': end_date.strftime('%Y-%m-%d')
        },
        'totals': {
            'income': float(income_total),
            'expenses': float(expense_total),
            'net_income': float(income_total - expense_total)
        },
        'income_by_category': [
            {'category': item['category__name'], 'amount': float(item['total'])}
            for item in income_by_category
        ],
        'expense_by_category': [
            {'category': item['category__name'], 'amount': float(item['total'])}
            for item in expense_by_category
        ]
    }
    
    return JsonResponse(data)