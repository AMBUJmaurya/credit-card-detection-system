#!/usr/bin/env python3
"""
Setup script for Credit Card Fraud Detection System
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e}")
        print(f"Error output: {e.stderr}")
        return False

def create_directories():
    """Create necessary directories"""
    directories = [
        'media',
        'media/datasets',
        'media/ml_models',
        'static',
        'static/css',
        'static/js',
        'static/images'
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"📁 Created directory: {directory}")

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        sys.exit(1)
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")

def main():
    """Main setup function"""
    print("🚀 Setting up Credit Card Fraud Detection System")
    print("=" * 50)
    
    # Check Python version
    check_python_version()
    
    # Create virtual environment if it doesn't exist
    if not os.path.exists('venv'):
        print("🔄 Creating virtual environment...")
        if run_command('python -m venv venv', 'Creating virtual environment'):
            print("✅ Virtual environment created")
        else:
            print("❌ Failed to create virtual environment")
            sys.exit(1)
    else:
        print("✅ Virtual environment already exists")
    
    # Create necessary directories
    print("\n📁 Creating directories...")
    create_directories()
    
    # Install dependencies
    print("\n📦 Installing dependencies...")
    if os.name == 'nt':  # Windows
        pip_command = 'venv\\Scripts\\pip'
    else:  # Unix/Linux/macOS
        pip_command = 'venv/bin/pip'
    
    if run_command(f'{pip_command} install -r requirements.txt', 'Installing dependencies'):
        print("✅ Dependencies installed successfully")
    else:
        print("❌ Failed to install dependencies")
        sys.exit(1)
    
    # Run Django migrations
    print("\n🗄️ Setting up database...")
    if os.name == 'nt':  # Windows
        python_command = 'venv\\Scripts\\python'
    else:  # Unix/Linux/macOS
        python_command = 'venv/bin/python'
    
    if run_command(f'{python_command} manage.py makemigrations', 'Creating migrations'):
        if run_command(f'{python_command} manage.py migrate', 'Running migrations'):
            print("✅ Database setup completed")
        else:
            print("❌ Failed to run migrations")
            sys.exit(1)
    else:
        print("❌ Failed to create migrations")
        sys.exit(1)
    
    # Collect static files
    print("\n📁 Collecting static files...")
    if run_command(f'{python_command} manage.py collectstatic --noinput', 'Collecting static files'):
        print("✅ Static files collected")
    else:
        print("❌ Failed to collect static files")
    
    print("\n" + "=" * 50)
    print("🎉 Setup completed successfully!")
    print("\n📋 Next steps:")
    print("1. Activate the virtual environment:")
    if os.name == 'nt':  # Windows
        print("   venv\\Scripts\\activate")
    else:  # Unix/Linux/macOS
        print("   source venv/bin/activate")
    
    print("2. Create a superuser (optional):")
    print("   python manage.py createsuperuser")
    
    print("3. Run the development server:")
    print("   python manage.py runserver")
    
    print("4. Access the application:")
    print("   http://localhost:8000")
    
    print("\n📚 For more information, see the README.md file")
    print("=" * 50)

if __name__ == "__main__":
    main() 