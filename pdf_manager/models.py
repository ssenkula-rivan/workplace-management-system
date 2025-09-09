from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
import os
import uuid

class PDFDocument(models.Model):
    """Centralized PDF document management"""
    
    PDF_TYPES = [
        ('invoice', 'Invoice'),
        ('receipt', 'Receipt'), 
        ('report', 'Report'),
        ('uploaded', 'Uploaded Document'),
        ('converted', 'Converted Document'),
    ]
    
    STATUS_CHOICES = [
        ('processing', 'Processing'),
        ('ready', 'Ready'),
        ('error', 'Error'),
        ('archived', 'Archived'),
    ]
    
    # Document identification
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    pdf_type = models.CharField(max_length=20, choices=PDF_TYPES)
    
    # File information
    file_path = models.FileField(upload_to='pdfs/%Y/%m/')
    original_filename = models.CharField(max_length=255)
    file_size = models.IntegerField(default=0)  # in bytes
    
    # PDF metadata
    page_count = models.IntegerField(default=0)
    thumbnail = models.ImageField(upload_to='pdf_thumbnails/', blank=True, null=True)
    
    # Status and tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='processing')
    
    # Relationships
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='uploaded_pdfs')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Access control
    is_public = models.BooleanField(default=False)
    allowed_users = models.ManyToManyField(User, blank=True, related_name='accessible_pdfs')
    
    # Search and categorization
    tags = models.CharField(max_length=500, blank=True, help_text="Comma-separated tags")
    
    # Related documents (optional linking to invoices, receipts, etc.)
    related_invoice = models.ForeignKey('finance.Invoice', on_delete=models.SET_NULL, null=True, blank=True)
    related_receipt = models.ForeignKey('finance.Receipt', on_delete=models.SET_NULL, null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['pdf_type', 'status']),
            models.Index(fields=['uploaded_by', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.title} ({self.get_pdf_type_display()})"
    
    def get_absolute_url(self):
        return reverse('pdf_manager:pdf_detail', kwargs={'uuid': self.uuid})
    
    @property
    def file_size_mb(self):
        """Return file size in MB"""
        return round(self.file_size / (1024 * 1024), 2)
    
    @property
    def download_url(self):
        return reverse('pdf_manager:pdf_download', kwargs={'uuid': self.uuid})
    
    @property
    def view_url(self):
        return reverse('pdf_manager:pdf_view', kwargs={'uuid': self.uuid})
    
    def get_tags_list(self):
        """Return tags as a list"""
        return [tag.strip() for tag in self.tags.split(',') if tag.strip()]
    
    def can_access(self, user):
        """Check if user can access this PDF"""
        if self.is_public or self.uploaded_by == user:
            return True
        return self.allowed_users.filter(id=user.id).exists()

class PDFConversionJob(models.Model):
    """Track PDF conversion jobs"""
    
    CONVERSION_TYPES = [
        ('doc_to_pdf', 'Document to PDF'),
        ('image_to_pdf', 'Image to PDF'),
        ('html_to_pdf', 'HTML to PDF'),
        ('excel_to_pdf', 'Excel to PDF'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    conversion_type = models.CharField(max_length=20, choices=CONVERSION_TYPES)
    
    # Source file
    source_file = models.FileField(upload_to='conversions/source/')
    source_filename = models.CharField(max_length=255)
    
    # Result
    result_pdf = models.ForeignKey(PDFDocument, on_delete=models.CASCADE, null=True, blank=True)
    
    # Status tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    error_message = models.TextField(blank=True)
    
    # User and timestamps
    requested_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Convert {self.source_filename} ({self.get_status_display()})"

class PDFViewLog(models.Model):
    """Track PDF views for analytics"""
    
    pdf_document = models.ForeignKey(PDFDocument, on_delete=models.CASCADE, related_name='view_logs')
    viewed_by = models.ForeignKey(User, on_delete=models.CASCADE)
    viewed_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-viewed_at']
    
    def __str__(self):
        return f"{self.pdf_document.title} viewed by {self.viewed_by.username}"

class PDFFolder(models.Model):
    """Organize PDFs into folders"""
    
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Access control
    is_public = models.BooleanField(default=False)
    allowed_users = models.ManyToManyField(User, blank=True, related_name='accessible_folders')
    
    class Meta:
        ordering = ['name']
        unique_together = ('name', 'parent', 'created_by')
    
    def __str__(self):
        if self.parent:
            return f"{self.parent.name} / {self.name}"
        return self.name
    
    def get_full_path(self):
        """Get full folder path"""
        path = [self.name]
        parent = self.parent
        while parent:
            path.insert(0, parent.name)
            parent = parent.parent
        return " / ".join(path)
    
    def get_pdf_count(self):
        """Get number of PDFs in this folder"""
        return self.pdf_documents.count()

# Add folder relationship to PDFDocument
PDFDocument.add_to_class('folder', models.ForeignKey(PDFFolder, on_delete=models.SET_NULL, null=True, blank=True, related_name='pdf_documents'))

class PDFShareLink(models.Model):
    """Generate shareable links for PDFs"""
    
    pdf_document = models.ForeignKey(PDFDocument, on_delete=models.CASCADE, related_name='share_links')
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    
    # Share settings
    expires_at = models.DateTimeField(null=True, blank=True)
    max_downloads = models.IntegerField(null=True, blank=True)
    download_count = models.IntegerField(default=0)
    
    # Security
    password_protected = models.BooleanField(default=False)
    password_hash = models.CharField(max_length=128, blank=True)
    
    # Tracking
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Share link for {self.pdf_document.title}"
    
    @property
    def share_url(self):
        return reverse('pdf_manager:shared_pdf', kwargs={'uuid': self.uuid})
    
    def is_expired(self):
        """Check if share link is expired"""
        from django.utils import timezone
        if self.expires_at and timezone.now() > self.expires_at:
            return True
        if self.max_downloads and self.download_count >= self.max_downloads:
            return True
        return not self.is_active
    
    def can_download(self):
        """Check if PDF can still be downloaded via this link"""
        return not self.is_expired()