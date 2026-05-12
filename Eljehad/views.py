from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.models import User
from django.db.models import Sum, F
from django.utils import timezone
from django.http import JsonResponse
from decimal import Decimal
import json

from .models import Category, Product, ProductVariant, Receipt, ReceiptItem

# ==========================================
# 1. دوال مساعدة Helper Functions
# ==========================================

# دالة للتحقق أن المستخدم أدمن
def is_admin(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)

# ==========================================
# 2. المصادقة والهوية (Authentication)
# ==========================================

# صفحة البداية (تسجيل الدخول + معلومات)
# صفحة البداية (تسجيل الدخول + معلومات)

# صفحة البداية (تسجيل الدخول)
def landing_page(request):
    # لو المستخدم مسجل دخوله بالفعل، نوجهه للداشبورد مباشرة
    # هذا يمنع ظهور صفحة الدخول للي مسجل دخوله
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    error_msg = ""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            # بعد الدخول، يذهب للصفحة اللي كان طلبها أو للداشبورد
            next_url = request.GET.get('next', 'dashboard')
            return redirect(next_url)
        else:
            error_msg = "اسم المستخدم أو كلمة المرور غير صحيحة"
            
    return render(request, 'landing.html', {'error': error_msg})

# تسجيل الخروج
def logout_view(request):
    logout(request)
    return redirect('landing')

# ==========================================
# 3. الصفحات الرئيسية (Main Views)
# ==========================================

# لوحة التحكم (Dashboard)
@login_required
def dashboard(request):
    total_sales = Receipt.objects.aggregate(Sum('totalcost'))['totalcost__sum'] or 0
    total_profit = Receipt.objects.aggregate(Sum('totalnp'))['totalnp__sum'] or 0
    total_orders = Receipt.objects.count()
    alerts_count = ProductVariant.objects.filter(quantity__lte=F('minimal_value')).count()
    recent_receipts = Receipt.objects.all().order_by('-date_sell')[:5]
    shortage_items = ProductVariant.objects.filter(quantity__lte=F('minimal_value')).select_related('product')[:5]
    all_products = ProductVariant.objects.all().select_related('product', 'product__category').order_by('-quantity')

    context = {
        'total_sales': total_sales,
        'total_profit': total_profit,
        'total_orders': total_orders,
        'alerts_count': alerts_count,
        'recent_receipts': recent_receipts,
        'shortage_items': shortage_items,
        'all_products': all_products
    }
    return render(request, 'store/dashboard.html', context)

# صفحة المتجر (Shop)
@login_required
def shop_page(request):
    categories = Category.objects.all()
    products = ProductVariant.objects.all().select_related('product', 'product__category')
    category_id = request.GET.get('category')
    if category_id:
        products = products.filter(product__category_id=category_id)
    context = {'categories': categories, 'products': products}
    return render(request, 'store/shop.html', context)

# صفحة نقطة البيع (POS)
@login_required
def pos_page(request):
    variants = ProductVariant.objects.filter(quantity__gt=0).select_related('product', 'product__category')
    categories = Category.objects.all()
    products_list = []
    for v in variants:
        products_list.append({
            'id': v.id, 'name': v.product.material, 'size': v.size,
            'cat': v.product.category.name, 'price': float(v.sell_cost),
            'cost': float(v.buy_cost), 'stock': v.quantity,
        })
    context = {'products_json': json.dumps(products_list), 'categories': categories}
    return render(request, 'store/pos.html', context)

# ==========================================
# 4. صفحات الأدمن (Admin Pages) - محمية
# ==========================================

@login_required
@user_passes_test(is_admin)
def admin_products_view(request):
    categories = Category.objects.all()
    return render(request, 'admin/products.html', {'categories': categories})

@login_required
@user_passes_test(is_admin)
def admin_categories_view(request):
    return render(request, 'admin/categories.html')

@login_required
@user_passes_test(is_admin)
def admin_prices_view(request):
    return render(request, 'admin/prices.html')

@login_required
@user_passes_test(is_admin)
def admin_deficiencies_view(request):
    shortages = ProductVariant.objects.filter(quantity__lte=F('minimal_value')).select_related('product', 'product__category')
    return render(request, 'admin/deficiencies.html', {'shortages': shortages})

@login_required
def costum_deficiencies_view(request):
    shortages = ProductVariant.objects.filter(quantity__lte=F('minimal_value')).select_related('product', 'product__category')
    return render(request, 'store/deficiencies.html', {'shortages': shortages})

