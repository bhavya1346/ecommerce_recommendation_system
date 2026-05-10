from django.urls import path

from shop import views

app_name = 'shop'

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('product/<slug:slug>/', views.ProductDetailView.as_view(), name='product_detail'),
    path('accounts/login/', views.ShopLoginView.as_view(), name='login'),
    path('accounts/logout/', views.ShopLogoutView.as_view(), name='logout'),
    path('accounts/register/', views.RegisterView.as_view(), name='register'),
    # Short URLs (many people try /login/ and get 404 if only /accounts/login/ exists)
    path('login/', views.ShopLoginView.as_view()),
    path('register/', views.RegisterView.as_view()),
    # API endpoints
    path('api/search-autocomplete/', views.search_autocomplete, name='search_autocomplete'),
    path('api/popular-searches/', views.popular_searches, name='popular_searches'),
]
