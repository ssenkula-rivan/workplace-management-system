from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse, Http404
from django.db.models import Q, Count, Sum
from django.core.paginator import Paginator
from django.utils import timezone
from django.conf import settings
from datetime import datetime, timedelta
import json
import os
import mimetypes
from PIL import Image
import fitz  # PyMuPDF for PDF processing

from .models import PDFDocument, PDFConversionJob, PDFViewLog, PDFFolder, PDFShareLink
from .forms import PDFUploadForm, PDFConversionForm, PDFFolderForm, PDFShareForm
from .utils import convert_to_pdf, generate_pdf_thumbnail, extract_pdf_metadata

@login_required
def pdf_dashboard(request):
    """Main PDF management dashboard"""
    
    # Get user's PDF statistics
    user_pdfs = PDFDocument.objects.filter(uploaded_by=request.user)
    
    stats = {
        'total_pdfs': user_pdfs.count(),
        'recent_uploads': user_pdfs.filter(created_at__gte=timezone.now() - timedelta(days=7)).count(),
        'total_size': user_pdfs.aggregate(total=Sum('file_size'))['total'] or 0,
        'by_type': user_pdfs.values('pdf_type').annotate(count=Count('id')),
    }
    
    # Recent PDFs
    recent_pdfs = user_pdfs.order_by('-created_at')[:5]
    
    # Recent conversions
    recent_conversions = PDFConversionJob.objects.filter(
        requested_by=request.user
    ).order_by('-created_at')[:5]
    
    # Most viewed PDFs
    popular_pdfs = user_pdfs.annotate(
        view_count=Count('view_logs')
    ).order_by('-view_count')[:5]
    
    # Folders
    folders = PDFFolder.objects.filter(created_by=request.user, parent__isnull=True)
    
    context = {
        'stats': stats,
        'recent_pdfs': recent_pdfs,
        'recent_conversions': recent_conversions,
        'popular_pdfs': popular_pdfs,
        'folders': folders,
    }
    
    return render(request, 'pdf_manager/dashboard.html', context)

