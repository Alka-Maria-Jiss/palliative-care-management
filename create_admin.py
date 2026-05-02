import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palliative_care.settings')
django.setup()

from core.models import CustomUser

def create_admin():
    username = 'admin'
    email = 'admin@gmail.com'
    password = 'adminpassword'
    
    if not CustomUser.objects.filter(username=username).exists():
        user = CustomUser.objects.create_superuser(
            username=username,
            email=email,
            password=password,
            role='ADMIN'
        )
        print(f"Superuser '{username}' created with role ADMIN.")
    else:
        print(f"User '{username}' already exists.")

if __name__ == '__main__':
    create_admin()
