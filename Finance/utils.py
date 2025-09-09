from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.graphics.shapes import Drawing, Rect
from reportlab.graphics.charts.linecharts import HorizontalLineChart
from reportlab.graphics.charts.piecharts import Pie
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from django.conf import settings
from django.db.models import Sum, Count
from datetime import datetime, date
import io
import os
from decimal import Decimal

from .models import Invoice, Receipt, DailySales, FinancialReport, Category

def generate_invoice_pdf(invoice):
    """Generate PDF for invoice"""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*inch)
    
    # Get styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.darkblue,
        alignment=TA_CENTER,
        spaceAfter=30
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.darkblue,
        alignment=TA_LEFT,
        spaceAfter=12
    )
    
    normal_style = styles['Normal']
    
    # Build PDF content
    story = []
    
    # Company Header
    story.append(Paragraph("INVOICE", title_style))
    story.append(Spacer(1, 20))
    
    # Company and Customer Info Table
    company_info = [
        ["Your Company Name", "Bill To:"],
        ["123 Business Street", invoice.customer.name],
        ["City, State 12345", invoice.customer.company or ""],
        ["Phone: (555) 123-4567", invoice.customer.address or ""],
        ["Email: billing@company.com", f"Email: {invoice.customer.email}"],
    ]
    
    info_table = Table(company_info, colWidths=[3*inch, 3*inch])
    info_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (1, 0), (1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    
    story.append(info_table)
    story.append(Spacer(1, 30))
    
    # Invoice Details
    invoice_details = [
        ["Invoice Number:", invoice.invoice_number],
        ["Invoice Date:", invoice.invoice_date.strftime('%B %d, %Y')],
        ["Due Date:", invoice.due_date.strftime('%B %d, %Y')],
        ["Status:", invoice.get_status_display()],
    ]
    
    details_table = Table(invoice_details, colWidths=[1.5*inch, 2*inch])
    details_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    
    story.append(details_table)
    story.append(Spacer(1, 30))
    
    # Invoice Items
    story.append(Paragraph("Invoice Items", heading_style))
    
    # Items table header
    items_data = [['Description', 'Quantity', 'Unit Price', 'Total']]
    
    # Add invoice items
    for item in invoice.items.all():
        items_data.append([
            item.description,
            str(item.quantity),
            f"${item.unit_price:,.2f}",
            f"${item.total:,.2f}"
        ])
    
    # Add totals
    items_data.extend([
        ['', '', '', ''],
        ['', '', 'Subtotal:', f"${invoice.subtotal:,.2f}"],
    ])
    
    if invoice.discount_amount > 0:
        items_data.append(['', '', 'Discount:', f"-${invoice.discount_amount:,.2f}"])
    
    if invoice.tax_amount > 0:
        items_data.append(['', '', f'Tax ({invoice.tax_rate}%):', f"${invoice.tax_amount:,.2f}"])
    
    items_data.append(['', '', 'Total:', f"${invoice.total_amount:,.2f}"])
    
    items_table = Table(items_data, colWidths=[3*inch, 1*inch, 1.25*inch, 1.25*inch])
    items_table.setStyle(TableStyle([
        # Header row
        ('BACKGROUND', (0, 0), (-1, 0), colors.lightblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        
        # Data rows
        ('FONTNAME', (0, 1), (-1, -4), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -4), 10),
        ('ALIGN', (1, 1), (-1, -4), 'CENTER'),
        ('ALIGN', (3, 1), (3, -4), 'RIGHT'),
        
        # Totals rows
        ('FONTNAME', (2, -3), (-1, -1), 'Helvetica-Bold'),
        ('ALIGN', (2, -3), (-1, -1), 'RIGHT'),
        ('LINEBELOW', (2, -2), (-1, -2), 1, colors.black),
        
        # Grid
        ('GRID', (0, 0), (-1, -4), 1, colors.black),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    
    story.append(items_table)
    story.append(Spacer(1, 30))
    
    # Notes and Terms
    if invoice.notes:
        story.append(Paragraph("Notes:", heading_style))
        story.append(Paragraph(invoice.notes, normal_style))
        story.append(Spacer(1, 20))
    
    if invoice.terms:
        story.append(Paragraph("Terms & Conditions:", heading_style))
        story.append(Paragraph(invoice.terms, normal_style))
    
    # Build PDF
    doc.build(story)
    
    buffer.seek(0)
    return buffer

def generate_receipt_pdf(receipt):
    """Generate PDF for receipt"""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=1*inch)
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=20,
        textColor=colors.darkgreen,
        alignment=TA_CENTER,
        spaceAfter=30
    )
    
    # Build content
    story = []
    
    # Header
    story.append(Paragraph("RECEIPT", title_style))
    story.append(Spacer(1, 20))
    
    # Receipt details
    receipt_info = [
        ["Receipt Number:", receipt.receipt_number],
        ["Date:", receipt.date.strftime('%B %d, %Y')],
        ["Type:", receipt.get_receipt_type_display()],
        ["Amount:", f"${receipt.amount:,.2f}"],
        ["Description:", receipt.description],
    ]
    
    if receipt.customer:
        receipt_info.append(["Customer:", receipt.customer.name])
    
    if receipt.vendor:
        receipt_info.append(["Vendor:", receipt.vendor.name])
    
    if receipt.category:
        receipt_info.append(["Category:", receipt.category.name])
    
    if receipt.payment_method:
        receipt_info.append(["Payment Method:", receipt.payment_method.name])
    
    if receipt.reference_number:
        receipt_info.append(["Reference:", receipt.reference_number])
    
    details_table = Table(receipt_info, colWidths=[2*inch, 4*inch])
    details_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 12),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    
    story.append(details_table)
    story.append(Spacer(1, 30))
    
    if receipt.notes:
        story.append(Paragraph("Notes:", styles['Heading3']))
        story.append(Paragraph(receipt.notes, styles['Normal']))
    
    # Build PDF
    doc.build(story)
    
    buffer.seek(0)
    return buffer

def generate_daily_sales_chart(daily_sales_queryset):
    """Generate chart for daily sales"""
    drawing = Drawing(400, 200)
    
    # Create line chart
    chart = HorizontalLineChart()
    chart.x = 50
    chart.y = 50
    chart.height = 125
    chart.width = 300
    
    # Prepare data
    dates = [ds.date.day for ds in daily_sales_queryset]
    sales = [float(ds.total_sales) for ds in daily_sales_queryset]
    expenses = [float(ds.total_expenses) for ds in daily_sales_queryset]
    
    chart.data = [sales, expenses]
    chart.categoryAxis.categoryNames = [str(d) for d in dates]
    
    # Styling
    chart.lines[0].strokeColor = colors.blue
    chart.lines[1].strokeColor = colors.red
    chart.lines[0].strokeWidth = 2
    chart.lines[1].strokeWidth = 2
    
    drawing.add(chart)
    return drawing

def generate_category_pie_chart(category_data):
    """Generate pie chart for category breakdown"""
    drawing = Drawing(300, 300)
    
    pie = Pie()
    pie.x = 50
    pie.y = 50
    pie.width = 200
    pie.height = 200
    
    # Prepare data
    pie.data = [float(item['total']) for item in category_data]
    pie.labels = [item['category__name'] for item in category_data]
    
    # Colors
    colors_list = [colors.blue, colors.red, colors.green, colors.orange, colors.purple, colors.yellow]
    pie.slices.strokeColor = colors.white
    
    for i, color in enumerate(colors_list):
        if i < len(pie.data):
            pie.slices[i].fillColor = color
    
    drawing.add(pie)
    return drawing

def generate_financial_report(report_type, start_date, end_date, name, generated_by):
    """Generate comprehensive financial report"""
    
    # Collect data based on report type
    receipts = Receipt.objects.filter(
        date__gte=start_date,
        date__lte=end_date,
        status='approved'
    )
    
    invoices = Invoice.objects.filter(
        invoice_date__gte=start_date,
        invoice_date__lte=end_date
    )
    
    daily_sales = DailySales.objects.filter(
        date__gte=start_date,
        date__lte=end_date
    )
    
    if report_type == 'income_statement':
        report_data = generate_income_statement_data(receipts, invoices, start_date, end_date)
    elif report_type == 'cash_flow':
        report_data = generate_cash_flow_data(receipts, daily_sales, start_date, end_date)
    elif report_type == 'sales_report':
        report_data = generate_sales_report_data(receipts, invoices, start_date, end_date)
    elif report_type == 'expense_report':
        report_data = generate_expense_report_data(receipts, start_date, end_date)
    elif report_type == 'tax_report':
        report_data = generate_tax_report_data(invoices, receipts, start_date, end_date)
    else:
        report_data = {'error': 'Unknown report type'}
    
    # Create report record
    report = FinancialReport.objects.create(
        name=name,
        report_type=report_type,
        start_date=start_date,
        end_date=end_date,
        generated_by=generated_by,
        report_data=report_data
    )
    
    # Generate PDF
    pdf_buffer = generate_financial_report_pdf(report)
    
    # Save PDF file
    if pdf_buffer:
        from django.core.files.base import ContentFile
        pdf_content = ContentFile(pdf_buffer.getvalue())
        report.pdf_file.save(
            f'financial_report_{report.id}.pdf',
            pdf_content,
            save=True
        )
    
    return report

def generate_income_statement_data(receipts, invoices, start_date, end_date):
    """Generate income statement data"""
    
    # Income
    income_receipts = receipts.filter(receipt_type='income')
    total_income = income_receipts.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    
    income_by_category = income_receipts.values('category__name').annotate(
        total=Sum('amount')
    ).order_by('-total')
    
    # Expenses
    expense_receipts = receipts.filter(receipt_type='expense')
    total_expenses = expense_receipts.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    
    expenses_by_category = expense_receipts.values('category__name').annotate(
        total=Sum('amount')
    ).order_by('-total')
    
    # Net Income
    net_income = total_income - total_expenses
    
    return {
        'period': f"{start_date.strftime('%B %d, %Y')} - {end_date.strftime('%B %d, %Y')}",
        'income': {
            'total': float(total_income),
            'by_category': [
                {'category': item['category__name'], 'amount': float(item['total'])}
                for item in income_by_category
            ]
        },
        'expenses': {
            'total': float(total_expenses),
            'by_category': [
                {'category': item['category__name'], 'amount': float(item['total'])}
                for item in expenses_by_category
            ]
        },
        'net_income': float(net_income),
        'profit_margin': float((net_income / total_income * 100)) if total_income > 0 else 0
    }

def generate_cash_flow_data(receipts, daily_sales, start_date, end_date):
    """Generate cash flow statement data"""
    
    cash_in = receipts.filter(receipt_type='income').aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')
    
    cash_out = receipts.filter(receipt_type='expense').aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')
    
    net_cash_flow = cash_in - cash_out
    
    # Daily cash flow
    daily_cash_flow = []
    for ds in daily_sales:
        daily_cash_flow.append({
            'date': ds.date.strftime('%Y-%m-%d'),
            'cash_in': float(ds.cash_in),
            'cash_out': float(ds.cash_out),
            'net_flow': float(ds.cash_in - ds.cash_out)
        })
    
    return {
        'period': f"{start_date.strftime('%B %d, %Y')} - {end_date.strftime('%B %d, %Y')}",
        'summary': {
            'total_cash_in': float(cash_in),
            'total_cash_out': float(cash_out),
            'net_cash_flow': float(net_cash_flow)
        },
        'daily_breakdown': daily_cash_flow
    }

def generate_sales_report_data(receipts, invoices, start_date, end_date):
    """Generate sales report data"""
    
    # Sales from receipts (actual income)
    sales_receipts = receipts.filter(receipt_type='income')
    total_sales = sales_receipts.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    
    # Invoices issued (not necessarily paid)
    invoiced_amount = invoices.aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
    
    # Sales by customer
    sales_by_customer = sales_receipts.filter(customer__isnull=False).values(
        'customer__name'
    ).annotate(total=Sum('amount')).order_by('-total')[:10]
    
    return {
        'period': f"{start_date.strftime('%B %d, %Y')} - {end_date.strftime('%B %d, %Y')}",
        'summary': {
            'actual_sales': float(total_sales),
            'invoiced_amount': float(invoiced_amount),
            'collection_rate': float((total_sales / invoiced_amount * 100)) if invoiced_amount > 0 else 0
        },
        'top_customers': [
            {'customer': item['customer__name'], 'amount': float(item['total'])}
            for item in sales_by_customer
        ]
    }

def generate_expense_report_data(receipts, start_date, end_date):
    """Generate expense report data"""
    
    expense_receipts = receipts.filter(receipt_type='expense')
    total_expenses = expense_receipts.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    
    # Expenses by category
    expenses_by_category = expense_receipts.values('category__name').annotate(
        total=Sum('amount')
    ).order_by('-total')
    
    # Expenses by vendor
    expenses_by_vendor = expense_receipts.filter(vendor__isnull=False).values(
        'vendor__name'
    ).annotate(total=Sum('amount')).order_by('-total')[:10]
    
    return {
        'period': f"{start_date.strftime('%B %d, %Y')} - {end_date.strftime('%B %d, %Y')}",
        'summary': {
            'total_expenses': float(total_expenses),
            'average_expense': float(total_expenses / expense_receipts.count()) if expense_receipts.count() > 0 else 0
        },
        'by_category': [
            {'category': item['category__name'], 'amount': float(item['total'])}
            for item in expenses_by_category
        ],
        'top_vendors': [
            {'vendor': item['vendor__name'], 'amount': float(item['total'])}
            for item in expenses_by_vendor
        ]
    }

def generate_tax_report_data(invoices, receipts, start_date, end_date):
    """Generate tax report data"""
    
    # Tax collected from invoices
    tax_collected = invoices.aggregate(total=Sum('tax_amount'))['total'] or Decimal('0.00')
    
    # Taxable income
    taxable_income = receipts.filter(receipt_type='income').aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')
    
    # Deductible expenses (assuming business expenses are deductible)
    deductible_expenses = receipts.filter(receipt_type='expense').aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')
    
    return {
        'period': f"{start_date.strftime('%B %d, %Y')} - {end_date.strftime('%B %d, %Y')}",
        'summary': {
            'tax_collected': float(tax_collected),
            'taxable_income': float(taxable_income),
            'deductible_expenses': float(deductible_expenses),
            'net_taxable_income': float(taxable_income - deductible_expenses)
        }
    }

def generate_financial_report_pdf(report):
    """Generate PDF for financial report"""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1*inch)
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'ReportTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.darkblue,
        alignment=TA_CENTER,
        spaceAfter=30
    )
    
    story = []
    
    # Title
    story.append(Paragraph(f"{report.get_report_type_display()}", title_style))
    story.append(Paragraph(f"Period: {report.start_date} to {report.end_date}", styles['Normal']))
    story.append(Paragraph(f"Generated: {report.generated_at.strftime('%B %d, %Y at %I:%M %p')}", styles['Normal']))
    story.append(Spacer(1, 30))
    
    # Report content based on type
    data = report.report_data
    
    if report.report_type == 'income_statement':
        story.extend(build_income_statement_pdf_content(data, styles))
    elif report.report_type == 'cash_flow':
        story.extend(build_cash_flow_pdf_content(data, styles))
    elif report.report_type == 'sales_report':
        story.extend(build_sales_report_pdf_content(data, styles))
    elif report.report_type == 'expense_report':
        story.extend(build_expense_report_pdf_content(data, styles))
    elif report.report_type == 'tax_report':
        story.extend(build_tax_report_pdf_content(data, styles))
    
    doc.build(story)
    buffer.seek(0)
    return buffer

