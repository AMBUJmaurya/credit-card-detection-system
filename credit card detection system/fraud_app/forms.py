from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Transaction, Dataset


class UserRegistrationForm(UserCreationForm):
    """Form for user registration"""
    email = forms.EmailField(required=True)
    
    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')


class DatasetUploadForm(forms.ModelForm):
    """Form for uploading transaction datasets"""
    
    class Meta:
        model = Dataset
        fields = ['name', 'description', 'file']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
        }
    
    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            # Check file extension
            if not file.name.endswith(('.csv', '.xlsx', '.xls')):
                raise forms.ValidationError("Please upload a CSV or Excel file.")
            
            # Check file size (10MB limit)
            if file.size > 10 * 1024 * 1024:
                raise forms.ValidationError("File size must be less than 10MB.")
        
        return file


class SingleTransactionForm(forms.Form):
    """Form for single transaction fraud detection"""
    
    # Transaction details
    amount = forms.DecimalField(
        max_digits=10, 
        decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter transaction amount'})
    )
    merchant_name = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Merchant name'})
    )
    merchant_category = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Merchant category'})
    )
    
    # Card details
    card_type = forms.ChoiceField(
        choices=[
            ('visa', 'Visa'),
            ('mastercard', 'Mastercard'),
            ('amex', 'American Express'),
            ('discover', 'Discover'),
            ('other', 'Other'),
        ],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    # Location
    city = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'City'})
    )
    state = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'State'})
    )
    country = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Country'})
    )
    
    # Transaction date
    transaction_date = forms.DateTimeField(
        widget=forms.DateTimeInput(
            attrs={'class': 'form-control', 'type': 'datetime-local'},
            format='%Y-%m-%dT%H:%M'
        ),
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S']
    )
    
    # Additional features
    distance_from_home = forms.FloatField(
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Distance from home (miles)'})
    )
    distance_from_last_transaction = forms.FloatField(
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Distance from last transaction (miles)'})
    )
    ratio_to_median_purchase_price = forms.FloatField(
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Ratio to median purchase price'})
    )
    
    # Transaction characteristics
    repeat_retailer = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    used_chip = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    used_pin_number = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    online_order = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )


class BulkTransactionUploadForm(forms.Form):
    """Form for bulk transaction upload"""
    
    file = forms.FileField(
        widget=forms.FileInput(attrs={'class': 'form-control'}),
        help_text="Upload a CSV file with transaction data"
    )
    
    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            if not file.name.endswith('.csv'):
                raise forms.ValidationError("Please upload a CSV file.")
            
            if file.size > 50 * 1024 * 1024:  # 50MB limit for bulk upload
                raise forms.ValidationError("File size must be less than 50MB.")
        
        return file


class ModelTrainingForm(forms.Form):
    """Form for training new ML models"""
    
    model_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Model name'})
    )
    
    model_type = forms.ChoiceField(
        choices=[
            ('random_forest', 'Random Forest'),
            ('logistic_regression', 'Logistic Regression'),
            ('decision_tree', 'Decision Tree'),
            ('gradient_boosting', 'Gradient Boosting'),
            ('neural_network', 'Neural Network'),
        ],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    dataset = forms.ModelChoiceField(
        queryset=Dataset.objects.filter(is_processed=True),
        widget=forms.Select(attrs={'class': 'form-control'}),
        empty_label="Select a dataset"
    )
    
    test_size = forms.FloatField(
        min_value=0.1,
        max_value=0.5,
        initial=0.2,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': 0.05}),
        help_text="Percentage of data to use for testing (0.1 to 0.5)"
    )


class TransactionSearchForm(forms.Form):
    """Form for searching transactions"""
    
    search_term = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Search by transaction ID, merchant, or card'})
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    
    fraud_status = forms.ChoiceField(
        choices=[
            ('', 'All'),
            ('fraud', 'Fraud'),
            ('legitimate', 'Legitimate'),
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    amount_min = forms.DecimalField(
        required=False,
        max_digits=10,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Min amount'})
    )
    
    amount_max = forms.DecimalField(
        required=False,
        max_digits=10,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Max amount'})
    ) 