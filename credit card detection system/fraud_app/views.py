from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.core.paginator import Paginator
from django.db.models import Q, Count, Sum
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
import pandas as pd
import json
import os
from datetime import datetime, timedelta

from .models import Transaction, FraudDetectionModel, DetectionResult, Dataset
from .forms import (
    UserRegistrationForm, DatasetUploadForm, SingleTransactionForm,
    BulkTransactionUploadForm, ModelTrainingForm, TransactionSearchForm
)
from .ml_utils import FraudDetectionML, generate_sample_data, hash_card_number, generate_transaction_id


def home(request):
    """Home page with dashboard overview"""
    if request.user.is_authenticated:
        # Get statistics for authenticated users
        total_transactions = Transaction.objects.count()
        fraud_transactions = Transaction.objects.filter(is_fraud=True).count()
        legitimate_transactions = Transaction.objects.filter(is_fraud=False).count()
        
        # Recent transactions
        recent_transactions = Transaction.objects.order_by('-transaction_date')[:10]
        
        # Fraud percentage
        fraud_percentage = (fraud_transactions / total_transactions * 100) if total_transactions > 0 else 0
        
        # Total amount processed
        total_amount = Transaction.objects.aggregate(Sum('amount'))['amount__sum'] or 0
        
        context = {
            'total_transactions': total_transactions,
            'fraud_transactions': fraud_transactions,
            'legitimate_transactions': legitimate_transactions,
            'fraud_percentage': round(fraud_percentage, 2),
            'total_amount': total_amount,
            'recent_transactions': recent_transactions,
        }
    else:
        context = {}
    
    return render(request, 'fraud_app/home.html', context)


def register(request):
    """User registration view"""
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully!')
            return redirect('home')
    else:
        form = UserRegistrationForm()
    
    return render(request, 'fraud_app/register.html', {'form': form})


@login_required
def single_transaction_detection(request):
    """Single transaction fraud detection"""
    if request.method == 'POST':
        form = SingleTransactionForm(request.POST)
        if form.is_valid():
            # Get form data
            transaction_data = form.cleaned_data
            
            # Generate transaction ID and hash card number
            transaction_data['transaction_id'] = generate_transaction_id()
            transaction_data['card_number_hash'] = hash_card_number(f"card_{transaction_data['card_type']}")
            
            # Try to get active model
            try:
                active_model = FraudDetectionModel.objects.filter(is_active=True).first()
                if active_model:
                    # Load model and make prediction
                    ml_model = FraudDetectionML()
                    ml_model.load_model(active_model.model_file.path)
                    
                    # Make prediction
                    prediction_result = ml_model.predict_fraud(transaction_data)
                    
                    # Save transaction with prediction
                    transaction = Transaction.objects.create(
                        transaction_id=transaction_data['transaction_id'],
                        amount=transaction_data['amount'],
                        merchant_name=transaction_data['merchant_name'],
                        merchant_category=transaction_data['merchant_category'],
                        card_number_hash=transaction_data['card_number_hash'],
                        card_type=transaction_data['card_type'],
                        city=transaction_data['city'],
                        state=transaction_data['state'],
                        country=transaction_data['country'],
                        transaction_date=transaction_data['transaction_date'],
                        distance_from_home=transaction_data.get('distance_from_home'),
                        distance_from_last_transaction=transaction_data.get('distance_from_last_transaction'),
                        ratio_to_median_purchase_price=transaction_data.get('ratio_to_median_purchase_price'),
                        repeat_retailer=transaction_data.get('repeat_retailer', False),
                        used_chip=transaction_data.get('used_chip', False),
                        used_pin_number=transaction_data.get('used_pin_number', False),
                        online_order=transaction_data.get('online_order', False),
                        is_fraud=prediction_result['is_fraud'],
                        fraud_probability=prediction_result['fraud_probability'],
                        ml_model_used=active_model.name,
                        uploaded_by=request.user
                    )
                    
                    # Save detection result
                    DetectionResult.objects.create(
                        transaction=transaction,
                        model_used=active_model,
                        predicted_fraud=prediction_result['is_fraud'],
                        confidence_score=prediction_result['confidence_score'],
                        feature_importance=prediction_result.get('feature_importance'),
                        processing_time=0.1  # Placeholder
                    )
                    
                    messages.success(request, f'Transaction analyzed successfully! Fraud probability: {prediction_result["fraud_probability"]:.2%}')
                    return redirect('transaction_detail', transaction_id=transaction.transaction_id)
                else:
                    messages.warning(request, 'No active ML model found. Please train a model first.')
            except Exception as e:
                messages.error(request, f'Error during fraud detection: {str(e)}')
    else:
        form = SingleTransactionForm()
    
    return render(request, 'fraud_app/single_transaction.html', {'form': form})


