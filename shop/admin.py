from django.contrib import admin

from shop.models import Category, Product, ProductView, SearchQuery


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'created_at')
    list_filter = ('category',)
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'description')


@admin.register(ProductView)
class ProductViewAdmin(admin.ModelAdmin):
    list_display = ('product', 'user', 'session_key', 'viewed_at')
    list_filter = ('viewed_at',)
    raw_id_fields = ('product', 'user')


@admin.register(SearchQuery)
class SearchQueryAdmin(admin.ModelAdmin):
    list_display = ('query', 'result_count', 'user', 'session_key', 'searched_at')
    list_filter = ('searched_at',)
    search_fields = ('query',)
    raw_id_fields = ('user',)
    readonly_fields = ('searched_at',)
