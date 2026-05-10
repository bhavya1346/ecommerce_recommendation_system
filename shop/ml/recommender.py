from __future__ import annotations

from collections import Counter

from django.db.models import Count, Q

from shop.models import Product, ProductView


def _product_text(p: Product) -> str:
    return f'{p.category.name} {p.name} {p.description}'


def content_based_similar(product: Product, limit: int = 8) -> list[Product]:
    """TF–IDF cosine similarity over category + name + description."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import linear_kernel

    products = list(Product.objects.select_related('category').order_by('id'))
    if len(products) < 2:
        return []

    try:
        idx = next(i for i, p in enumerate(products) if p.id == product.id)
    except StopIteration:
        return []

    corpus = [_product_text(p) for p in products]
    vectorizer = TfidfVectorizer(stop_words='english', max_features=800)
    matrix = vectorizer.fit_transform(corpus)
    sims = linear_kernel(matrix[idx : idx + 1], matrix).flatten()
    ranked = sorted(
        [(i, float(sims[i])) for i in range(len(products)) if i != idx],
        key=lambda x: x[1],
        reverse=True,
    )
    top_ids = [products[i].id for i, _ in ranked[:limit]]
    order = {pid: j for j, pid in enumerate(top_ids)}
    qs = Product.objects.filter(id__in=top_ids).select_related('category')
    return sorted(qs, key=lambda p: order[p.id])


def co_view_recommendations(product: Product, limit: int = 8) -> list[Product]:
    """
    Item-to-item: products often viewed in the same browsing sessions / by the same users
    after this product was seen (classic 'customers who viewed this also viewed').
    """
    base = ProductView.objects.filter(product=product)
    if not base.exists():
        return []

    user_ids = list(
        base.exclude(user__isnull=True).values_list('user_id', flat=True).distinct()
    )
    session_keys = list(
        base.filter(user__isnull=True)
        .exclude(session_key='')
        .values_list('session_key', flat=True)
        .distinct()
    )

    parts: list[Q] = []
    if user_ids:
        parts.append(Q(user_id__in=user_ids))
    if session_keys:
        parts.append(Q(session_key__in=session_keys))
    if not parts:
        return []

    q = parts[0]
    for part in parts[1:]:
        q |= part

    related = (
        ProductView.objects.filter(q)
        .exclude(product=product)
        .values('product_id')
        .annotate(c=Count('id'))
        .order_by('-c')[: limit + 5]
    )
    counts = {row['product_id']: row['c'] for row in related}
    if not counts:
        return []

    products = list(
        Product.objects.filter(id__in=counts.keys()).select_related('category')
    )
    products.sort(key=lambda p: counts.get(p.id, 0), reverse=True)
    return products[:limit]


def recommendations_for_product(product: Product, limit: int = 8) -> list[Product]:
    """
    Blend co-view signals (when data exists) with content similarity, de-duplicated.
    """
    seen: set[int] = {product.id}
    out: list[Product] = []

    for p in co_view_recommendations(product, limit=limit):
        if p.id not in seen:
            seen.add(p.id)
            out.append(p)

    if len(out) < limit:
        for p in content_based_similar(product, limit=limit * 2):
            if p.id not in seen:
                seen.add(p.id)
                out.append(p)
            if len(out) >= limit:
                break

    return out[:limit]


def recommendations_for_user_history(
    user_id: int | None, session_key: str, limit: int = 8
) -> list[Product]:
    """Personalized strip: based on recently viewed products for this user/session."""
    parts: list[Q] = []
    if user_id:
        parts.append(Q(user_id=user_id))
    if session_key and session_key.strip():
        parts.append(Q(session_key=session_key))
    if not parts:
        return list(
            Product.objects.select_related('category').order_by('-created_at')[:limit]
        )

    q = parts[0]
    for part in parts[1:]:
        q |= part

    recent_views = ProductView.objects.filter(q).order_by('-viewed_at')[:40]
    recent_ids: list[int] = []
    seen: set[int] = set()
    for v in recent_views:
        if v.product_id in seen:
            continue
        seen.add(v.product_id)
        recent_ids.append(v.product_id)
        if len(recent_ids) >= 5:
            break

    if not recent_ids:
        return list(
            Product.objects.select_related('category').order_by('-created_at')[:limit]
        )

    recent_products = list(
        Product.objects.filter(id__in=recent_ids).select_related('category')
    )
    order_map = {pid: i for i, pid in enumerate(recent_ids)}
    recent_products.sort(key=lambda p: order_map[p.id])

    scores: Counter[int] = Counter()
    for p in recent_products:
        for cand in content_based_similar(p, limit=6):
            scores[cand.id] += 1
        for cand in co_view_recommendations(p, limit=6):
            scores[cand.id] += 2

    for pid in recent_ids:
        scores.pop(pid, None)

    if not scores:
        return list(
            Product.objects.select_related('category').order_by('-created_at')[:limit]
        )

    ranked_ids = [pid for pid, _ in scores.most_common(limit * 2)]
    products = list(
        Product.objects.filter(id__in=ranked_ids).select_related('category')
    )
    order = {pid: i for i, pid in enumerate(ranked_ids)}
    products.sort(key=lambda p: order[p.id])
    return products[:limit]


def recommendations_for_search(
    query: str, exclude_ids: set[int], limit: int = 8
) -> list[Product]:
    """
    Recommend products related to the search text (TF–IDF vs catalog) and to the
    items the user already matched, excluding those matches from results.
    """
    query = (query or '').strip()
    if not query:
        return []

    products = list(Product.objects.select_related('category').order_by('id'))
    if not products:
        return []

    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import linear_kernel

    corpus = [_product_text(p) for p in products]
    vectorizer = TfidfVectorizer(stop_words='english', max_features=800)
    matrix = vectorizer.fit_transform(corpus)
    qv = vectorizer.transform([query])
    sims = linear_kernel(qv, matrix).flatten()

    scores: Counter[int] = Counter()
    for i, p in enumerate(products):
        if p.id in exclude_ids:
            continue
        scores[p.id] += float(sims[i])

    matched = [p for p in products if p.id in exclude_ids][:5]
    for m in matched:
        for cand in content_based_similar(m, limit=10):
            if cand.id not in exclude_ids:
                scores[cand.id] += 0.4
        for cand in co_view_recommendations(m, limit=10):
            if cand.id not in exclude_ids:
                scores[cand.id] += 0.65

    ranked_ids = [pid for pid, _ in scores.most_common(limit * 4)]
    if not ranked_ids:
        fallback: list[Product] = []
        order_idx = sorted(
            range(len(products)),
            key=lambda i: float(sims[i]),
            reverse=True,
        )
        for i in order_idx:
            p = products[i]
            if p.id in exclude_ids:
                continue
            fallback.append(p)
            if len(fallback) >= limit:
                break
        return fallback

    out = list(
        Product.objects.filter(id__in=ranked_ids[: limit * 2]).select_related(
            'category'
        )
    )
    order_map = {pid: i for i, pid in enumerate(ranked_ids)}
    out.sort(key=lambda p: order_map.get(p.id, 9999))
    return out[:limit]