def build_income_statement_pdf_content(data, styles):
    """Build income statement PDF content"""
    content = []
    
    # Income section
    content.append(Paragraph("INCOME", styles['Heading2']))
    
    income_data = [['Category', 'Amount']]
    for item in data['income']['by_category']:
        income_data.append([item['category'], f"${item['amount']:,.2f}"])
    income_data.append(['TOTAL INCOME', f"${data['income']['total']:,.2f}"])
    
    income_table = Table(income_data, colWidths=[3*inch, 2*inch])
    income_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.lightblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('LINEBELOW', (0, -2), (-1, -2), 2, colors.black),
    ]))
    
    content.append(income_table)
    content.append(Spacer(1, 20))
    
    # Expenses section
    content.append(Paragraph("EXPENSES", styles['Heading2']))
    
    expense_data = [['Category', 'Amount']]
    for item in data['expenses']['by_category']:
        expense_data.append([item['category'], f"${item['amount']:,.2f}"])
    expense_data.append(['TOTAL EXPENSES', f"${data['expenses']['total']:,.2f}"])
    
    expense_table = Table(expense_data, colWidths=[3*inch, 2*inch])
    expense_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.lightcoral),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('LINEBELOW', (0, -2), (-1, -2), 2, colors.black),
    ]))
    
    content.append(expense_table)
    content.append(Spacer(1, 20))
    
    # Net income
    net_income_data = [
        ['NET INCOME', f"${data['net_income']:,.2f}"],
        ['PROFIT MARGIN', f"{data['profit_margin']:.1f}%"]
    ]
    
    net_table = Table(net_income_data, colWidths=[3*inch, 2*inch])
    net_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.lightgreen),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 12),
        ('GRID', (0, 0), (-1, -1), 2, colors.black),
    ]))
    
    content.append(net_table)
    
    return content

