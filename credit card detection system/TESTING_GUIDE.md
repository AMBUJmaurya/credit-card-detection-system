# 🧪 Testing Guide - Credit Card Fraud Detection System

## 📋 Setup aur Installation

### Step 1: Dependencies Install Karein
```bash
# Virtual environment activate karein (agar nahi hai to pehle create karein)
# Windows:
venv\Scripts\activate

# Linux/Mac:
source venv/bin/activate

# Dependencies install karein
pip install -r requirements.txt
```

### Step 2: Database Setup
```bash
# Migrations create karein
python manage.py makemigrations

# Database migrate karein
python manage.py migrate

# Superuser create karein (optional)
python manage.py createsuperuser
```

### Step 3: Server Start Karein
```bash
python manage.py runserver
```

Browser mein jao: **http://localhost:8000**

---

## ✅ Testing Steps (Step-by-Step)

### **Test 1: User Registration aur Login**

1. **Homepage pe jao** → http://localhost:8000
2. **Register button click karein**
3. **Form fill karein:**
   - Username
   - Email
   - Password
4. **Submit karein** → Successfully login hona chahiye

**✅ Check karein:**
- Registration successful hai?
- Login ho raha hai?
- Dashboard dikh raha hai?

---

### **Test 2: Sample Dataset Generate Karna**

1. **Datasets menu pe jao** (sidebar mein)
2. **"Generate Sample Dataset" button click karein**
3. Wait karein → Sample dataset create hoga

**✅ Check karein:**
- Dataset list mein dikh raha hai?
- Total records show ho rahe hain?
- Fraud count aur legitimate count show ho rahe hain?

---

### **Test 3: ML Model Train Karna** ⭐ (Important)

1. **ML Models menu pe jao**
2. **"Train New Model" button click karein**
3. **Form fill karein:**
   - Model Name: `Test Model 1`
   - Model Type: `Random Forest` (ya koi bhi)
   - Dataset: Pehle generate kiye hue dataset ko select karein
   - Test Size: `0.2` (default)
4. **"Train Model" button click karein**
5. Wait karein → Training complete hone tak

**✅ Check karein:**
- Success message aaya?
- Model list mein model dikh raha hai?
- Accuracy, Precision, Recall, F1 Score show ho rahe hain?
- Model file save hui hai? (check `media/ml_models/` folder)

**⚠️ Agar Error Aaye:**
- Dataset mein `is_fraud` column hai ya nahi check karein
- Console mein error message dekhein
- Dataset properly formatted hai ya nahi verify karein

---

### **Test 4: Model Activate Karna**

1. **ML Models list pe jao**
2. **Trained model ke saamne "Activate" button click karein**
3. Success message aana chahiye

**✅ Check karein:**
- Model active ho gaya?
- "Active" badge dikh raha hai?

---

### **Test 5: Single Transaction Detection** ⭐ (Main Feature)

1. **Single Detection menu pe jao**
2. **Form fill karein:**
   ```
   Amount: 150.50
   Merchant Name: Walmart
   Merchant Category: retail
   Card Type: visa
   City: New York
   State: NY
   Country: USA
   Transaction Date: (aaj ki date/time)
   Distance from Home: 5.2 (optional)
   Repeat Retailer: ✓ (check)
   Used Chip: ✓ (check)
   Online Order: ✗ (uncheck)
   ```
3. **"Analyze for Fraud" button click karein**

**✅ Check karein:**
- Success message aaya?
- Fraud probability show ho rahi hai?
- Transaction detail page pe redirect hua?
- Results properly display ho rahe hain?
- Confidence score show ho raha hai?

**⚠️ Agar Error Aaye:**
- Model active hai ya nahi check karein
- Pehle model train karein
- Form properly fill hua hai ya nahi verify karein

---

### **Test 6: Bulk Transaction Upload**

1. **CSV file prepare karein** (sample format):
   ```csv
   amount,merchant_name,merchant_category,card_type,city,state,country,transaction_date
   100.50,Target,retail,visa,Los Angeles,CA,USA,2024-01-15 10:30:00
   250.75,Amazon,online,mastercard,Chicago,IL,USA,2024-01-15 14:20:00
   50.25,Starbucks,food,amex,New York,NY,USA,2024-01-15 16:45:00
   ```

2. **Bulk Upload menu pe jao**
3. **CSV file upload karein**
4. **Submit karein**
5. Wait karein → Processing complete hone tak

**✅ Check karein:**
- Success message aaya?
- Transactions list mein sab transactions dikh rahe hain?
- Har transaction ke liye fraud detection hui?
- Fraud probability har transaction ke saath show ho rahi hai?

---

### **Test 7: Transaction List aur Search**