@login_required
def bulk_upload(request):
    """Bulk transaction upload and processing"""
    if request.method == 'POST':
        form = BulkTransactionUploadForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded_file = form.cleaned_data['file']
            
            try:
                # Read CSV file
                df = pd.read_csv(uploaded_file)
                
                # Validate required columns
                required_columns = ['amount', 'merchant_name', 'merchant_category', 'card_type', 
                                  'city', 'state', 'country', 'transaction_date']
                
                missing_columns = [col for col in required_columns if col not in df.columns]
                if missing_columns:
                    messages.error(request, f'Missing required columns: {", ".join(missing_columns)}')
                    return render(request, 'fraud_app/bulk_upload.html', {'form': form})
                
                # Process transactions
                active_model = FraudDetectionModel.objects.filter(is_active=True).first()
                if not active_model:
                    messages.warning(request, 'No active ML model found. Transactions will be saved without fraud detection.')
                
                processed_count = 0
                for index, row in df.iterrows():
                    try:
                        # Generate transaction ID and hash card number
                        transaction_id = generate_transaction_id()
                        card_number_hash = hash_card_number(f"card_{row['card_type']}")
                        
                        # Convert transaction date
                        if isinstance(row['transaction_date'], str):
                            transaction_date = pd.to_datetime(row['transaction_date'])
                        else:
                            transaction_date = row['transaction_date']
                        
                        # Create transaction
                        transaction = Transaction.objects.create(
                            transaction_id=transaction_id,
                            amount=row['amount'],
                            merchant_name=row['merchant_name'],
                            merchant_category=row['merchant_category'],
                            card_number_hash=card_number_hash,
                            card_type=row['card_type'],
                            city=row['city'],
                            state=row['state'],
                            country=row['country'],
                            transaction_date=transaction_date,
                            distance_from_home=row.get('distance_from_home'),
                            distance_from_last_transaction=row.get('distance_from_last_transaction'),
                            ratio_to_median_purchase_price=row.get('ratio_to_median_purchase_price'),
                            repeat_retailer=row.get('repeat_retailer', False),
                            used_chip=row.get('used_chip', False),
                            used_pin_number=row.get('used_pin_number', False),
                            online_order=row.get('online_order', False),
                            uploaded_by=request.user
                        )
                        
                        # Perform fraud detection if model is available
                        if active_model:
                            try:
                                ml_model = FraudDetectionML()
                                ml_model.load_model(active_model.model_file.path)
                                
                                transaction_dict = {
                                    'amount': float(row['amount']),
                                    'merchant_name': row['merchant_name'],
                                    'merchant_category': row['merchant_category'],
                                    'card_type': row['card_type'],
                                    'city': row['city'],
                                    'state': row['state'],
                                    'country': row['country'],
                                    'transaction_date': transaction_date,
                                    'distance_from_home': row.get('distance_from_home'),
                                    'distance_from_last_transaction': row.get('distance_from_last_transaction'),
                                    'ratio_to_median_purchase_price': row.get('ratio_to_median_purchase_price'),
                                    'repeat_retailer': row.get('repeat_retailer', False),
                                    'used_chip': row.get('used_chip', False),
                                    'used_pin_number': row.get('used_pin_number', False),
                                    'online_order': row.get('online_order', False),
                                }
                                
                                prediction_result = ml_model.predict_fraud(transaction_dict)
                                
                                # Update transaction with prediction
                                transaction.is_fraud = prediction_result['is_fraud']
                                transaction.fraud_probability = prediction_result['fraud_probability']
                                transaction.ml_model_used = active_model.name
                                transaction.save()
                                
                                # Save detection result
                                DetectionResult.objects.create(
                                    transaction=transaction,
                                    model_used=active_model,
                                    predicted_fraud=prediction_result['is_fraud'],
                                    confidence_score=prediction_result['confidence_score'],
                                    processing_time=0.1
                                )
                                
                            except Exception as e:
                                print(f"Error predicting fraud for transaction {transaction_id}: {str(e)}")
                        
                        processed_count += 1
                        
                    except Exception as e:
                        print(f"Error processing row {index}: {str(e)}")
                        continue
                
                messages.success(request, f'Successfully processed {processed_count} transactions!')
                return redirect('transaction_list')
                
            except Exception as e:
                messages.error(request, f'Error processing file: {str(e)}')
    else:
        form = BulkTransactionUploadForm()
    
    return render(request, 'fraud_app/bulk_upload.html', {'form': form})


