from django.urls import path
from . import views

urlpatterns = [
    # --- الصفحة الرئيسية وتسجيل الدخول (الجديد) ---
    path('', views.landing_page, name='landing'),
    path('logout/', views.logout_view, name='logout'),

    # --- لوحة التحكم الرئيسية ---
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # --- صفحات الأدمن (التي ترث base_admin) ---
    path('dashboard/products/', views.admin_products_view, name='admin_products'),
    path('dashboard/categories/', views.admin_categories_view, name='admin_categories'),
    path('dashboard/prices/', views.admin_prices_view, name='admin_prices'),
    path('dashboard/deficiencies/', views.admin_deficiencies_view, name='admin_deficiencies'),
    path('dashboard/receipts/', views.admin_receipts_view, name='admin_receipts'),
    path('dashboard/reports/', views.admin_reports, name='admin_reports'),
    path('dashboard/change-password/', views.admin_change_password, name='change_password'),

    # ... الروابط السابقة

# إدارة المستخدمين (Admin Only)
    path('dashboard/users/', views.admin_users_view, name='admin_users'),
    path('api/reset-user-password/', views.admin_reset_password_api, name='api_reset_user_password'),

    # --- صفحات خاصة (أضفتها أنت) ---
    path('store/receipts/', views.store_receipts_view, name='store_receipts'),
    path('deficiencies/', views.costum_deficiencies_view, name='deficiencies'),

    # --- صفحة نقطة البيع (POS) ---
    path('pos/', views.pos_page, name='pos_page'),
    path('print-invoice/<int:receipt_id>/', views.print_invoice_view, name='print_invoice'),

    # --- روابط API (الخلفية) ---
    # منتجات
    path('api/get-products/', views.get_products_api, name='api_get_products'),
    path('api/save-product/', views.save_product_api, name='api_save_product'),
    path('api/delete-product/<int:variant_id>/', views.delete_product_api, name='api_delete_product'),
    
    # تصنيفات
    path('api/get-categories/', views.get_categories_api, name='api_get_categories'),
    path('api/save-category/', views.save_category_api, name='api_save_category'),
    path('api/delete-category/<int:cat_id>/', views.delete_category_api, name='api_delete_category'),

    # أمان
    path('api/change-password/', views.change_password_api, name='api_change_password'),
    
    # فواتير
    path('api/create-receipt/', views.create_receipt_api, name='api_create_receipt'),
    path('api/receipt-details/<int:receipt_id>/', views.get_receipt_details_api, name='api_receipt_details'),


    path('api/create-user/', views.admin_create_user_api, name='api_create_user'),



    # ////// الديون 

# الديون
    # روابط الديون
    path('dashboard/debts/', views.debts_view, name='debts'), # غيرنا الاسم ليكون عاماً
    path('api/get-debts/', views.get_debts_api, name='api_get_debts'),
    path('api/save-debt/', views.save_debt_api, name='api_save_debt'),
    path('api/delete-debt/<int:debt_id>/', views.delete_debt_api, name='api_delete_debt'),
    ]