1. **Transactions menu pe jao**
2. **Search functionality test karein:**
   - Transaction ID se search
   - Merchant name se search
   - Date range filter
   - Fraud status filter
   - Amount range filter

**✅ Check karein:**
- Search properly kaam kar raha hai?
- Filters apply ho rahe hain?
- Results correctly show ho rahe hain?

---

### **Test 8: Dashboard Analytics**

1. **Analytics/Dashboard menu pe jao**
2. **Charts aur statistics check karein**

**✅ Check karein:**
- Total transactions count correct hai?
- Fraud percentage show ho raha hai?
- Charts properly render ho rahe hain?
- Recent transactions list dikh rahi hai?

---

### **Test 9: API Testing** (Advanced)

**Postman ya curl se test karein:**

```bash
# API endpoint test
curl -X POST http://localhost:8000/api/detect-fraud/ \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 200.50,
    "merchant_name": "Test Merchant",
    "merchant_category": "retail",
    "card_type": "visa",
    "city": "New York",
    "state": "NY",
    "country": "USA",
    "transaction_date": "2024-01-15T10:30:00",
    "distance_from_home": 10.5,
    "repeat_retailer": true,
    "used_chip": true,
    "used_pin_number": false,
    "online_order": false
  }'
```

**✅ Check karein:**
- JSON response aaya?
- `is_fraud`, `fraud_probability`, `confidence_score` fields hain?
- Model name show ho raha hai?

---

## 🔍 Detailed ML Functionality Testing

### **ML Model Training Verification:**

1. **Different Model Types Test Karein:**
   - Random Forest
   - Logistic Regression
   - Decision Tree
   - Gradient Boosting
   - Neural Network

2. **Different Test Sizes Test Karein:**
   - 0.1 (10% test data)
   - 0.2 (20% test data)
   - 0.3 (30% test data)

3. **Model Metrics Check Karein:**
   - Accuracy > 0 (should be reasonable)
   - Precision, Recall, F1 Score properly calculated
   - Model file saved in `media/ml_models/`

### **Prediction Accuracy Check:**

1. **Known Fraud Transaction Test:**
   - High amount
   - Unknown merchant
   - Online order
   - No chip/PIN used
   - **Expected:** High fraud probability

2. **Known Legitimate Transaction Test:**
   - Normal amount
   - Known merchant
   - Chip used
   - Repeat retailer
   - **Expected:** Low fraud probability

---

## 🐛 Common Issues aur Solutions

### **Issue 1: "No active ML model found"**
**Solution:**
- Pehle model train karein
- Model ko activate karein

### **Issue 2: "Dataset must contain 'is_fraud' column"**
**Solution:**
- Dataset mein `is_fraud` column add karein
- Ya sample dataset generate karein

### **Issue 3: "Model not trained"**
**Solution:**
- Model file properly load ho rahi hai check karein
- Model file path correct hai verify karein

### **Issue 4: "Feature mismatch error"**
**Solution:**
- Training aur prediction ke data mein same columns hone chahiye
- Missing columns automatically handle ho rahe hain (code mein fix hai)

### **Issue 5: Excel file read nahi ho raha**
**Solution:**
- `openpyxl` install karein: `pip install openpyxl`
- Requirements.txt mein already add hai

---

## 📊 Expected Results

### **Model Training:**
- ✅ Training complete successfully
- ✅ Accuracy: 0.85-0.95 (depends on data)
- ✅ Model file saved
- ✅ Metrics displayed

### **Single Transaction:**
- ✅ Fraud probability: 0.0 to 1.0
- ✅ Confidence score calculated
- ✅ Transaction saved in database

### **Bulk Upload:**
- ✅ All transactions processed
- ✅ Fraud detection applied
- ✅ Results saved

---

## 🎯 Quick Test Checklist

- [ ] Server start ho raha hai
- [ ] User registration/login kaam kar raha hai
- [ ] Sample dataset generate ho raha hai
- [ ] ML model train ho raha hai
- [ ] Model activate ho raha hai
- [ ] Single transaction detection kaam kar raha hai
- [ ] Bulk upload kaam kar raha hai
- [ ] Search/filter functionality kaam kar rahi hai
- [ ] Dashboard properly display ho raha hai
- [ ] API endpoint kaam kar raha hai

---

## 💡 Tips

1. **Pehle sample dataset generate karein** - Testing ke liye easy hai
2. **Model train karke activate karein** - Prediction ke liye zaroori hai
3. **Console logs check karein** - Errors debug karne ke liye
4. **Database check karein** - Data properly save ho raha hai ya nahi
5. **Browser console check karein** - Frontend errors ke liye

---

## 📞 Support

Agar koi issue aaye to:
1. Console mein error message check karein
2. Browser console check karein
3. Database verify karein
4. Model files check karein (`media/ml_models/`)

**Happy Testing! 🚀**


