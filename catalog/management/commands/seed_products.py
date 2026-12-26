import json
import random

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection, transaction
from django.utils.text import slugify

from catalog.models import Category, Product, Tag

SAMPLE_FILE = settings.BASE_DIR / "catalog" / "data" / "products.json"
BATCH_SIZE = 5_000

# Vocabulary for generated products.
MATERIALS = ["Steel", "Copper", "Aluminum", "Brass", "Plastic", "Rubber", "Nylon", "Zinc"]
STYLES = ["Compact", "Heavy-Duty", "Adjustable", "Insulated", "Flexible", "Professional"]
ITEMS = {
    "Hand Tools": ["Hammer", "Pliers", "Wrench", "Screwdriver"],
    "Power Tools": ["Drill", "Grinder", "Circular Saw"],
    "Wire & Cable": ["Ground Wire", "Feeder Cable", "Extension Cord"],
    "Conduit & Fittings": ["Conduit", "Coupling", "Junction Box"],
    "Lighting": ["Flood Light", "Work Light", "Ceiling Fixture"],
    "Switches & Outlets": ["Wall Outlet", "Dimmer Switch", "Receptacle"],
    "Circuit Protection": ["Circuit Breaker", "Fuse", "Surge Protector"],
    "Fasteners": ["Anchor", "Threaded Rod", "Deck Screws"],
    "Safety Gear": ["Gloves", "Hard Hat", "Face Shield"],
    "Pipe & Plumbing": ["Pipe", "Ball Valve", "Pipe Hanger"],
    "Testing & Measurement": ["Multimeter", "Clamp Meter", "Tape Measure"],
}
USES = [
    "installing equipment in commercial buildings",
    "quick repairs around the house",
    "wiring new homes and apartments",
    "outdoor work in rain and snow",
    "maintaining industrial machines",
    "mounting fixtures on concrete walls",
    "tight spaces behind finished drywall",
    "running metal pipe through ceilings",
]
BENEFITS = [
    "Resists rust and corrosion",
    "Comfortable to hold all day",
    "Fits most standard sizes",
    "Sealed against dust and water",
    "Installs without special tools",
    "Protects against electric shock",
    "Backed by a lifetime warranty",
    "Made for daily use on busy sites",
]


class Command(BaseCommand):
    help = "Load the sample products, and optionally add generated ones to test at scale."

    def add_arguments(self, parser):
        parser.add_argument(
            "--count",
            type=int,
            default=0,
            help="Add generated products until the catalog has this many in total.",
        )

    def handle(self, *args, **options):
        added = load_sample_products()
        self.stdout.write(f"Added {added} sample products.")

        missing = options["count"] - Product.objects.count()
        if missing > 0:
            self.stdout.write(f"Generating {missing} products...")
            generate_products(missing)

        # Give the query planner fresh statistics instead of waiting for autovacuum.
        with connection.cursor() as cursor:
            cursor.execute("ANALYZE")
        self.stdout.write(f"The catalog has {Product.objects.count()} products.")


@transaction.atomic
def load_sample_products():
    """Add the sample products that aren't in the catalog yet. Return how many were added."""
    samples = json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))
    existing = set(
        Product.objects.filter(name__in=[sample["name"] for sample in samples]).values_list(
            "name", flat=True
        )
    )
    new = [sample for sample in samples if sample["name"] not in existing]
    for sample in new:
        product = Product.objects.create(
            name=sample["name"],
            description=sample["description"],
            category=get_or_create_named(Category, sample["category"]),
        )
        product.tags.set([get_or_create_named(Tag, name) for name in sample["tags"]])
    return len(new)


def get_or_create_named(model, name):
    return model.objects.get_or_create(slug=slugify(name), defaults={"name": name})[0]


def generate_products(count):
    """Add made-up products in batches. Some words and tags are common and others rare."""
    rng = random.Random(count)  # the same count always gives the same products
    categories = [(get_or_create_named(Category, name), items) for name, items in ITEMS.items()]
    tags = list(Tag.objects.order_by("id"))
    tag_weights = [1 / position**1.5 for position in range(1, len(tags) + 1)]

    for start in range(0, count, BATCH_SIZE):
        batch = [generate_product(rng, categories) for _ in range(min(BATCH_SIZE, count - start))]
        with transaction.atomic():
            products = Product.objects.bulk_create(batch)
            Product.tags.through.objects.bulk_create(
                Product.tags.through(product=product, tag=tag)
                for product in products
                for tag in set(rng.choices(tags, tag_weights, k=rng.randint(0, 5)))
            )


def generate_product(rng, categories):
    category, items = rng.choice(categories)
    material, style, item = rng.choice(MATERIALS), rng.choice(STYLES), rng.choice(items)
    return Product(
        name=f"{style} {material} {item}",
        description=(
            f"{material} {item.lower()} for {rng.choice(USES)}. "
            f"{rng.choice(BENEFITS)}. Model K{rng.randrange(100_000):05}."
        ),
        category=category,
    )