def build_cash_flow_pdf_content(data, styles):
    """Build cash flow PDF content"""
    content = []
    
    # Summary
    content.append(Paragraph("CASH FLOW SUMMARY", styles['Heading2']))
    
    summary_data = [
        ['Total Cash In', f"${data['summary']['total_cash_in']:,.2f}"],
        ['Total Cash Out', f"${data['summary']['total_cash_out']:,.2f}"],
        ['Net Cash Flow', f"${data['summary']['net_cash_flow']:,.2f}"]
    ]
    
    summary_table = Table(summary_data, colWidths=[3*inch, 2*inch])
    summary_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    
    content.append(summary_table)
    content.append(Spacer(1, 30))
    
    # Daily breakdown (show first 15 days to avoid overcrowding)
    if data['daily_breakdown']:
        content.append(Paragraph("DAILY CASH FLOW (First 15 Days)", styles['Heading2']))
        
        daily_data = [['Date', 'Cash In', 'Cash Out', 'Net Flow']]
        for item in data['daily_breakdown'][:15]:
            daily_data.append([
                item['date'],
                f"${item['cash_in']:,.2f}",
                f"${item['cash_out']:,.2f}",
                f"${item['net_flow']:,.2f}"
            ])
        
        daily_table = Table(daily_data, colWidths=[1.5*inch, 1.5*inch, 1.5*inch, 1.5*inch])
        daily_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightblue),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('ALIGN', (1, 1), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        
        content.append(daily_table)
    
    return content

def build_sales_report_pdf_content(data, styles):
    """Build sales report PDF content"""
    content = []
    
    # Summary
    content.append(Paragraph("SALES SUMMARY", styles['Heading2']))
    
    summary_data = [
        ['Actual Sales', f"${data['summary']['actual_sales']:,.2f}"],
        ['Invoiced Amount', f"${data['summary']['invoiced_amount']:,.2f}"],
        ['Collection Rate', f"{data['summary']['collection_rate']:.1f}%"]
    ]
    
    summary_table = Table(summary_data, colWidths=[3*inch, 2*inch])
    summary_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    
    content.append(summary_table)
    content.append(Spacer(1, 30))
    
    # Top customers
    if data['top_customers']:
        content.append(Paragraph("TOP CUSTOMERS", styles['Heading2']))
        
        customer_data = [['Customer', 'Sales Amount']]
        for item in data['top_customers']:
            customer_data.append([item['customer'], f"${item['amount']:,.2f}"])
        
        customer_table = Table(customer_data, colWidths=[3*inch, 2*inch])
        customer_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgreen),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        
        content.append(customer_table)
    
    return content