@login_required
@user_passes_test(is_admin)
def admin_receipts_view(request):
    total_orders = Receipt.objects.count()
    total_amount = Receipt.objects.aggregate(Sum('totalcost'))['totalcost__sum'] or 0
    receipts = Receipt.objects.all().order_by('-date_sell')
    context = {'total_orders': total_orders, 'total_amount': total_amount, 'receipts': receipts}
    return render(request, 'admin/receipts.html', context)

@login_required
def store_receipts_view(request):
    total_orders = Receipt.objects.count()
    total_amount = Receipt.objects.aggregate(Sum('totalcost'))['totalcost__sum'] or 0
    receipts = Receipt.objects.all().order_by('-date_sell')
    context = {'total_orders': total_orders, 'total_amount': total_amount, 'receipts': receipts}
    return render(request, 'store/receipts.html', context)

@login_required
@user_passes_test(is_admin)
def admin_reports(request):
    total_sales = Receipt.objects.aggregate(Sum('totalcost'))['totalcost__sum'] or 0
    total_invoices = Receipt.objects.count()
    total_products = ProductVariant.objects.count()
    variants = ProductVariant.objects.all().select_related('product', 'product__category')
    products_data = []
    for v in variants:
        margin = 0
        if v.buy_cost > 0:
            margin = round(((v.sell_cost - v.buy_cost) / v.buy_cost) * 100, 1)
        products_data.append({
            'name': v.product.material, 'specs': v.size, 'category': v.product.category.name,
            'margin': margin, 'stock': v.quantity, 'sell_price': v.sell_cost
        })
    context = {
        'total_sales': total_sales, 'total_invoices': total_invoices,
        'total_products': total_products, 'products_data': products_data,
    }
    return render(request, 'admin/reports.html', context)

@login_required
def admin_change_password(request):
    return render(request, 'admin/change_password.html')

# ==========================================
# 5. إدارة المستخدمين (Admin Only)
# ==========================================

@login_required
@user_passes_test(is_admin)
def admin_users_view(request):
    users = User.objects.all()
    context = {'users': users}
    return render(request, 'admin/users.html', context)

