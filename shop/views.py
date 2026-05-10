from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.csrf import csrf_exempt
from django.views.generic import ListView, TemplateView

from shop.forms import RegisterForm
from shop.ml.recommender import (
    recommendations_for_product,
    recommendations_for_search,
    recommendations_for_user_history,
)
from shop.models import Product, ProductView, SearchQuery


def _ensure_session_key(request):
    if not request.session.session_key:
        request.session.create()


def record_product_view(request, product: Product) -> None:
    if request.user.is_authenticated:
        ProductView.objects.create(product=product, user=request.user)
    else:
        _ensure_session_key(request)
        ProductView.objects.create(
            product=product,
            user=None,
            session_key=request.session.session_key or '',
        )


def record_search_query(request, query: str, result_count: int) -> None:
    """Track search queries for analytics."""
    if query.strip():
        _ensure_session_key(request)
        SearchQuery.objects.create(
            query=query,
            user=request.user if request.user.is_authenticated else None,
            session_key=request.session.session_key or '',
            result_count=result_count,
        )


def get_popular_products(limit=5):
    """Get products sorted by view count."""
    return Product.objects.select_related('category').annotate(
        view_count=Count('views', distinct=True)
    ).order_by('-view_count')[:limit]


def get_search_suggestions(query: str, limit=8):
    """Get product suggestions for search autocomplete."""
    if not query.strip() or len(query) < 2:
        return []
    q = query.strip()
    return Product.objects.filter(
        Q(name__icontains=q) | Q(description__icontains=q) | Q(category__name__icontains=q)
    ).select_related('category').values('id', 'name', 'slug', 'price')[:limit]


class HomeView(ListView):
    model = Product
    template_name = 'shop/home.html'
    context_object_name = 'products'
    paginate_by = 20

    def get_queryset(self):
        qs = Product.objects.select_related('category').annotate(
            view_count=Count('views', distinct=True)
        )
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(
                Q(name__icontains=q)
                | Q(description__icontains=q)
                | Q(category__name__icontains=q)
            )
        
        return qs.order_by('-view_count', 'name')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        q = self.request.GET.get('q', '').strip()

        ctx['search_query'] = q

        if q:
            record_search_query(self.request, q, self.get_queryset().count())
            matched_ids = set(self.get_queryset().values_list('id', flat=True))
            if matched_ids:
                ctx['similar_products'] = recommendations_for_search(
                    q, exclude_ids=matched_ids, limit=20
                )
                ctx['rec_blurb'] = 'Similar products and related items to your search'
            else:
                ctx['similar_products'] = get_popular_products(limit=20)
                ctx['rec_blurb'] = 'No exact matches found — try these popular items'
        else:
            sk = self.request.session.session_key or ''
            ctx['similar_products'] = recommendations_for_user_history(
                self.request.user.id if self.request.user.is_authenticated else None,
                sk,
                limit=20,
            )
            ctx['rec_blurb'] = (
                'Inspired by what you have viewed recently on NovaMart.'
            )

        return ctx


class ProductDetailView(TemplateView):
    template_name = 'shop/product_detail.html'

    def get(self, request, *args, **kwargs):
        self.product = get_object_or_404(
            Product.objects.select_related('category'), slug=kwargs['slug']
        )
        record_product_view(request, self.product)
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['product'] = self.product
        ctx['recommendations'] = recommendations_for_product(self.product, limit=8)
        recent = (
            ProductView.objects.filter(product=self.product)
            .select_related('user')
            .order_by('-viewed_at')[:15]
        )
        ctx['recent_views'] = recent
        return ctx


class RegisterView(TemplateView):
    template_name = 'shop/register.html'

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('shop:home')
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        ctx = {'form': RegisterForm()}
        return render(request, self.template_name, ctx)

    def post(self, request, *args, **kwargs):
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created. You are now signed in.')
            return redirect('shop:home')
        return render(request, self.template_name, {'form': form})


class ShopLoginView(LoginView):
    template_name = 'shop/login.html'
    redirect_authenticated_user = True
    success_url = reverse_lazy('shop:home')


class ShopLogoutView(LogoutView):
    next_page = 'shop:home'


@csrf_exempt
def search_autocomplete(request):
    """API endpoint for search autocomplete suggestions."""
    query = request.GET.get('q', '').strip()
    suggestions = get_search_suggestions(query, limit=8)
    return JsonResponse({
        'suggestions': list(suggestions)
    })


@csrf_exempt
def popular_searches(request):
    """API endpoint for popular searches."""
    popular = SearchQuery.objects.values('query').annotate(
        count=Count('id')
    ).order_by('-count')[:5]
    return JsonResponse({
        'searches': list(popular)
    })
