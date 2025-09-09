from django.urls import path
from . import views

app_name = 'finance'

urlpatterns = [
    # Main dashboard
    path('', views.finance_dashboard, name='dashboard'),
    
    # Invoice URLs
    path('invoices/', views.invoice_list, name='invoice_list'),
    path('invoices/create/', views.invoice_create, name='invoice_create'),
    path('invoices/<int:pk>/', views.invoice_detail, name='invoice_detail'),
    path('invoices/<int:pk>/edit/', views.invoice_edit, name='invoice_edit'),
    path('invoices/<int:pk>/pdf/', views.invoice_pdf, name='invoice_pdf'),
    
    # Receipt URLs
    path('receipts/', views.receipt_list, name='receipt_list'),
    path('receipts/create/', views.receipt_create, name='receipt_create'),
    path('receipts/<int:pk>/', views.receipt_detail, name='receipt_detail'),
    path('receipts/<int:pk>/approve/', views.receipt_approve, name='receipt_approve'),
    
    # Daily Sales URLs
    path('daily-sales/', views.daily_sales_view, name='daily_sales'),
    path('daily-sales/update/', views.update_daily_sales_view, name='update_daily_sales'),
    
    # Reports URLs
    path('reports/', views.reports_dashboard, name='reports_dashboard'),
    path('reports/generate/', views.generate_report, name='generate_report'),
    path('reports/<int:pk>/', views.report_detail, name='report_detail'),
    
    # Customer and Vendor URLs
    path('customers/', views.customer_list, name='customer_list'),
    path('customers/create/', views.customer_create, name='customer_create'),
    
    # API URLs for AJAX
    path('api/chart-data/', views.chart_data_api, name='chart_data_api'),
    path('api/dashboard-stats/', views.dashboard_stats_api, name='dashboard_stats_api'),
    path('api/financial-summary/', views.financial_summary_api, name='financial_summary_api'),
]