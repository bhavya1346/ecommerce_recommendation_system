from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils.text import slugify

from shop.models import Category, Product

# Prices are Indian Rupees (INR). Re-run this command to sync demo data (update_or_create by slug).

DEMO = [
    (
        'Electronics',
        [
            (
                'Wireless Noise-Canceling Headphones',
                'Over-ear headphones with 30-hour battery and plush ear cups for long sessions.',
                '7499',
                'https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=600',
            ),
            (
                '4K Action Camera',
                'Waterproof sports camera with stabilization and voice control.',
                '20699',
                'https://images.unsplash.com/photo-1526170375885-4d8ecf77b99f?w=600',
            ),
            (
                'Mechanical Keyboard',
                'Compact layout with hot-swappable switches and RGB backlight.',
                '9999',
                'https://images.unsplash.com/photo-1587829741301-dc798b83add3?w=600',
            ),
            (
                'USB-C Fast Charger 65W',
                'GaN charger for laptop, tablet, and phone with foldable prongs.',
                '3799',
                'https://images.unsplash.com/photo-1583863788434-e58a36330cf0?w=600',
            ),
            (
                'Smart Fitness Watch',
                'Heart rate, SpO2, sleep tracking, and week-long battery.',
                '10799',
                'https://images.unsplash.com/photo-1579586337278-3befd40fd17a?w=600',
            ),
            (
                'Portable Bluetooth Speaker',
                '360 sound, IPX7 waterproof, 12-hour playtime for outdoor parties.',
                '6599',
                'https://images.unsplash.com/photo-1608043152269-423dbba4e7e2?w=600',
            ),
            (
                'Wireless Earbuds Pro',
                'Active noise cancellation with charging case and low-latency mode.',
                '4999',
                'https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=600',
            ),
            (
                'Webcam Full HD',
                '1080p autofocus with stereo mics for video calls and streaming.',
                '4599',
                'https://images.unsplash.com/photo-1587826080692-6f32d84c0b6d?w=600',
            ),
            (
                'Power Bank 20000mAh',
                'Dual USB-C PD output, slim design for travel.',
                '2199',
                'https://images.unsplash.com/photo-1609091839311-d5365f9ff1c5?w=600',
            ),
        ],
    ),
    (
        'Mobile & Accessories',
        [
            (
                'Tempered Glass Screen Guard Pack',
                'Pack of 2 edge-to-edge guards with alignment tray.',
                '399',
                'https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=600',
            ),
            (
                'Silicone Phone Case Clear',
                'Shock-absorbing bumper with yellowing-resistant back.',
                '599',
                'https://images.unsplash.com/photo-1601784551446-20c9e07cdbdb?w=600',
            ),
            (
                'Phone Tripod Mini',
                'Pocket tripod with Bluetooth remote for reels and selfies.',
                '1299',
                'https://images.unsplash.com/photo-1516035069371-29a1b244cc32?w=600',
            ),
            (
                'Car Phone Mount Magnetic',
                'Vent mount with strong magnets and cable clip.',
                '899',
                'https://images.unsplash.com/photo-1583394838336-acd977736f90?w=600',
            ),
        ],
    ),
    (
        'Home',
        [
            (
                'Ceramic Pour-Over Coffee Set',
                'Minimal dripper and server for manual brewing enthusiasts.',
                '3499',
                'https://images.unsplash.com/photo-1517668808822-9ebb02f2a0e6?w=600',
            ),
            (
                'Linen Throw Blanket',
                'Breathable linen blend in soft neutral tones.',
                '5699',
                'https://images.unsplash.com/photo-1580301762395-21f2962a0503?w=600',
            ),
            (
                'Scented Soy Candle Set',
                'Three calming scents: lavender, vanilla, and sandalwood.',
                '2999',
                'https://images.unsplash.com/photo-1602874801006-bd458b1b8cfb?w=600',
            ),
            (
                'Indoor Plant Stand Trio',
                'Mid-century metal stands for small pots and succulents.',
                '4499',
                'https://images.unsplash.com/photo-1485955900006-10f4d324d411?w=600',
            ),
            (
                'LED Desk Lamp Dimmable',
                'Eye-care light with touch controls and USB charging port.',
                '1899',
                'https://images.unsplash.com/photo-1507473885765-e6ed057f782c?w=600',
            ),
        ],
    ),
    (
        'Outdoors',
        [
            (
                'Ultralight Hiking Backpack',
                '28L capacity with ventilated back panel for day hikes.',
                '7899',
                'https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=600',
            ),
            (
                'Insulated Stainless Bottle',
                'Keeps drinks cold 24h or hot 12h; leak-proof cap.',
                '2899',
                'https://images.unsplash.com/photo-1602143407151-7111542de6e8?w=600',
            ),
            (
                'Camping LED Lantern',
                'Rechargeable, dimmable, and magnetic base for tents.',
                '2299',
                'https://images.unsplash.com/photo-1504280390367-361c6d9f38f4?w=600',
            ),
            (
                'Travel Yoga Mat',
                'Foldable, non-slip surface for hotel rooms and parks.',
                '3199',
                'https://images.unsplash.com/photo-1601925260368-ae2f83cf8b7f?w=600',
            ),
        ],
    ),
    (
        'Fashion',
        [
            (
                'Cotton Crewneck Sweater',
                'Soft knit for layering; machine washable in heather gray.',
                '5199',
                'https://images.unsplash.com/photo-1576566588028-4147f3842f27?w=600',
            ),
            (
                'Leather Crossbody Bag',
                'Compact bag with adjustable strap and brass hardware.',
                '7299',
                'https://images.unsplash.com/photo-1548036328-c9fa89d128fa?w=600',
            ),
            (
                'Running Shoes Lightweight',
                'Breathable mesh and cushioned sole for daily training.',
                '9199',
                'https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=600',
            ),
            (
                'Polarized Sunglasses',
                'UV400 lenses in a classic wayfarer frame.',
                '3999',
                'https://images.unsplash.com/photo-1572635196237-14b3f281503f?w=600',
            ),
            (
                'Cotton Kurta Set',
                'Light ethnic wear with straight pants; festive and daily wear.',
                '2499',
                'https://images.unsplash.com/photo-1596755094514-f87d340867b2?w=600',
            ),
        ],
    ),
    (
        'Kitchen',
        [
            (
                'Nonstick Cookware Set',
                'Five-piece set with glass lids and stay-cool handles.',
                '12099',
                'https://images.unsplash.com/photo-1584990349688-0025a0f02cd3?w=600',
            ),
            (
                'Chef Knife German Steel',
                '8-inch blade with ergonomic grip and edge guard.',
                '5999',
                'https://images.unsplash.com/photo-1593618998160-e34014e67546?w=600',
            ),
            (
                'Electric Kettle Glass',
                '1.7L borosilicate glass with temperature presets.',
                '4599',
                'https://images.unsplash.com/photo-1563822249366-3c44d2f93e4a?w=600',
            ),
            (
                'Cast Iron Dosa Tawa',
                'Pre-seasoned flat griddle for dosas, rotis, and crepes.',
                '1699',
                'https://images.unsplash.com/photo-1556911220-bff31c812dba?w=600',
            ),
        ],
    ),
    (
        'Books',
        [
            (
                'Python Data Science Handbook',
                'Intro to NumPy, pandas, and scikit-learn with examples.',
                '899',
                'https://images.unsplash.com/photo-1544947950-fa07a98d237f?w=600',
            ),
            (
                'World Atlas Illustrated',
                'Large maps and cultural notes for every region.',
                '1299',
                'https://images.unsplash.com/photo-1524995997946-a1c2e315a42f?w=600',
            ),
            (
                'Meditation and Mindfulness Guide',
                'Daily exercises and breathing techniques for beginners.',
                '499',
                'https://images.unsplash.com/photo-1512820790803-83ca734da794?w=600',
            ),
        ],
    ),
    (
        'Beauty',
        [
            (
                'Vitamin C Face Serum',
                'Brightening serum with hyaluronic acid; 30ml dropper bottle.',
                '2799',
                'https://images.unsplash.com/photo-1620916566398-39f1143ab7be?w=600',
            ),
            (
                'Argan Oil Hair Mask',
                'Deep conditioning treatment for dry and frizzy hair.',
                '2199',
                'https://images.unsplash.com/photo-1526947425960-945c224e48c5?w=600',
            ),
            (
                'SPF 50 Sunscreen Lotion',
                'Broad spectrum, water resistant 80 minutes, non-greasy.',
                '699',
                'https://images.unsplash.com/photo-1556228720-195a672e8a03?w=600',
            ),
        ],
    ),
    (
        'Sports',
        [
            (
                'Tennis Racket Graphite',
                'Lightweight frame with pre-strung nylon for recreational play.',
                '6999',
                'https://images.unsplash.com/photo-1622163642998-1ea49b0e89f5?w=600',
            ),
            (
                'Adjustable Dumbbells Pair',
                'Quick dial from 2kg to 12kg per hand for home workouts.',
                '16599',
                'https://images.unsplash.com/photo-1583454110551-21f2fa2afe61?w=600',
            ),
            (
                'Foam Roller Massage',
                'High-density EPP roller for recovery after training.',
                '1999',
                'https://images.unsplash.com/photo-1600880292203-757bb62b4baf?w=600',
            ),
        ],
    ),
    (
        'Toys & Games',
        [
            (
                'Building Blocks 100 Pieces',
                'Colorful STEM blocks with storage tub for ages 3+.',
                '1299',
                'https://images.unsplash.com/photo-1558060370-d644479cb6f7?w=600',
            ),
            (
                'Strategy Board Game',
                'Family-friendly 2–6 players; 45-minute play time.',
                '2499',
                'https://images.unsplash.com/photo-1611996575749-79a3a250f948?w=600',
            ),
        ],
    ),
    (
        'Stationery',
        [
            (
                'Notebook Pack A5 Ruled',
                'Pack of 3 stitched notebooks, 160 pages each.',
                '349',
                'https://images.unsplash.com/photo-1517842645767-c639b880efb6?w=600',
            ),
            (
                'Gel Pen Set 12 Colors',
                'Smooth 0.7mm tips for journaling and notes.',
                '299',
                'https://images.unsplash.com/photo-1585336261022-680e295ce3fe?w=600',
            ),
        ],
    ),
    (
        'Appliances',
        [
            (
                'Room Air Purifier Compact',
                'HEPA filter for small bedrooms; night mode and timer.',
                '8999',
                'https://images.unsplash.com/photo-1585771724684-38269d6639fd?w=600',
            ),
            (
                'Handheld Vacuum Cleaner',
                'Cordless with crevice tool for home and car.',
                '5499',
                'https://images.unsplash.com/photo-1558317374-067fb5f30001?w=600',
            ),
        ],
    ),
]


class Command(BaseCommand):
    help = 'Create or update NovaMart demo categories and products (prices in INR).'

    def handle(self, *args, **options):
        created = 0
        updated = 0
        for cat_name, items in DEMO:
            cat, _ = Category.objects.get_or_create(
                slug=slugify(cat_name), defaults={'name': cat_name}
            )
            for title, desc, price, img in items:
                slug = slugify(title)
                obj, was_created = Product.objects.update_or_create(
                    slug=slug,
                    defaults={
                        'category': cat,
                        'name': title,
                        'description': desc,
                        'price': Decimal(price),
                        'image_url': img,
                    },
                )
                if was_created:
                    created += 1
                else:
                    updated += 1
        self.stdout.write(
            self.style.SUCCESS(
                f'NovaMart catalog synced. New: {created}, updated: {updated}.'
            )
        )
