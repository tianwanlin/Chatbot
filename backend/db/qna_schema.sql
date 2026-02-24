-- Create table
CREATE TABLE qna (
    id SERIAL PRIMARY KEY,
    question TEXT NOT NULL,
    answer TEXT NOT NULL
);

-- Insert 10 sample QnA rows
INSERT INTO qna (question, answer) VALUES
('What are the opening hours of the convenience store on weekdays and weekends?', 'The store is open from 7:00 AM to 10:00 PM on weekdays and 8:00 AM to 9:00 PM on weekends.'),
('Does the store offer any loyalty or membership programs for frequent customers?', 'Yes, the store has a loyalty program where you earn points on every purchase that can be redeemed for discounts.'),
('Can I pay using credit cards, debit cards, or mobile payment apps?', 'The store accepts cash, most major credit and debit cards, and mobile payment apps like Apple Pay and Google Pay.'),
('Are there any special promotions or discounts available on snacks and beverages this week?', 'This week, there is a 20% discount on all beverages and buy-one-get-one-free on selected snack items.'),
('Does the store sell household essentials like cleaning products and toiletries?', 'Yes, the store stocks a variety of household essentials including detergents, soaps, toothpaste, and paper products.'),
('Is there a section for fresh food items such as sandwiches, salads, and fruits?', 'Yes, there is a fresh food section with daily-made sandwiches, salads, fruits, and ready-to-eat meals.'),
('Can I order products online and pick them up at the store?', 'Currently, the store does not support online orders, but you can call ahead to check product availability.'),
('Are alcoholic beverages available for purchase and what are the age restrictions?', 'Yes, alcoholic beverages are available, but you must be 21 or older and provide a valid ID for purchase.'),
('Does the store provide any delivery or curbside pickup services for convenience?', 'At this time, the store only offers in-store shopping and does not provide delivery or curbside pickup.'),
('Are there any seasonal items or special products that the store typically stocks during holidays?', 'Yes, the store stocks seasonal products like holiday candies, decorations, and gift items during major holidays.');
