import pandas as pd
import numpy as np
import pickle
import hashlib
import uuid
from datetime import datetime
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, classification_report, confusion_matrix
from sklearn.feature_selection import SelectKBest, f_classif
import warnings
warnings.filterwarnings('ignore')


class FraudDetectionML:
    """Machine Learning utilities for credit card fraud detection"""
    
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.label_encoders = {}
        self.feature_names = []
        self.model_info = {}
    
    def preprocess_data(self, df):
        """Preprocess transaction data for ML"""
        # Create a copy to avoid modifying original data
        data = df.copy()
        
        # Remove identifier columns that shouldn't be used for ML
        identifier_columns = ['transaction_id', 'card_number_hash', 'id', 'transaction_id_hash']
        for col in identifier_columns:
            if col in data.columns:
                data = data.drop(col, axis=1)
        
        # Convert boolean columns to int (0/1)
        bool_columns = data.select_dtypes(include=['bool']).columns
        for col in bool_columns:
            data[col] = data[col].astype(int)
        
        # Handle missing values
        numeric_columns = data.select_dtypes(include=[np.number]).columns
        categorical_columns = data.select_dtypes(include=['object']).columns
        
        # Fill numeric missing values with median
        for col in numeric_columns:
            if data[col].isnull().sum() > 0:
                median_val = data[col].median()
                if pd.isna(median_val):
                    # If all values are NaN, fill with 0
                    data[col].fillna(0, inplace=True)
                else:
                    data[col].fillna(median_val, inplace=True)
        
        # Fill categorical missing values with mode
        for col in categorical_columns:
            if data[col].isnull().sum() > 0:
                mode_val = data[col].mode()
                if len(mode_val) > 0:
                    data[col].fillna(mode_val[0], inplace=True)
                else:
                    data[col].fillna('unknown', inplace=True)
        
        # Encode categorical variables
        for col in categorical_columns:
            if col not in self.label_encoders:
                self.label_encoders[col] = LabelEncoder()
                data[col] = self.label_encoders[col].fit_transform(data[col].astype(str))
            else:
                # Handle new categories in test data
                unique_values = data[col].astype(str).unique()
                known_values = self.label_encoders[col].classes_
                unknown_values = set(unique_values) - set(known_values)
                
                if unknown_values:
                    # Replace unknown values with most common known value
                    if len(known_values) > 0:
                        most_common = known_values[0]  # Use first known value as default
                        data[col] = data[col].astype(str).replace(list(unknown_values), most_common)
                    else:
                        data[col] = data[col].astype(str).replace(list(unknown_values), 'unknown')
                
                # Transform with label encoder
                try:
                    data[col] = self.label_encoders[col].transform(data[col].astype(str))
                except ValueError:
                    # If transformation fails, use a default value
                    data[col] = 0
        
        # Feature engineering
        data = self._engineer_features(data)
        
        # Store feature names
        self.feature_names = data.columns.tolist()
        
        return data
    
    def _engineer_features(self, data):
        """Engineer additional features for better fraud detection"""
        # Time-based features
        if 'transaction_date' in data.columns:
            data['transaction_date'] = pd.to_datetime(data['transaction_date'])
            data['hour'] = data['transaction_date'].dt.hour
            data['day_of_week'] = data['transaction_date'].dt.dayofweek
            data['month'] = data['transaction_date'].dt.month
            data['is_weekend'] = data['day_of_week'].isin([5, 6]).astype(int)
            data['is_night'] = ((data['hour'] >= 22) | (data['hour'] <= 6)).astype(int)
        
        # Amount-based features
        if 'amount' in data.columns:
            data['amount_log'] = np.log1p(data['amount'])
            data['amount_squared'] = data['amount'] ** 2
        
        # Location-based features (if available)
        if 'distance_from_home' in data.columns:
            data['distance_from_home_log'] = np.log1p(data['distance_from_home'])
        
        if 'distance_from_last_transaction' in data.columns:
            data['distance_from_last_transaction_log'] = np.log1p(data['distance_from_last_transaction'])
        
        # Merchant-based features
        if 'merchant_category' in data.columns:
            # Create merchant category frequency features
            try:
                merchant_freq = data['merchant_category'].value_counts(normalize=True)
                data['merchant_category_freq'] = data['merchant_category'].map(merchant_freq).fillna(0)
            except Exception:
                # If frequency calculation fails, set to 0
                data['merchant_category_freq'] = 0
        
        # Remove original date column if it exists
        if 'transaction_date' in data.columns:
            data = data.drop('transaction_date', axis=1)
        
        return data
    
    def train_model(self, X, y, model_type='random_forest', test_size=0.2, **kwargs):
        """Train a fraud detection model"""
        # Preprocess features
        X_processed = self.preprocess_data(X)
        
        # Check if we can use stratify (need at least 2 samples per class)
        unique_classes = pd.Series(y).value_counts()
        can_stratify = len(unique_classes) > 1 and all(unique_classes >= 2)
        
        # Split data
        if can_stratify:
            X_train, X_test, y_train, y_test = train_test_split(
                X_processed, y, test_size=test_size, random_state=42, stratify=y
            )
        else:
            X_train, X_test, y_train, y_test = train_test_split(
                X_processed, y, test_size=test_size, random_state=42
            )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Initialize model based on type
        if model_type == 'random_forest':
            self.model = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                random_state=42,
                **kwargs
            )
        elif model_type == 'logistic_regression':
            self.model = LogisticRegression(
                random_state=42,
                max_iter=1000,
                **kwargs
            )
        elif model_type == 'decision_tree':
            self.model = DecisionTreeClassifier(
                max_depth=10,
                random_state=42,
                **kwargs
            )
        elif model_type == 'gradient_boosting':
            self.model = GradientBoostingClassifier(
                n_estimators=100,
                max_depth=5,
                random_state=42,
                **kwargs
            )
        elif model_type == 'neural_network':
            self.model = MLPClassifier(
                hidden_layer_sizes=(100, 50),
                max_iter=500,
                random_state=42,
                **kwargs
            )
        else:
            raise ValueError(f"Unknown model type: {model_type}")
        
        # Train model
        self.model.fit(X_train_scaled, y_train)
        
        # Make predictions
        y_pred = self.model.predict(X_test_scaled)
        y_pred_proba = self.model.predict_proba(X_test_scaled)[:, 1]
        
        # Calculate metrics
        accuracy = accuracy_score(y_test, y_pred)
        precision = precision_score(y_test, y_pred, zero_division=0)
        recall = recall_score(y_test, y_pred, zero_division=0)
        f1 = f1_score(y_test, y_pred, zero_division=0)
        
        # Store model information
        self.model_info = {
            'model_type': model_type,
            'accuracy': accuracy,
            'precision': precision,
            'recall': recall,
            'f1_score': f1,
            'training_samples': len(X_train),
            'test_samples': len(X_test),
            'feature_names': self.feature_names,
            'training_date': datetime.now(),
            'model_parameters': kwargs
        }
        
        return {
            'accuracy': accuracy,
            'precision': precision,
            'recall': recall,
            'f1_score': f1,
            'classification_report': classification_report(y_test, y_pred),
            'confusion_matrix': confusion_matrix(y_test, y_pred)
        }
    
    def predict_fraud(self, transaction_data):
        """Predict fraud probability for a single transaction"""
        if self.model is None:
            raise ValueError("Model not trained. Please train the model first.")
        
        # Convert single transaction to DataFrame
        if isinstance(transaction_data, dict):
            df = pd.DataFrame([transaction_data])
        else:
            df = transaction_data.copy()
        
        # Preprocess data
        df_processed = self.preprocess_data(df)
        
        # Ensure feature alignment with training data
        if hasattr(self, 'feature_names') and len(self.feature_names) > 0:
            # Add missing columns with default values
            for feature in self.feature_names:
                if feature not in df_processed.columns:
                    df_processed[feature] = 0
            
            # Remove extra columns that weren't in training
            df_processed = df_processed[self.feature_names]
        
        # Scale features
        try:
            df_scaled = self.scaler.transform(df_processed)
        except ValueError as e:
            # If scaling fails, try to align features
            if hasattr(self, 'feature_names'):
                df_processed = df_processed.reindex(columns=self.feature_names, fill_value=0)
                df_scaled = self.scaler.transform(df_processed)
            else:
                raise e
        
        # Make prediction
        fraud_probability = self.model.predict_proba(df_scaled)[0, 1]
        is_fraud = self.model.predict(df_scaled)[0]
        
        # Get feature importance if available
        feature_importance = None
        if hasattr(self.model, 'feature_importances_'):
            feature_importance = dict(zip(self.feature_names, self.model.feature_importances_))
        
        return {
            'is_fraud': bool(is_fraud),
            'fraud_probability': float(fraud_probability),
            'confidence_score': float(max(fraud_probability, 1 - fraud_probability)),
            'feature_importance': feature_importance
        }
    
    def predict_bulk(self, transactions_df):
        """Predict fraud for multiple transactions"""
        if self.model is None:
            raise ValueError("Model not trained. Please train the model first.")
        
        # Preprocess data
        df_processed = self.preprocess_data(transactions_df)
        
        # Ensure feature alignment with training data
        if hasattr(self, 'feature_names') and len(self.feature_names) > 0:
            # Add missing columns with default values
            for feature in self.feature_names:
                if feature not in df_processed.columns:
                    df_processed[feature] = 0
            
            # Remove extra columns that weren't in training
            df_processed = df_processed[self.feature_names]
        
        # Scale features
        try:
            df_scaled = self.scaler.transform(df_processed)
        except ValueError as e:
            # If scaling fails, try to align features
            if hasattr(self, 'feature_names'):
                df_processed = df_processed.reindex(columns=self.feature_names, fill_value=0)
                df_scaled = self.scaler.transform(df_processed)
            else:
                raise e
        
        # Make predictions
        fraud_probabilities = self.model.predict_proba(df_scaled)[:, 1]
        fraud_predictions = self.model.predict(df_scaled)
        
        # Create results DataFrame
        results = pd.DataFrame({
            'is_fraud': fraud_predictions,
            'fraud_probability': fraud_probabilities,
            'confidence_score': np.maximum(fraud_probabilities, 1 - fraud_probabilities)
        })
        
        return results
    
    def save_model(self, filepath):
        """Save the trained model and preprocessing objects"""
        model_data = {
            'model': self.model,
            'scaler': self.scaler,
            'label_encoders': self.label_encoders,
            'feature_names': self.feature_names,
            'model_info': self.model_info
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
    
    def load_model(self, filepath):
        """Load a trained model and preprocessing objects"""
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)
        
        self.model = model_data['model']
        self.scaler = model_data['scaler']
        self.label_encoders = model_data['label_encoders']
        self.feature_names = model_data['feature_names']
        self.model_info = model_data['model_info']
    
    def get_feature_importance(self):
        """Get feature importance scores"""
        if self.model is None:
            return None
        
        if hasattr(self.model, 'feature_importances_'):
            importance_dict = dict(zip(self.feature_names, self.model.feature_importances_))
            return dict(sorted(importance_dict.items(), key=lambda x: x[1], reverse=True))
        
        return None


