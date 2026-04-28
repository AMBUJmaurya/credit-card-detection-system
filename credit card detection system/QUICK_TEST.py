"""
Quick Test Script - ML Functionality Check
Yeh script directly ML functions ko test karti hai
"""

import os
import sys
import django

# Django setup
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'fraud_detection.settings')
django.setup()

from fraud_app.ml_utils import FraudDetectionML, generate_sample_data
import pandas as pd
import numpy as np

def test_ml_functionality():
    """Test ML functionality"""
    print("=" * 60)
    print("🧪 ML Functionality Testing")
    print("=" * 60)
    
    # Test 1: Sample Data Generation
    print("\n1️⃣ Testing Sample Data Generation...")
    try:
        df = generate_sample_data(n_samples=100, fraud_ratio=0.2)
        print(f"   ✅ Sample data generated: {len(df)} records")
        print(f"   ✅ Fraud records: {df['is_fraud'].sum()}")
        print(f"   ✅ Legitimate records: {(~df['is_fraud']).sum()}")
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        return False
    
    # Test 2: Data Preprocessing
    print("\n2️⃣ Testing Data Preprocessing...")
    try:
        ml_model = FraudDetectionML()
        X = df.drop('is_fraud', axis=1)
        y = df['is_fraud']
        
        X_processed = ml_model.preprocess_data(X)
        print(f"   ✅ Data preprocessed: {X_processed.shape}")
        print(f"   ✅ Features: {len(ml_model.feature_names)}")
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        return False
    
    # Test 3: Model Training
    print("\n3️⃣ Testing Model Training...")
    try:
        results = ml_model.train_model(X, y, model_type='random_forest', test_size=0.2)
        print(f"   ✅ Model trained successfully!")
        print(f"   ✅ Accuracy: {results['accuracy']:.4f}")
        print(f"   ✅ Precision: {results['precision']:.4f}")
        print(f"   ✅ Recall: {results['recall']:.4f}")
        print(f"   ✅ F1 Score: {results['f1_score']:.4f}")
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        return False
    
    # Test 4: Model Saving
    print("\n4️⃣ Testing Model Saving...")
    try:
        import tempfile
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pkl') as tmp:
            model_path = tmp.name
        
        ml_model.save_model(model_path)
        print(f"   ✅ Model saved: {model_path}")
        
        # Clean up
        os.unlink(model_path)
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        return False
    
    # Test 5: Model Loading
    print("\n5️⃣ Testing Model Loading...")
    try:
        # Save model first
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pkl') as tmp:
            model_path = tmp.name
        ml_model.save_model(model_path)
        
        # Load model
        new_ml_model = FraudDetectionML()
        new_ml_model.load_model(model_path)
        print(f"   ✅ Model loaded successfully!")
        
        # Clean up
        os.unlink(model_path)
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        return False
    
    # Test 6: Single Transaction Prediction
    print("\n6️⃣ Testing Single Transaction Prediction...")
    try:
        test_transaction = {
            'amount': 150.50,
            'merchant_name': 'Walmart',
            'merchant_category': 'retail',
            'card_type': 'visa',
            'city': 'New York',
            'state': 'NY',
            'country': 'USA',
            'transaction_date': pd.Timestamp.now(),
            'distance_from_home': 5.2,
            'repeat_retailer': True,
            'used_chip': True,
            'used_pin_number': False,
            'online_order': False
        }
        
        prediction = ml_model.predict_fraud(test_transaction)
        print(f"   ✅ Prediction successful!")
        print(f"   ✅ Is Fraud: {prediction['is_fraud']}")
        print(f"   ✅ Fraud Probability: {prediction['fraud_probability']:.4f}")
        print(f"   ✅ Confidence Score: {prediction['confidence_score']:.4f}")
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        return False
    
    # Test 7: Bulk Prediction
    print("\n7️⃣ Testing Bulk Prediction...")
    try:
        test_df = df.head(10).drop('is_fraud', axis=1)
        bulk_results = ml_model.predict_bulk(test_df)
        print(f"   ✅ Bulk prediction successful!")
        print(f"   ✅ Predictions: {len(bulk_results)}")
        print(f"   ✅ Fraud detected: {bulk_results['is_fraud'].sum()}")
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        return False
    
    # Test 8: Feature Importance
    print("\n8️⃣ Testing Feature Importance...")
    try:
        feature_importance = ml_model.get_feature_importance()
        if feature_importance:
            print(f"   ✅ Feature importance retrieved!")
            top_features = list(feature_importance.items())[:5]
            print(f"   ✅ Top 5 features:")
            for feature, importance in top_features:
                print(f"      - {feature}: {importance:.4f}")
        else:
            print(f"   ⚠️ Feature importance not available for this model type")
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        return False
    
    # Test 9: Different Model Types
    print("\n9️⃣ Testing Different Model Types...")
    model_types = ['logistic_regression', 'decision_tree', 'gradient_boosting']
    for model_type in model_types:
        try:
            test_model = FraudDetectionML()
            test_results = test_model.train_model(X, y, model_type=model_type, test_size=0.2)
            print(f"   ✅ {model_type}: Accuracy = {test_results['accuracy']:.4f}")
        except Exception as e:
            print(f"   ❌ {model_type}: Error - {str(e)}")
    
    print("\n" + "=" * 60)
    print("✅ All ML Tests Completed!")
    print("=" * 60)
    return True

if __name__ == "__main__":
    success = test_ml_functionality()
    if success:
        print("\n🎉 ML Functionality is working correctly!")
    else:
        print("\n⚠️ Some tests failed. Please check the errors above.")
    sys.exit(0 if success else 1)


