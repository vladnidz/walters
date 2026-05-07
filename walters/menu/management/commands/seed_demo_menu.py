from django.core.management.base import BaseCommand

from walters.manager.simulation import ensure_default_pricing_rules
from walters.menu.models import MenuItem

DISHES = [
    # Appetizers (8)
    {
        "name": "Bruschetta al Pomodoro",
        "category": "Appetizers",
        "price": "8.50",
        "description": "Toasted bread with fresh tomatoes, garlic, and basil",
    },
    {
        "name": "Crispy Calamari",
        "category": "Appetizers",
        "price": "12.00",
        "description": "Lightly battered calamari with lemon aioli",
    },
    {
        "name": "Shrimp Cocktail",
        "category": "Appetizers",
        "price": "14.50",
        "description": "Chilled shrimp with house cocktail sauce",
    },
    {
        "name": "Spinach & Artichoke Dip",
        "category": "Appetizers",
        "price": "10.00",
        "description": "Warm creamy dip served with pita chips",
    },
    {
        "name": "Buffalo Chicken Wings",
        "category": "Appetizers",
        "price": "13.50",
        "description": "Classic wings with blue cheese dipping sauce",
    },
    {
        "name": "Cheese Board",
        "category": "Appetizers",
        "price": "16.00",
        "description": "Selection of artisan cheeses with crackers and jam",
    },
    {
        "name": "Stuffed Mushrooms",
        "category": "Appetizers",
        "price": "9.50",
        "description": "Portobello mushrooms stuffed with crab and cream cheese",
    },
    {
        "name": "Spring Rolls",
        "category": "Appetizers",
        "price": "8.00",
        "description": "Crispy vegetable spring rolls with sweet chili sauce",
    },
    # Soups (5)
    {
        "name": "French Onion Soup",
        "category": "Soups",
        "price": "9.00",
        "description": "Classic caramelized onion soup with Gruyère crouton",
    },
    {
        "name": "Lobster Bisque",
        "category": "Soups",
        "price": "13.00",
        "description": "Rich and creamy lobster bisque with chive cream",
    },
    {
        "name": "Minestrone",
        "category": "Soups",
        "price": "8.50",
        "description": "Hearty Italian vegetable soup with pasta",
    },
    {
        "name": "Cream of Mushroom",
        "category": "Soups",
        "price": "8.00",
        "description": "Velvety mushroom soup with truffle oil",
    },
    {
        "name": "Tom Yum",
        "category": "Soups",
        "price": "10.50",
        "description": "Spicy Thai soup with lemongrass and shrimp",
    },
    # Salads (5)
    {
        "name": "Caesar Salad",
        "category": "Salads",
        "price": "11.00",
        "description": "Romaine, parmesan, croutons with house Caesar dressing",
    },
    {
        "name": "Greek Salad",
        "category": "Salads",
        "price": "10.50",
        "description": "Tomatoes, olives, cucumber, feta, red onion",
    },
    {
        "name": "Caprese",
        "category": "Salads",
        "price": "12.00",
        "description": "Fresh mozzarella, heirloom tomatoes, basil, balsamic",
    },
    {
        "name": "Arugula & Pear",
        "category": "Salads",
        "price": "11.50",
        "description": "Baby arugula with poached pear, walnuts, gorgonzola",
    },
    {
        "name": "Asian Slaw",
        "category": "Salads",
        "price": "9.50",
        "description": "Napa cabbage, edamame, mandarin, sesame dressing",
    },
    # Main Courses (12)
    {
        "name": "Grilled Ribeye Steak",
        "category": "Mains",
        "price": "42.00",
        "description": "12oz prime ribeye with herb butter and truffle fries",
    },
    {
        "name": "Roasted Chicken",
        "category": "Mains",
        "price": "24.00",
        "description": "Half chicken with roasted vegetables and jus",
    },
    {
        "name": "Pan-Seared Duck Breast",
        "category": "Mains",
        "price": "32.00",
        "description": "Duck breast with cherry reduction and wild rice",
    },
    {
        "name": "Lamb Rack",
        "category": "Mains",
        "price": "38.00",
        "description": "Herb-crusted lamb rack with ratatouille and mint sauce",
    },
    {
        "name": "Beef Tenderloin",
        "category": "Mains",
        "price": "45.00",
        "description": "Filet mignon with bordelaise sauce and pommes purée",
    },
    {
        "name": "Pork Belly",
        "category": "Mains",
        "price": "26.00",
        "description": "Slow-roasted pork belly with apple purée and cabbage",
    },
    {
        "name": "Vegetable Wellington",
        "category": "Mains",
        "price": "22.00",
        "description": "Mushroom and vegetable wellington with red wine sauce",
    },
    {
        "name": "Chicken Parmigiana",
        "category": "Mains",
        "price": "21.00",
        "description": "Breaded chicken with marinara and melted mozzarella",
    },
    {
        "name": "BBQ Baby Back Ribs",
        "category": "Mains",
        "price": "29.00",
        "description": "Full rack with house BBQ sauce and coleslaw",
    },
    {
        "name": "Osso Buco",
        "category": "Mains",
        "price": "34.00",
        "description": "Braised veal shank with gremolata and risotto Milanese",
    },
    {
        "name": "Mushroom Risotto",
        "category": "Mains",
        "price": "19.00",
        "description": "Arborio rice with porcini mushrooms and parmesan",
    },
    {
        "name": "Steak Tartare",
        "category": "Mains",
        "price": "28.00",
        "description": "Hand-cut beef with capers, cornichons, and egg yolk",
    },
    # Pasta & Pizza (8)
    {
        "name": "Spaghetti Carbonara",
        "category": "Pasta & Pizza",
        "price": "17.00",
        "description": "Pancetta, eggs, parmesan, black pepper",
    },
    {
        "name": "Penne Arrabbiata",
        "category": "Pasta & Pizza",
        "price": "15.00",
        "description": "Spicy tomato sauce with garlic and chili flakes",
    },
    {
        "name": "Tagliatelle Bolognese",
        "category": "Pasta & Pizza",
        "price": "18.00",
        "description": "Slow-cooked beef ragù with egg pasta",
    },
    {
        "name": "Lobster Linguine",
        "category": "Pasta & Pizza",
        "price": "32.00",
        "description": "Fresh lobster with cherry tomatoes and white wine",
    },
    {
        "name": "Margherita Pizza",
        "category": "Pasta & Pizza",
        "price": "14.00",
        "description": "San Marzano tomatoes, fior di latte, fresh basil",
    },
    {
        "name": "Truffle Pizza",
        "category": "Pasta & Pizza",
        "price": "22.00",
        "description": "Black truffle, fontina, rosemary, parmesan",
    },
    {
        "name": "Prosciutto & Rocket Pizza",
        "category": "Pasta & Pizza",
        "price": "18.00",
        "description": "Prosciutto di Parma, arugula, shaved parmesan",
    },
    {
        "name": "Four Cheese Pizza",
        "category": "Pasta & Pizza",
        "price": "17.00",
        "description": "Mozzarella, gorgonzola, taleggio, parmesan",
    },
    # Seafood (5)
    {
        "name": "Grilled Salmon",
        "category": "Seafood",
        "price": "26.00",
        "description": "Atlantic salmon with lemon butter and asparagus",
    },
    {
        "name": "Sea Bass en Papillote",
        "category": "Seafood",
        "price": "30.00",
        "description": "Whole sea bass baked in parchment with herbs",
    },
    {
        "name": "Scallops & Risotto",
        "category": "Seafood",
        "price": "34.00",
        "description": "Seared scallops with pea risotto and prawn bisque",
    },
    {
        "name": "Fish & Chips",
        "category": "Seafood",
        "price": "18.00",
        "description": "Beer-battered cod with mushy peas and tartare sauce",
    },
    {
        "name": "Bouillabaisse",
        "category": "Seafood",
        "price": "36.00",
        "description": "Provençal seafood stew with rouille and crusty bread",
    },
    # Desserts (7)
    {
        "name": "Tiramisu",
        "category": "Desserts",
        "price": "9.00",
        "description": "Classic Italian with mascarpone and espresso",
    },
    {
        "name": "Crème Brûlée",
        "category": "Desserts",
        "price": "8.50",
        "description": "Vanilla custard with caramelized sugar crust",
    },
    {
        "name": "Chocolate Lava Cake",
        "category": "Desserts",
        "price": "10.00",
        "description": "Warm chocolate cake with molten center and vanilla ice cream",
    },
    {
        "name": "Cheesecake",
        "category": "Desserts",
        "price": "8.00",
        "description": "New York style with seasonal berry compote",
    },
    {
        "name": "Panna Cotta",
        "category": "Desserts",
        "price": "7.50",
        "description": "Vanilla panna cotta with mango coulis",
    },
    {
        "name": "Profiteroles",
        "category": "Desserts",
        "price": "8.00",
        "description": "Choux pastry with chantilly cream and chocolate sauce",
    },
    {
        "name": "Gelato Selection",
        "category": "Desserts",
        "price": "7.00",
        "description": "Three scoops of seasonal Italian gelato",
    },
    # Drinks (5)
    {
        "name": "Fresh Orange Juice",
        "category": "Drinks",
        "price": "5.00",
        "description": "Freshly squeezed orange juice",
    },
    {
        "name": "Sparkling Water",
        "category": "Drinks",
        "price": "3.50",
        "description": "500ml sparkling mineral water",
    },
    {
        "name": "Espresso",
        "category": "Drinks",
        "price": "3.00",
        "description": "Double shot espresso",
    },
    {
        "name": "House Wine (Glass)",
        "category": "Drinks",
        "price": "8.00",
        "description": "Chef's selection red or white",
    },
    {
        "name": "Craft Beer",
        "category": "Drinks",
        "price": "6.50",
        "description": "Local craft beer, rotating selection",
    },
]


class Command(BaseCommand):
    help = "Seed the database with 55 demo menu items across multiple categories"

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Clear existing menu items before seeding",
        )

    def handle(self, *args, **options):
        if options["clear"]:
            deleted, _ = MenuItem.objects.all().delete()
            self.stdout.write(
                self.style.WARNING(f"Cleared {deleted} existing menu items")
            )

        created = 0
        for dish in DISHES:
            _, was_created = MenuItem.objects.get_or_create(
                name=dish["name"],
                defaults={
                    "description": dish["description"],
                    "price": dish["price"],
                    "category": dish["category"],
                    "available": True,
                },
            )
            if was_created:
                created += 1

        rules_created = ensure_default_pricing_rules()
        already_existed = len(DISHES) - created
        self.stdout.write(
            self.style.SUCCESS(
                f"Done. Created {created} new items ({already_existed} existed). "
                f"Total dishes: {len(DISHES)}. "
                f"Pricing rules created: {rules_created}.",
            ),
        )