def generate_sample_data(n_samples=1000, fraud_ratio=0.1):
    """Generate sample transaction data for testing"""
    np.random.seed(42)
    
    # Generate legitimate transactions
    n_fraud = int(n_samples * fraud_ratio)
    n_legitimate = n_samples - n_fraud
    
    data = []
    
    # Generate legitimate transactions
    for i in range(n_legitimate):
        transaction = {
            'transaction_id': f"TXN_{i:06d}",
            'amount': np.random.lognormal(3, 1),  # Log-normal distribution for amounts
            'merchant_name': np.random.choice(['Walmart', 'Target', 'Amazon', 'Starbucks', 'McDonald\'s']),
            'merchant_category': np.random.choice(['retail', 'food', 'online', 'gas', 'entertainment']),
            'card_type': np.random.choice(['visa', 'mastercard', 'amex']),
            'city': np.random.choice(['New York', 'Los Angeles', 'Chicago', 'Houston', 'Phoenix']),
            'state': np.random.choice(['NY', 'CA', 'IL', 'TX', 'AZ']),
            'country': 'USA',
            'transaction_date': datetime.now() - pd.Timedelta(days=np.random.randint(0, 365)),
            'distance_from_home': np.random.exponential(10),
            'distance_from_last_transaction': np.random.exponential(5),
            'ratio_to_median_purchase_price': np.random.lognormal(0, 0.5),
            'repeat_retailer': np.random.choice([True, False], p=[0.3, 0.7]),
            'used_chip': np.random.choice([True, False], p=[0.8, 0.2]),
            'used_pin_number': np.random.choice([True, False], p=[0.4, 0.6]),
            'online_order': np.random.choice([True, False], p=[0.2, 0.8]),
            'is_fraud': False
        }
        data.append(transaction)
    
    # Generate fraudulent transactions
    for i in range(n_fraud):
        transaction = {
            'transaction_id': f"TXN_FRAUD_{i:06d}",
            'amount': np.random.lognormal(4, 1.5),  # Higher amounts for fraud
            'merchant_name': np.random.choice(['Unknown Merchant', 'Suspicious Store', 'Online Shop']),
            'merchant_category': np.random.choice(['online', 'electronics', 'jewelry']),
            'card_type': np.random.choice(['visa', 'mastercard']),
            'city': np.random.choice(['Unknown City', 'Foreign City']),
            'state': np.random.choice(['XX', 'YY']),
            'country': np.random.choice(['Unknown', 'Foreign']),
            'transaction_date': datetime.now() - pd.Timedelta(days=np.random.randint(0, 365)),
            'distance_from_home': np.random.exponential(50),  # Higher distance for fraud
            'distance_from_last_transaction': np.random.exponential(20),
            'ratio_to_median_purchase_price': np.random.lognormal(1, 1),  # Higher ratio for fraud
            'repeat_retailer': False,  # Fraudsters don't repeat
            'used_chip': False,  # Fraudsters don't use chip
            'used_pin_number': False,  # Fraudsters don't use PIN
            'online_order': True,  # Most fraud is online
            'is_fraud': True
        }
        data.append(transaction)
    
    # Shuffle the data
    np.random.shuffle(data)
    
    return pd.DataFrame(data)


def hash_card_number(card_number):
    """Hash card number for security"""
    return hashlib.sha256(str(card_number).encode()).hexdigest()


def generate_transaction_id():
    """Generate unique transaction ID"""
    return f"TXN_{uuid.uuid4().hex[:8].upper()}" 