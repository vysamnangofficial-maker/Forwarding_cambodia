# Camstar CO Tracking Notebook

## សាកលើកុំព្យូទ័រ
    pip install -r requirements.txt
    flask --app app run
បើក http://127.0.0.1:5000 ពាក្យសម្ងាត់សាកល្បង: admin

## Deploy លើ Render
1. បង្កើត Database Postgres (ឧ. neon.tech) ហើយ copy connection string
2. Upload ឯកសារទាំងអស់ទៅ GitHub repository (ឲ្យ app.py នៅខាងក្រៅគេ)
3. នៅ Render: New > Blueprint > ជ្រើស repository
4. បំពេញ APP_PASSWORD (ពាក្យសម្ងាត់វែង) និង DATABASE_URL (ពីជំហានទី 1)
5. រង់ចាំ Deploy ចប់ ហើយបើក link .onrender.com