@login_required
def transaction_list(request):
    """List all transactions with search and filtering"""
    # Get search parameters
    search_form = TransactionSearchForm(request.GET)
    
    # Start with all transactions
    transactions = Transaction.objects.all()
    
    if search_form.is_valid():
        # Apply search filters
        search_term = search_form.cleaned_data.get('search_term')
        if search_term:
            transactions = transactions.filter(
                Q(transaction_id__icontains=search_term) |
                Q(merchant_name__icontains=search_term) |
                Q(card_type__icontains=search_term)
            )
        
        # Date range filter
        date_from = search_form.cleaned_data.get('date_from')
        date_to = search_form.cleaned_data.get('date_to')
        if date_from:
            transactions = transactions.filter(transaction_date__date__gte=date_from)
        if date_to:
            transactions = transactions.filter(transaction_date__date__lte=date_to)
        
        # Fraud status filter
        fraud_status = search_form.cleaned_data.get('fraud_status')
        if fraud_status == 'fraud':
            transactions = transactions.filter(is_fraud=True)
        elif fraud_status == 'legitimate':
            transactions = transactions.filter(is_fraud=False)
        
        # Amount range filter
        amount_min = search_form.cleaned_data.get('amount_min')
        amount_max = search_form.cleaned_data.get('amount_max')
        if amount_min:
            transactions = transactions.filter(amount__gte=amount_min)
        if amount_max:
            transactions = transactions.filter(amount__lte=amount_max)
    
    # Pagination
    paginator = Paginator(transactions, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_form': search_form,
        'total_transactions': transactions.count(),
    }
    
    return render(request, 'fraud_app/transaction_list.html', context)


@login_required
def transaction_detail(request, transaction_id):
    """Detailed view of a single transaction"""
    transaction = get_object_or_404(Transaction, transaction_id=transaction_id)
    
    # Get detection results for this transaction
    detection_results = DetectionResult.objects.filter(transaction=transaction)
    
    context = {
        'transaction': transaction,
        'detection_results': detection_results,
    }
    
    return render(request, 'fraud_app/transaction_detail.html', context)