def build_expense_report_pdf_content(data, styles):
    """Build expense report PDF content"""
    content = []
    
    # Summary
    content.append(Paragraph("EXPENSE SUMMARY", styles['Heading2']))
    
    summary_data = [
        ['Total Expenses', f"${data['summary']['total_expenses']:,.2f}"],
        ['Average Expense', f"${data['summary']['average_expense']:,.2f}"]
    ]
    
    summary_table = Table(summary_data, colWidths=[3*inch, 2*inch])
    summary_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    
    content.append(summary_table)
    content.append(Spacer(1, 30))
    
    # Expenses by category
    content.append(Paragraph("EXPENSES BY CATEGORY", styles['Heading2']))
    
    category_data = [['Category', 'Amount']]
    for item in data['by_category']:
        category_data.append([item['category'], f"${item['amount']:,.2f}"])
    
    category_table = Table(category_data, colWidths=[3*inch, 2*inch])
    category_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.lightcoral),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    
    content.append(category_table)
    
    return content

def build_tax_report_pdf_content(data, styles):
    """Build tax report PDF content"""
    content = []
    
    content.append(Paragraph("TAX SUMMARY", styles['Heading2']))
    
    tax_data = [
        ['Tax Collected', f"${data['summary']['tax_collected']:,.2f}"],
        ['Taxable Income', f"${data['summary']['taxable_income']:,.2f}"],
        ['Deductible Expenses', f"${data['summary']['deductible_expenses']:,.2f}"],
        ['Net Taxable Income', f"${data['summary']['net_taxable_income']:,.2f}"]
    ]
    
    tax_table = Table(tax_data, colWidths=[3*inch, 2*inch])
    tax_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('BACKGROUND', (0, -1), (-1, -1), colors.lightyellow),
    ]))
    
    content.append(tax_table)
    
    return content