@login_required
@user_passes_test(is_admin)
def admin_reset_password_api(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user_id = data.get('user_id')
            new_pass = data.get('new_password')
            
            user = User.objects.get(id=user_id)
            user.set_password(new_pass)
            user.save()
            
            return JsonResponse({'status': 'success', 'msg': f'تم تغيير كلمة مرور المستخدم: {user.username}'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'msg': str(e)})
    return JsonResponse({'status': 'error', 'msg': 'Invalid Request'})

# ==========================================
# 6. الطباعة (Printing)
# ==========================================

@login_required
def print_invoice_view(request, receipt_id):
    receipt = get_object_or_404(Receipt, id=receipt_id)
    items = ReceiptItem.objects.filter(receipt=receipt).select_related('productvariant__product')
    return render(request, 'store/print_invoice.html', {'receipt': receipt, 'items': items})

# ==========================================
# 7. روابط API (Backend Endpoints)
# ==========================================

# --- المنتجات ---
@login_required
def get_products_api(request):
    variants = ProductVariant.objects.all().select_related('product', 'product__category')
    data = []
    for v in variants:
        data.append({
            'id': v.id, 'name': v.product.material, 'specs': v.size,
            'category': v.product.category.name if v.product.category else '-',
            'price': float(v.sell_cost), 'cost': float(v.buy_cost),
            'quantity': v.quantity, 'min_limit': v.minimal_value,
            'cat_id': v.product.category.id if v.product.category else None
        })
    return JsonResponse({'status': 'success', 'data': data})

@login_required
def save_product_api(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            prod_id = data.get('id')
            
            # تحديث جزئي (للأسعار)
            if prod_id and data.get('update_type') == 'partial':
                variant = ProductVariant.objects.get(id=prod_id)
                variant.buy_cost = data.get('buy_cost', variant.buy_cost)
                variant.sell_cost = data.get('sell_cost', variant.sell_cost)
                variant.save()
                return JsonResponse({'status': 'success', 'msg': 'تم تحديث السعر بنجاح'})

            # تحديث كامل
            name = data.get('name'); specs = data.get('specs')
            cat_id = data.get('category'); price = data.get('price')
            cost = data.get('cost'); qty = data.get('quantity')
            min_limit = data.get('min_limit')
            category = Category.objects.get(id=cat_id)
            
            if prod_id:
                variant = ProductVariant.objects.get(id=prod_id)
                variant.product.material = name
                variant.product.category = category
                variant.product.save()
                variant.size = specs; variant.sell_cost = price
                variant.buy_cost = cost; variant.quantity = qty
                variant.minimal_value = min_limit
                variant.save()
                msg = "تم التعديل بنجاح"
            else:
                product = Product.objects.create(material=name, category=category)
                ProductVariant.objects.create(
                    product=product, size=specs, sell_cost=price,
                    buy_cost=cost, quantity=qty, minimal_value=min_limit, company_name="عام"
                )
                msg = "تمت الإضافة بنجاح"
            return JsonResponse({'status': 'success', 'msg': msg})
        except Exception as e:
            return JsonResponse({'status': 'error', 'msg': str(e)})
    return JsonResponse({'status': 'error', 'msg': 'Invalid Request'})

@login_required
def delete_product_api(request, variant_id):
    try:
        variant = ProductVariant.objects.get(id=variant_id)
        variant.delete()
        return JsonResponse({'status': 'success', 'msg': 'تم الحذف'})
    except:
        return JsonResponse({'status': 'error', 'msg': 'خطأ في الحذف'})

# --- التصنيفات ---
@login_required
def get_categories_api(request):
    data = [{'id': c.id, 'name': c.name, 'color': c.color if c.color else '#3b82f6'} for c in Category.objects.all()]
    return JsonResponse({'status': 'success', 'data': data})

@login_required
def save_category_api(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            cat_id = data.get('id')
            name = data.get('name'); color = data.get('color')
            if cat_id:
                cat = Category.objects.get(id=cat_id)
                cat.name = name; cat.color = color; cat.save()
                msg = "تم التعديل بنجاح"
            else:
                Category.objects.create(name=name, color=color)
                msg = "تمت الإضافة بنجاح"
            return JsonResponse({'status': 'success', 'msg': msg})
        except Exception as e:
            return JsonResponse({'status': 'error', 'msg': str(e)})
    return JsonResponse({'status': 'error', 'msg': 'Invalid Request'})

@login_required
def delete_category_api(request, cat_id):
    try:
        Category.objects.get(id=cat_id).delete()
        return JsonResponse({'status': 'success', 'msg': 'تم الحذف'})
    except:
        return JsonResponse({'status': 'error', 'msg': 'خطأ في الحذف'})

# --- الفواتير ---
@login_required
def create_receipt_api(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            items = data.get('items', [])
            discount = Decimal(str(data.get('discount', '0')))
            if not items:
                return JsonResponse({'status': 'error', 'msg': 'سلة المشتريات فارغة'})

            total_cost = Decimal('0'); total_profit = Decimal('0')
            receipt = Receipt.objects.create(
                date_sell=timezone.now(), discount=discount,
                totalcost=Decimal('0'), totalnp=Decimal('0')
            )
            
            for item in items:
                variant = ProductVariant.objects.get(id=item.get('id'))
                qty = int(item.get('qty', 1))
                if variant.quantity < qty:
                    return JsonResponse({'status': 'error', 'msg': f'الكمية غير كافية لـ {variant.product.material}'})
                
                item_total = variant.sell_cost * qty
                item_cost = variant.buy_cost * qty
                
                ReceiptItem.objects.create(
                    receipt=receipt, productvariant=variant, quantity=qty,
                    price=variant.sell_cost, cost=variant.buy_cost,
                    total=item_total, profit=item_total - item_cost
                )
                variant.quantity -= qty; variant.save()
                total_cost += item_total
                total_profit += (item_total - item_cost)
            
            receipt.totalcost = total_cost - discount
            receipt.totalnp = total_profit
            receipt.save()
            return JsonResponse({'status': 'success', 'msg': 'تمت عملية البيع بنجاح', 'receipt_id': receipt.id})
        except Exception as e:
            return JsonResponse({'status': 'error', 'msg': str(e)})
    return JsonResponse({'status': 'error', 'msg': 'Invalid Request'})

@login_required
def get_receipt_details_api(request, receipt_id):
    try:
        receipt = Receipt.objects.get(id=receipt_id)
        items = ReceiptItem.objects.filter(receipt=receipt).select_related('productvariant__product')
        items_list = [{
            'name': item.productvariant.product.material,
            'specs': item.productvariant.size,
            'qty': item.quantity,
            'price': float(item.price),
            'total': float(item.total)
        } for item in items]
        data = {
            'id': receipt.id, 'date': receipt.date_sell.strftime('%Y-m-d %H:%M'),
            'total': float(receipt.totalcost), 'discount': receipt.discount, 'items': items_list
        }
        return JsonResponse({'status': 'success', 'data': data})
    except Exception as e:
        return JsonResponse({'status': 'error', 'msg': str(e)})

# --- الأمان ---
@login_required
def change_password_api(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user = request.user
            if not user.check_password(data.get('old_password')):
                return JsonResponse({'status': 'error', 'msg': 'كلمة المرور الحالية غير صحيحة'})
            if data.get('new_password') != data.get('confirm_password'):
                return JsonResponse({'status': 'error', 'msg': 'كلمة المرور الجديدة غير متطابقة'})
            user.set_password(data.get('new_password'))
            user.save()
            update_session_auth_hash(request, user)
            return JsonResponse({'status': 'success', 'msg': 'تم تغيير كلمة المرور بنجاح'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'msg': str(e)})
    return JsonResponse({'status': 'error', 'msg': 'Invalid Request'})






# API لإنشاء مستخدم جديد (للأدمن فقط)
@user_passes_test(is_admin)
def admin_create_user_api(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get('username')
            password = data.get('password')
            is_staff = data.get('is_staff', False) # هل هو أدمن أم كاشير؟

            if User.objects.filter(username=username).exists():
                 return JsonResponse({'status': 'error', 'msg': 'اسم المستخدم موجود بالفعل!'})

            user = User.objects.create_user(username=username, password=password)
            user.is_staff = is_staff # لو True يبقى أدمن، لو False يبقى كاشير
            user.save()

            return JsonResponse({'status': 'success', 'msg': f'تم إنشاء المستخدم: {username}'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'msg': str(e)})
    return JsonResponse({'status': 'error', 'msg': 'Invalid Request'})



from .models import Debt

# --- صفحة الديون ---
@login_required
@user_passes_test(is_admin)
def admin_debts_view(request):
    return render(request, 'admin/debts.html')

# --- API لجلب الديون ---
@login_required
@user_passes_test(is_admin)
def get_debts_api(request):
    debts = Debt.objects.all().order_by('-date_added')
    data = []
    for d in debts:
        data.append({
            'id': d.id,
            'name': d.debtor_name,
            'amount': float(d.amount),
            'date_added': d.date_added.strftime('%Y-%m-%d'),
            'date_modified': d.date_modified.strftime('%Y-%m-%d %H:%M')
        })
    return JsonResponse({'status': 'success', 'data': data})

# --- API لحفظ الدين (إضافة/تعديل) ---
# --- صفحة الديون (مشتركة بين الأدمن والكاشير) ---
@login_required
def debts_view(request):
    # الأدمن والكاشير يدخلون نفس الصفحة
    return render(request, 'admin/debts.html')

# --- API جلب الديون (مشترك) ---
@login_required
def get_debts_api(request):
    debts = Debt.objects.all().order_by('-date_added')
    data = []
    for d in debts:
        data.append({
            'id': d.id,
            'name': d.debtor_name,
            'amount': float(d.amount),
            'date_added': d.date_added.strftime('%Y-%m-%d'),
            'date_modified': d.date_modified.strftime('%Y-%m-%d %H:%M')
        })
    return JsonResponse({'status': 'success', 'data': data})

# --- API حفظ الدين (إضافة للجميع، تعديل للأدمن فقط) ---
@login_required
def save_debt_api(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            debt_id = data.get('id')
            name = data.get('name')
            amount = data.get('amount')

            # لو فيه ID يبقى عملية تعديل -> نتحقق من الصلاحية
            if debt_id:
                if not (request.user.is_staff or request.user.is_superuser):
                    return JsonResponse({'status': 'error', 'msg': 'ليس لديك صلاحية التعديل'}, status=403)
                
                debt = Debt.objects.get(id=debt_id)
                debt.debtor_name = name
                debt.amount = amount
                debt.save()
                msg = "تم التعديل بنجاح"
            else:
                # عملية إضافة -> مسموح للجميع
                Debt.objects.create(debtor_name=name, amount=amount)
                msg = "تمت الإضافة بنجاح"
            
            return JsonResponse({'status': 'success', 'msg': msg})
        except Exception as e:
            return JsonResponse({'status': 'error', 'msg': str(e)})
    return JsonResponse({'status': 'error', 'msg': 'Invalid Request'})

# --- API الحذف (أدمن فقط) ---
@login_required
@user_passes_test(is_admin)
def delete_debt_api(request, debt_id):
    try:
        Debt.objects.get(id=debt_id).delete()
        return JsonResponse({'status': 'success', 'msg': 'تم الحذف'})
    except:
        return JsonResponse({'status': 'error', 'msg': 'خطأ في الحذف'})