@login_required
def dataset_upload(request):
    """Upload and process datasets"""
    if request.method == 'POST':
        form = DatasetUploadForm(request.POST, request.FILES)
        if form.is_valid():
            dataset = form.save(commit=False)
            dataset.uploaded_by = request.user
            dataset.file_size = dataset.file.size
            
            try:
                # Read and analyze dataset
                if dataset.file.name.endswith('.csv'):
                    df = pd.read_csv(dataset.file.path)
                else:
                    df = pd.read_excel(dataset.file.path)
                
                # Calculate dataset statistics
                dataset.total_records = len(df)
                if 'is_fraud' in df.columns:
                    dataset.fraud_count = df['is_fraud'].sum()
                    dataset.legitimate_count = dataset.total_records - dataset.fraud_count
                    dataset.fraud_percentage = (dataset.fraud_count / dataset.total_records) * 100
                else:
                    dataset.fraud_count = 0
                    dataset.legitimate_count = dataset.total_records
                    dataset.fraud_percentage = 0
                
                dataset.is_processed = True
                dataset.save()
                
                messages.success(request, f'Dataset "{dataset.name}" uploaded successfully!')
                return redirect('dataset_list')
                
            except Exception as e:
                messages.error(request, f'Error processing dataset: {str(e)}')
    else:
        form = DatasetUploadForm()
    
    return render(request, 'fraud_app/dataset_upload.html', {'form': form})


@login_required
def dataset_list(request):
    """List all uploaded datasets"""
    datasets = Dataset.objects.all()
    return render(request, 'fraud_app/dataset_list.html', {'datasets': datasets})


@login_required
def train_model(request):
    """Train new ML models"""
    if request.method == 'POST':
        form = ModelTrainingForm(request.POST)
        if form.is_valid():
            model_name = form.cleaned_data['model_name']
            model_type = form.cleaned_data['model_type']
            dataset = form.cleaned_data['dataset']
            test_size = form.cleaned_data['test_size']
            
            try:
                # Read dataset
                if dataset.file.name.endswith('.csv'):
                    df = pd.read_csv(dataset.file.path)
                else:
                    df = pd.read_excel(dataset.file.path)
                
                # Prepare data
                if 'is_fraud' not in df.columns:
                    messages.error(request, 'Dataset must contain "is_fraud" column')
                    return render(request, 'fraud_app/train_model.html', {'form': form})
                
                X = df.drop('is_fraud', axis=1)
                y = df['is_fraud']
                
                # Train model
                ml_model = FraudDetectionML()
                results = ml_model.train_model(X, y, model_type=model_type, test_size=test_size)
                
                # Save model
                model_filename = f"{model_name}_{model_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pkl"
                model_path = os.path.join('media', 'ml_models', model_filename)
                os.makedirs(os.path.dirname(model_path), exist_ok=True)
                ml_model.save_model(model_path)
                
                # Create model record
                model_version = f"1.0.{datetime.now().strftime('%Y%m%d')}"
                fraud_model = FraudDetectionModel.objects.create(
                    name=model_name,
                    model_type=model_type,
                    model_file=f'ml_models/{model_filename}',
                    accuracy=results['accuracy'],
                    precision=results['precision'],
                    recall=results['recall'],
                    f1_score=results['f1_score'],
                    training_samples=len(X),
                    features_used=ml_model.feature_names,
                    version=model_version
                )
                
                messages.success(request, f'Model "{model_name}" trained successfully! Accuracy: {results["accuracy"]:.2%}')
                return redirect('model_list')
                
            except Exception as e:
                messages.error(request, f'Error training model: {str(e)}')
    else:
        form = ModelTrainingForm()
    
    return render(request, 'fraud_app/train_model.html', {'form': form})


@login_required
def model_list(request):
    """List all trained models"""
    models = FraudDetectionModel.objects.all()
    return render(request, 'fraud_app/model_list.html', {'models': models})


@login_required
def activate_model(request, model_id):
    """Activate a model for fraud detection"""
    model = get_object_or_404(FraudDetectionModel, id=model_id)
    
    # Deactivate all other models
    FraudDetectionModel.objects.update(is_active=False)
    
    # Activate selected model
    model.is_active = True
    model.save()
    
    messages.success(request, f'Model "{model.name}" activated successfully!')
    return redirect('model_list')


