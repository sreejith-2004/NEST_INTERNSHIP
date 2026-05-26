# ── Add this import at the top of your urls.py ──
from your_app import views   # replace 'your_app' with your actual app name

# ── Add these paths inside urlpatterns = [ ... ] ──
urlpatterns = [
    path('',                views.expenses,      name='expenses'),
    path('set_budget/',     views.set_budget,    name='set_budget'),      # ← NEW
    path('update_expense/<int:id>/', views.update_expense, name='update_expense'),
    path('delete_expense/<int:id>/', views.delete_expense, name='delete_expense'),
    path('login/',          views.login_page,    name='login'),
    path('register/',       views.register_page, name='register'),
    path('logout/',         views.custom_logout, name='logout'),
    path('pdf/',            views.pdf,           name='pdf'),
]
