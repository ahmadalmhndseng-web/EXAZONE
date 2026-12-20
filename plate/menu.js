/* ──────────────────────────────────────────────────────────────
   PLATE — editable menu data.
   Change anything here; the slider, thumbnails, cart, allergen
   panel and price maths all read from this single object.

   • price        USD, in dollars (the "Regular" portion price)
   • art          which procedural plate to draw: avocado | burrata | salmon | tagliatelle | strawberry
   • image        optional — path/URL of a real 90° overhead photo (square, plate centred).
                  When set it replaces the drawn plate.
   • name         [line 1, line 2] — line 2 is set in italic
   • portions     price multiplier per portion; non-regular prices round to the nearest $0.50
   ────────────────────────────────────────────────────────────── */
const MENU = {
  currency: 'USD',
  locale: 'en-US',
  taxRate: 0.0825,                       // sales tax
  delivery: { fee: 4.5, freeOver: 60, eta: '30–40 min' },
  pickup:   { eta: '15–20 min', address: '214 Mercer Street, New York' },
  restaurant: {
    story: 'Five dishes. One plate. Nothing to hide behind. Every season the kitchen is allowed exactly five signatures, each one cooked until it earns its place at the centre of the table.',
    hours: [['Mon – Thu', '11:30 – 22:00'], ['Fri – Sat', '11:30 – 23:30'], ['Sun', '12:00 – 21:00']],
    address: '214 Mercer Street, New York',
    phone: '+1 (212) 555 0148',
  },
  portions: [
    { id: 'regular', label: 'Regular', note: 'One plate',        mult: 1 },
    { id: 'large',   label: 'Large',   note: '1½ plates',        mult: 1.4 },
    { id: 'sharing', label: 'Sharing', note: 'Serves two to three', mult: 2.2 },
  ],
  dishes: [
    {
      id: 'avocado-egg', art: 'avocado', image: null,
      name: ['Avocado', '& Egg'], category: 'Brunch', diet: ['Vegetarian'],
      description: 'Smashed Hass avocado on blistered sourdough, a slow-poached egg and chili, lime and flaky salt. Break the yolk; the rest follows.',
      price: 14,
      ingredients: ['Sourdough', 'Hass avocado', 'Poached egg', 'Chili flakes', 'Lime', 'Radish', 'Micro greens', 'Olive oil', 'Sea salt', 'Black pepper'],
      allergens: ['Gluten', 'Egg'],
    },
    {
      id: 'garden-burrata', art: 'burrata', image: null,
      name: ['Garden', 'Burrata'], category: 'Starter', diet: ['Vegetarian'],
      description: 'Hand-pulled burrata surrounded by heirloom tomatoes, basil, pesto and violet blossoms, finished with cold-pressed olive oil.',
      price: 18,
      ingredients: ['Burrata (cow’s milk)', 'Heirloom tomatoes', 'Basil', 'Basil pesto', 'Pine nuts', 'Edible flowers', 'Extra-virgin olive oil', 'Flaky salt', 'Black pepper'],
      allergens: ['Milk', 'Tree nuts'],
    },
    {
      id: 'lemon-butter-salmon', art: 'salmon', image: null,
      name: ['Lemon Butter', 'Salmon'], category: 'Main', diet: ['Pescatarian'],
      description: 'Pan-seared Atlantic salmon in a glossy lemon butter sauce with capers, dill and charred green asparagus.',
      price: 26,
      ingredients: ['Atlantic salmon', 'Cultured butter', 'Lemon', 'Capers', 'Dill', 'Asparagus', 'Dry white wine', 'Sea salt', 'Black pepper'],
      allergens: ['Fish', 'Milk', 'Sulphites'],
    },
    {
      id: 'truffle-tagliatelle', art: 'tagliatelle', image: null,
      name: ['Truffle', 'Tagliatelle'], category: 'Main', diet: ['Vegetarian'],
      description: 'Fresh egg tagliatelle rolled each morning, folded through cultured butter and cream, then buried in black truffle and aged Parmigiano.',
      price: 24,
      ingredients: ['Fresh egg tagliatelle', 'Black summer truffle', 'Parmigiano Reggiano 24 mo.', 'Cultured butter', 'Cream', 'Parsley', 'Black pepper'],
      allergens: ['Gluten', 'Egg', 'Milk'],
    },
    {
      id: 'strawberry-velvet', art: 'strawberry', image: null,
      name: ['Strawberry', 'Velvet'], category: 'Dessert', diet: ['Vegetarian'],
      description: 'A cloud of strawberry mousse with a velvet finish, fresh berries, crimson coulis and shards of white chocolate.',
      price: 9.5,
      ingredients: ['Strawberries', 'Vanilla bean cream', 'Strawberry coulis', 'White chocolate', 'Biscuit crumb', 'Freeze-dried raspberry', 'Mint', 'Icing sugar'],
      allergens: ['Milk', 'Egg', 'Gluten', 'Soy'],
    },
  ],
};