@login_required
def generate_sample_dataset(request):
    """Generate sample dataset for testing"""
    try:
        # Generate sample data
        df = generate_sample_data(n_samples=1000, fraud_ratio=0.1)
        
        # Save to file
        filename = f"sample_dataset_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        filepath = os.path.join('media', 'datasets', filename)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        df.to_csv(filepath, index=False)
        
        # Create dataset record
        dataset = Dataset.objects.create(
            name="Sample Credit Card Dataset",
            description="Generated sample dataset for testing fraud detection models",
            file=f'datasets/{filename}',
            file_size=os.path.getsize(filepath),
            total_records=len(df),
            fraud_count=df['is_fraud'].sum(),
            legitimate_count=len(df) - df['is_fraud'].sum(),
            fraud_percentage=(df['is_fraud'].sum() / len(df)) * 100,
            uploaded_by=request.user,
            is_processed=True
        )
        
        messages.success(request, f'Sample dataset generated successfully! {len(df)} records created.')
        return redirect('dataset_list')
        
    except Exception as e:
        messages.error(request, f'Error generating sample dataset: {str(e)}')
        return redirect('dataset_list')


@login_required
def dashboard(request):
    """Advanced dashboard with analytics"""
    # Get date range (last 30 days by default)
    end_date = timezone.now()
    start_date = end_date - timedelta(days=30)
    
    # Transaction statistics
    total_transactions = Transaction.objects.count()
    fraud_transactions = Transaction.objects.filter(is_fraud=True).count()
    legitimate_transactions = Transaction.objects.filter(is_fraud=False).count()
    
    # Recent transactions
    recent_transactions = Transaction.objects.filter(
        transaction_date__range=[start_date, end_date]
    ).order_by('-transaction_date')[:10]
    
    # Fraud trends
    fraud_trends = Transaction.objects.filter(
        transaction_date__range=[start_date, end_date]
    ).extra(
        select={'date': 'date(transaction_date)'}
    ).values('date').annotate(
        total=Count('id'),
        fraud=Count('id', filter=Q(is_fraud=True))
    ).order_by('date')
    
    # Merchant analysis
    merchant_fraud = Transaction.objects.values('merchant_category').annotate(
        total=Count('id'),
        fraud=Count('id', filter=Q(is_fraud=True))
    ).order_by('-fraud')[:10]
    
    # Amount analysis
    avg_amount = Transaction.objects.aggregate(avg_amount=Sum('amount') / Count('id'))['avg_amount'] or 0
    fraud_avg_amount = Transaction.objects.filter(is_fraud=True).aggregate(
        avg_amount=Sum('amount') / Count('id')
    )['avg_amount'] or 0
    
    context = {
        'total_transactions': total_transactions,
        'fraud_transactions': fraud_transactions,
        'legitimate_transactions': legitimate_transactions,
        'fraud_percentage': (fraud_transactions / total_transactions * 100) if total_transactions > 0 else 0,
        'recent_transactions': recent_transactions,
        'fraud_trends': list(fraud_trends),
        'merchant_fraud': merchant_fraud,
        'avg_amount': avg_amount,
        'fraud_avg_amount': fraud_avg_amount,
        'start_date': start_date,
        'end_date': end_date,
    }
    
    return render(request, 'fraud_app/dashboard.html', context)


@csrf_exempt
def api_detect_fraud(request):
    """API endpoint for fraud detection"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            
            # Get active model
            active_model = FraudDetectionModel.objects.filter(is_active=True).first()
            if not active_model:
                return JsonResponse({'error': 'No active model found'}, status=400)
            
            # Load model and predict
            ml_model = FraudDetectionML()
            ml_model.load_model(active_model.model_file.path)
            
            prediction_result = ml_model.predict_fraud(data)
            
            return JsonResponse({
                'is_fraud': prediction_result['is_fraud'],
                'fraud_probability': prediction_result['fraud_probability'],
                'confidence_score': prediction_result['confidence_score'],
                'model_used': active_model.name
            })
            
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Only POST method allowed'}, status=405) 