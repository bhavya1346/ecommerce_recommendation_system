from django.conf import settings
from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)

    class Meta:
        verbose_name_plural = 'categories'
        ordering = ['name']

    def __str__(self) -> str:
        return self.name


class Product(models.Model):
    category = models.ForeignKey(
        Category, related_name='products', on_delete=models.CASCADE
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    image_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self) -> str:
        return self.name


class ProductView(models.Model):
    """Records each product page view (like typical e-commerce analytics)."""

    product = models.ForeignKey(
        Product, related_name='views', on_delete=models.CASCADE
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        related_name='product_views',
        on_delete=models.SET_NULL,
    )
    session_key = models.CharField(max_length=40, blank=True, db_index=True)
    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-viewed_at']
        indexes = [
            models.Index(fields=['product', '-viewed_at']),
            models.Index(fields=['user', '-viewed_at']),
        ]

    def __str__(self) -> str:
        who = self.user.username if self.user_id else self.session_key or 'anonymous'
        return f'{who} → {self.product_id} @ {self.viewed_at}'


class SearchQuery(models.Model):
    """Track search queries for analytics."""

    query = models.CharField(max_length=200, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        related_name='search_queries',
        on_delete=models.SET_NULL,
    )
    session_key = models.CharField(max_length=40, blank=True, db_index=True)
    searched_at = models.DateTimeField(auto_now_add=True)
    result_count = models.IntegerField(default=0)

    class Meta:
        ordering = ['-searched_at']
        indexes = [
            models.Index(fields=['query', '-searched_at']),
            models.Index(fields=['-searched_at']),
        ]

    def __str__(self) -> str:
        return f'"{self.query}" ({self.result_count} results)'