@login_required
def pdf_list(request):
    """List all PDFs with search and filtering"""
    
    pdfs = PDFDocument.objects.filter(
        Q(uploaded_by=request.user) | 
        Q(is_public=True) |
        Q(allowed_users=request.user)
    ).distinct()
    
    # Search
    search = request.GET.get('search')
    if search:
        pdfs = pdfs.filter(
            Q(title__icontains=search) |
            Q(description__icontains=search) |
            Q(tags__icontains=search) |
            Q(original_filename__icontains=search)
        )
    
    # Filter by type
    pdf_type = request.GET.get('type')
    if pdf_type:
        pdfs = pdfs.filter(pdf_type=pdf_type)
    
    # Filter by folder
    folder_id = request.GET.get('folder')
    if folder_id:
        pdfs = pdfs.filter(folder_id=folder_id)
    
    # Filter by date range
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    if date_from:
        pdfs = pdfs.filter(created_at__gte=date_from)
    if date_to:
        pdfs = pdfs.filter(created_at__lte=date_to)
    
    # Sorting
    sort_by = request.GET.get('sort', '-created_at')
    pdfs = pdfs.order_by(sort_by)
    
    # Pagination
    paginator = Paginator(pdfs, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get filter options
    pdf_types = PDFDocument.PDF_TYPES
    folders = PDFFolder.objects.filter(
        Q(created_by=request.user) | Q(is_public=True)
    ).distinct()
    
    context = {
        'page_obj': page_obj,
        'pdf_types': pdf_types,
        'folders': folders,
        'search': search,
        'pdf_type': pdf_type,
        'folder_id': folder_id,
        'date_from': date_from,
        'date_to': date_to,
        'sort_by': sort_by,
    }
    
    return render(request, 'pdf_manager/pdf_list.html', context)

@login_required
def pdf_upload(request):
    """Upload new PDF or convert document to PDF"""
    
    if request.method == 'POST':
        if 'pdf_upload' in request.POST:
            # Direct PDF upload
            form = PDFUploadForm(request.POST, request.FILES)
            if form.is_valid():
                pdf_doc = form.save(commit=False)
                pdf_doc.uploaded_by = request.user
                pdf_doc.original_filename = request.FILES['file_path'].name
                pdf_doc.file_size = request.FILES['file_path'].size
                pdf_doc.save()
                
                # Process PDF metadata
                try:
                    metadata = extract_pdf_metadata(pdf_doc.file_path.path)
                    pdf_doc.page_count = metadata.get('page_count', 0)
                    
                    # Generate thumbnail
                    thumbnail_path = generate_pdf_thumbnail(pdf_doc.file_path.path)
                    if thumbnail_path:
                        pdf_doc.thumbnail = thumbnail_path
                    
                    pdf_doc.status = 'ready'
                    pdf_doc.save()
                    
                except Exception as e:
                    pdf_doc.status = 'error'
                    pdf_doc.save()
                    messages.error(request, f'Error processing PDF: {e}')
                
                messages.success(request, f'PDF "{pdf_doc.title}" uploaded successfully!')
                return redirect('pdf_manager:pdf_detail', uuid=pdf_doc.uuid)
        
        elif 'convert_upload' in request.POST:
            # Document conversion
            conversion_form = PDFConversionForm(request.POST, request.FILES)
            if conversion_form.is_valid():
                job = conversion_form.save(commit=False)
                job.requested_by = request.user
                job.source_filename = request.FILES['source_file'].name
                job.save()
                
                # Queue conversion job
                try:
                    result_pdf = convert_to_pdf(job)
                    if result_pdf:
                        job.result_pdf = result_pdf
                        job.status = 'completed'
                        job.completed_at = timezone.now()
                        messages.success(request, 'Document converted to PDF successfully!')
                    else:
                        job.status = 'failed'
                        job.error_message = 'Conversion failed'
                        messages.error(request, 'Document conversion failed')
                    
                    job.save()
                    
                except Exception as e:
                    job.status = 'failed'
                    job.error_message = str(e)
                    job.save()
                    messages.error(request, f'Conversion error: {e}')
                
                return redirect('pdf_manager:conversion_status', uuid=job.uuid)
    
    else:
        form = PDFUploadForm()
        conversion_form = PDFConversionForm()
    
    # Get folders for organization
    folders = PDFFolder.objects.filter(
        Q(created_by=request.user) | Q(is_public=True)
    ).distinct()
    
    context = {
        'form': form,
        'conversion_form': conversion_form,
        'folders': folders,
    }
    
    return render(request, 'pdf_manager/pdf_upload.html', context)

@login_required
def pdf_detail(request, uuid):
    """View PDF details"""
    
    pdf_doc = get_object_or_404(PDFDocument, uuid=uuid)
    
    # Check access permissions
    if not pdf_doc.can_access(request.user):
        raise Http404("PDF not found or access denied")
    
    # Log the view
    PDFViewLog.objects.create(
        pdf_document=pdf_doc,
        viewed_by=request.user,
        ip_address=request.META.get('REMOTE_ADDR'),
        user_agent=request.META.get('HTTP_USER_AGENT', '')
    )
    
    # Get view statistics
    view_stats = {
        'total_views': pdf_doc.view_logs.count(),
        'unique_viewers': pdf_doc.view_logs.values('viewed_by').distinct().count(),
        'recent_views': pdf_doc.view_logs.order_by('-viewed_at')[:10],
    }
    
    # Get share links
    share_links = pdf_doc.share_links.filter(is_active=True)
    
    context = {
        'pdf_doc': pdf_doc,
        'view_stats': view_stats,
        'share_links': share_links,
    }
    
    return render(request, 'pdf_manager/pdf_detail.html', context)

@login_required
def pdf_view(request, uuid):
    """View PDF in browser"""
    
    pdf_doc = get_object_or_404(PDFDocument, uuid=uuid)
    
    if not pdf_doc.can_access(request.user):
        raise Http404("PDF not found or access denied")
    
    # Log the view
    PDFViewLog.objects.create(
        pdf_document=pdf_doc,
        viewed_by=request.user,
        ip_address=request.META.get('REMOTE_ADDR')
    )
    
    response = HttpResponse(pdf_doc.file_path.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="{pdf_doc.original_filename}"'
    
    return response

@login_required
def pdf_download(request, uuid):
    """Download PDF file"""
    
    pdf_doc = get_object_or_404(PDFDocument, uuid=uuid)
    
    if not pdf_doc.can_access(request.user):
        raise Http404("PDF not found or access denied")
    
    # Log the view/download
    PDFViewLog.objects.create(
        pdf_document=pdf_doc,
        viewed_by=request.user,
        ip_address=request.META.get('REMOTE_ADDR')
    )
    
    response = HttpResponse(pdf_doc.file_path.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{pdf_doc.original_filename}"'
    
    return response

@login_required
def pdf_search(request):
    """Advanced PDF search functionality"""
    
    query = request.GET.get('q', '')
    results = []
    
    if query:
        # Search in multiple fields
        pdfs = PDFDocument.objects.filter(
            Q(uploaded_by=request.user) | 
            Q(is_public=True) |
            Q(allowed_users=request.user)
        ).filter(
            Q(title__icontains=query) |
            Q(description__icontains=query) |
            Q(tags__icontains=query) |
            Q(original_filename__icontains=query)
        ).distinct()
        
        # TODO: Add full-text search in PDF content using tools like Elasticsearch
        results = pdfs[:20]  # Limit results
    
    context = {
        'query': query,
        'results': results,
        'result_count': len(results),
    }
    
    return render(request, 'pdf_manager/pdf_search.html', context)

@login_required
def generate_reports(request):
    """Generate various reports (PDF/Excel format)"""
    
    if request.method == 'POST':
        report_type = request.POST.get('report_type')
        
        if report_type == 'usage_summary':
            # Generate usage summary report
            from .utils import generate_usage_report
            report_pdf = generate_usage_report(request.user)
            
            response = HttpResponse(report_pdf, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="usage_report_{timezone.now().strftime("%Y%m%d")}.pdf"'
            return response
        
        elif report_type == 'document_inventory':
            # Generate document inventory
            from .utils import generate_inventory_report
            report_excel = generate_inventory_report(request.user)
            
            response = HttpResponse(
                report_excel, 
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = f'attachment; filename="inventory_{timezone.now().strftime("%Y%m%d")}.xlsx"'
            return response
    
    # Get report statistics
    stats = {
        'total_documents': PDFDocument.objects.filter(uploaded_by=request.user).count(),
        'total_views': PDFViewLog.objects.filter(pdf_document__uploaded_by=request.user).count(),
        'total_conversions': PDFConversionJob.objects.filter(requested_by=request.user).count(),
        'storage_used': PDFDocument.objects.filter(uploaded_by=request.user).aggregate(
            total=Sum('file_size')
        )['total'] or 0,
    }
    
    context = {
        'stats': stats,
    }
    
    return render(request, 'pdf_manager/generate_reports.html', context)

# API Endpoints for AJAX functionality
@login_required
def pdf_analytics_api(request):
    """API endpoint for PDF analytics data"""
    
    # Get date range
    days = int(request.GET.get('days', 30))
    start_date = timezone.now() - timedelta(days=days)
    
    # View analytics
    daily_views = PDFViewLog.objects.filter(
        pdf_document__uploaded_by=request.user,
        viewed_at__gte=start_date
    ).extra({
        'date': 'DATE(viewed_at)'
    }).values('date').annotate(
        views=Count('id')
    ).order_by('date')
    
    # Upload analytics
    daily_uploads = PDFDocument.objects.filter(
        uploaded_by=request.user,
        created_at__gte=start_date
    ).extra({
        'date': 'DATE(created_at)'
    }).values('date').annotate(
        uploads=Count('id')
    ).order_by('date')
    
    # Document type distribution
    type_distribution = PDFDocument.objects.filter(
        uploaded_by=request.user
    ).values('pdf_type').annotate(
        count=Count('id')
    ).order_by('-count')
    
    data = {
        'daily_views': list(daily_views),
        'daily_uploads': list(daily_uploads),
        'type_distribution': list(type_distribution),
    }
    
    return JsonResponse(data)

def shared_pdf(request, uuid):
    """Public access to shared PDF"""
    
    share_link = get_object_or_404(PDFShareLink, uuid=uuid)
    
    if share_link.is_expired():
        return render(request, 'pdf_manager/share_expired.html')
    
    # Check password if protected
    if share_link.password_protected:
        password = request.POST.get('password') or request.GET.get('password')
        if not password or not share_link.check_password(password):
            return render(request, 'pdf_manager/share_password.html', {'share_link': share_link})
    
    # Increment download count
    share_link.download_count += 1
    share_link.save()
    
    pdf_doc = share_link.pdf_document
    response = HttpResponse(pdf_doc.file_path.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="{pdf_doc.original_filename}"'
    
    return response