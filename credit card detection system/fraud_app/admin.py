from django.contrib import admin
from django.utils.html import format_html
from .models import Transaction, FraudDetectionModel, DetectionResult, Dataset


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('transaction_id', 'amount', 'merchant_name', 'card_type', 'city', 'is_fraud', 'fraud_probability', 'transaction_date', 'uploaded_by')
    list_filter = ('is_fraud', 'card_type', 'merchant_category', 'country', 'transaction_date', 'uploaded_by')
    search_fields = ('transaction_id', 'merchant_name', 'city', 'state')
    readonly_fields = ('transaction_id', 'card_number_hash', 'created_at', 'updated_at')
    date_hierarchy = 'transaction_date'
    
    fieldsets = (
        ('Transaction Details', {
            'fields': ('transaction_id', 'amount', 'merchant_name', 'merchant_category', 'transaction_date')
        }),
        ('Card Information', {
            'fields': ('card_number_hash', 'card_type')
        }),
        ('Location', {
            'fields': ('city', 'state', 'country')
        }),
        ('Additional Features', {
            'fields': ('distance_from_home', 'distance_from_last_transaction', 'ratio_to_median_purchase_price')
        }),
        ('Transaction Characteristics', {
            'fields': ('repeat_retailer', 'used_chip', 'used_pin_number', 'online_order')
        }),
        ('Fraud Detection Results', {
            'fields': ('is_fraud', 'fraud_probability', 'ml_model_used')
        }),
        ('Metadata', {
            'fields': ('uploaded_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('uploaded_by')
    
    def fraud_status(self, obj):
        if obj.is_fraud:
            return format_html('<span style="color: red;">⚠️ FRAUD</span>')
        else:
            return format_html('<span style="color: green;">✅ LEGITIMATE</span>')
    fraud_status.short_description = 'Fraud Status'


@admin.register(FraudDetectionModel)
class FraudDetectionModelAdmin(admin.ModelAdmin):
    list_display = ('name', 'model_type', 'version', 'accuracy', 'precision', 'recall', 'f1_score', 'is_active', 'training_date')
    list_filter = ('model_type', 'is_active', 'training_date')
    search_fields = ('name', 'version')
    readonly_fields = ('training_date', 'created_at', 'updated_at')
    date_hierarchy = 'training_date'
    
    fieldsets = (
        ('Model Information', {
            'fields': ('name', 'model_type', 'version', 'model_file')
        }),
        ('Performance Metrics', {
            'fields': ('accuracy', 'precision', 'recall', 'f1_score')
        }),
        ('Training Information', {
            'fields': ('training_samples', 'features_used', 'training_date')
        }),
        ('Model Status', {
            'fields': ('is_active',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        if obj.is_active:
            # Deactivate all other models
            FraudDetectionModel.objects.exclude(id=obj.id).update(is_active=False)
        super().save_model(request, obj, form, change)


@admin.register(DetectionResult)
class DetectionResultAdmin(admin.ModelAdmin):
    list_display = ('transaction', 'model_used', 'predicted_fraud', 'confidence_score', 'processing_time', 'created_at')
    list_filter = ('predicted_fraud', 'model_used', 'created_at')
    search_fields = ('transaction__transaction_id', 'model_used__name')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Detection Information', {
            'fields': ('transaction', 'model_used', 'predicted_fraud', 'confidence_score')
        }),
        ('Processing Details', {
            'fields': ('processing_time', 'feature_importance')
        }),
        ('Metadata', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('transaction', 'model_used')


@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):
    list_display = ('name', 'total_records', 'fraud_count', 'fraud_percentage', 'file_size', 'uploaded_by', 'uploaded_at', 'is_processed')
    list_filter = ('is_processed', 'uploaded_at', 'uploaded_by')
    search_fields = ('name', 'description')
    readonly_fields = ('file_size', 'total_records', 'fraud_count', 'legitimate_count', 'fraud_percentage', 'uploaded_at')
    date_hierarchy = 'uploaded_at'
    
    fieldsets = (
        ('Dataset Information', {
            'fields': ('name', 'description', 'file')
        }),
        ('Dataset Statistics', {
            'fields': ('total_records', 'fraud_count', 'legitimate_count', 'fraud_percentage', 'file_size')
        }),
        ('Upload Information', {
            'fields': ('uploaded_by', 'uploaded_at', 'is_processed')
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('uploaded_by')


# Customize admin site
admin.site.site_header = "FraudGuard Admin"
admin.site.site_title = "FraudGuard Admin Portal"
admin.site.index_title = "Welcome to FraudGuard Administration" 