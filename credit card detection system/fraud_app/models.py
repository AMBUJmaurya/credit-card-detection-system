from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Transaction(models.Model):
    """Model to store credit card transaction data"""
    
    # Transaction details
    transaction_id = models.CharField(max_length=100, unique=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    merchant_name = models.CharField(max_length=200)
    merchant_category = models.CharField(max_length=100)
    
    # Card details (anonymized)
    card_number_hash = models.CharField(max_length=64)  # SHA-256 hash
    card_type = models.CharField(max_length=50)
    
    # Location and time
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    country = models.CharField(max_length=100)
    transaction_date = models.DateTimeField()
    
    # Additional features for ML
    distance_from_home = models.FloatField(null=True, blank=True)
    distance_from_last_transaction = models.FloatField(null=True, blank=True)
    ratio_to_median_purchase_price = models.FloatField(null=True, blank=True)
    repeat_retailer = models.BooleanField(default=False)
    used_chip = models.BooleanField(default=False)
    used_pin_number = models.BooleanField(default=False)
    online_order = models.BooleanField(default=False)
    
    # Fraud detection results
    is_fraud = models.BooleanField(default=False)
    fraud_probability = models.FloatField(null=True, blank=True)
    ml_model_used = models.CharField(max_length=100, null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    
    class Meta:
        ordering = ['-transaction_date']
        indexes = [
            models.Index(fields=['transaction_date']),
            models.Index(fields=['is_fraud']),
            models.Index(fields=['card_number_hash']),
        ]
    
    def __str__(self):
        return f"Transaction {self.transaction_id} - {self.amount}"


class FraudDetectionModel(models.Model):
    """Model to store trained ML models"""
    
    name = models.CharField(max_length=100)
    model_type = models.CharField(max_length=50)  # RandomForest, LogisticRegression, etc.
    model_file = models.FileField(upload_to='ml_models/')
    accuracy = models.FloatField()
    precision = models.FloatField()
    recall = models.FloatField()
    f1_score = models.FloatField()
    
    # Training metadata
    training_date = models.DateTimeField(auto_now_add=True)
    training_samples = models.IntegerField()
    features_used = models.JSONField()
    
    # Model status
    is_active = models.BooleanField(default=False)
    version = models.CharField(max_length=20)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-training_date']
    
    def __str__(self):
        return f"{self.name} v{self.version}"


class DetectionResult(models.Model):
    """Model to store individual fraud detection results"""
    
    transaction = models.ForeignKey(Transaction, on_delete=models.CASCADE)
    model_used = models.ForeignKey(FraudDetectionModel, on_delete=models.CASCADE)
    
    # Prediction results
    predicted_fraud = models.BooleanField()
    confidence_score = models.FloatField()
    feature_importance = models.JSONField(null=True, blank=True)
    
    # Processing metadata
    processing_time = models.FloatField()  # in seconds
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Detection for {self.transaction.transaction_id}"


class Dataset(models.Model):
    """Model to store uploaded datasets"""
    
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    file = models.FileField(upload_to='datasets/')
    file_size = models.BigIntegerField()
    
    # Dataset metadata
    total_records = models.IntegerField()
    fraud_count = models.IntegerField()
    legitimate_count = models.IntegerField()
    fraud_percentage = models.FloatField()
    
    # Upload metadata
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_processed = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return self.name 