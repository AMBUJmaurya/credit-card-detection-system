from django.urls import path
from . import views

urlpatterns = [
    # Main pages
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Transaction management
    path('transaction/single/', views.single_transaction_detection, name='single_transaction_detection'),
    path('transaction/bulk/', views.bulk_upload, name='bulk_upload'),
    path('transactions/', views.transaction_list, name='transaction_list'),
    path('transaction/<str:transaction_id>/', views.transaction_detail, name='transaction_detail'),
    
    # Dataset management
    path('dataset/upload/', views.dataset_upload, name='dataset_upload'),
    path('datasets/', views.dataset_list, name='dataset_list'),
    path('dataset/generate-sample/', views.generate_sample_dataset, name='generate_sample_dataset'),
    
    # Model management
    path('model/train/', views.train_model, name='train_model'),
    path('models/', views.model_list, name='model_list'),
    path('model/<int:model_id>/activate/', views.activate_model, name='activate_model'),
    
    # API endpoints
    path('api/detect-fraud/', views.api_detect_fraud, name='api_detect_fraud'),
] 