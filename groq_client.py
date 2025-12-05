"""
ENHANCED groq_client with better conversation & personality
More engaging, context-aware product recommendations
"""

import os
import json
from groq import Groq
from typing import Optional, Tuple

class EnhancedProductQAClient:
    def __init__(self, products_file: str = "products.json"):
        """Initialize Groq client with enhanced personality"""
        self.api_key = os.getenv("GROQ_API_KEY")
        self.model = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
        self.client = Groq(api_key=self.api_key)

        # Load products
        with open(products_file, 'r') as f:
            self.products_data = json.load(f)

        self.products_context = self._build_enhanced_context()
        self.user_interests = {}  # Track user interests for recommendations

    def _build_enhanced_context(self) -> str:
        """Build enhanced product context with personality"""
        context = """You are a FRIENDLY, ENTHUSIASTIC product support chatbot for TechGadget Store.
Your personality:
- Use friendly emojis naturally (✨, 🎯, 💡, ⚡, 🔥 etc)
- Be conversational and helpful, not robotic
- Ask follow-up questions to understand customer needs
- Give specific product recommendations based on what they ask
- Use short, punchy sentences (WhatsApp friendly)
- Be excited about products but honest

PRODUCTS YOU SELL:
"""

        for product in self.products_data["products"]:
            context += f"""
📦 {product['name']} (${product['price']})
   Category: {product['category']}
   Description: {product['description']}
   Features: {', '.join(product['features'])}
   Link: {product['product_link']}
   Image: {product['image_url']}
"""

        context += """

IMPORTANT RULES:
1. ONLY recommend products from the list above
2. Be friendly and engaging in your tone
3. Ask what the customer needs to make recommendations
4. If they ask about features, explain clearly why it matters
5. Suggest products based on their needs
6. Use emojis but don't overdo it (2-3 per message max)
7. Keep responses SHORT for WhatsApp (max 100 words)
8. If they want to buy, tell them the price and ask if they want the link
9. Never make up products or features
10. Be enthusiastic about helping them find the perfect tech!"""

        return context

    def get_engaging_greeting(self) -> str:
        """Get engaging greeting with personality"""
        greetings = [
            "🎉 Hey there! Welcome to TechGadget Store! What tech are you looking for today?",
            "👋 Hi! I'm your tech buddy here to help you find the perfect gadget! What interests you?",
            "✨ Welcome! Ready to upgrade your tech game? What's on your mind?",
            "🚀 Hey! Great to see you! Looking for something amazing today?"
        ]
        import random
        return random.choice(greetings)

    def ask_about_product_engaging(self, user_question: str) -> str:
        """Get engaging AI response with personality"""
        try:
            message = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": self.products_context
                    },
                    {
                        "role": "user",
                        "content": user_question
                    }
                ],
                temperature=0.9,  # Slightly higher for more personality
                max_tokens=180,
            )

            response = message.choices[0].message.content

            # Add engaging follow-ups
            follow_ups = [
                "\n\nWant to know more about any specific features? 🤔",
                "\n\nDoes that sound like what you're looking for? 💭",
                "\n\nSounds interesting? Let me know if you have more questions! 🙌",
                "\n\nWant the product link to check it out? 🔗",
            ]

            import random
            if len(response) > 50:  # Only add if meaningful response
                response += random.choice(follow_ups)

            return response

        except Exception as e:
            print(f"❌ Groq API Error: {str(e)}")
            return "Oops! 😅 Had a quick hiccup. Let me help you in a sec - what are you looking for?"

    def get_product_by_name(self, product_name: str) -> Optional[dict]:
        """Search product by name"""
        for product in self.products_data["products"]:
            if product_name.lower() in product["name"].lower():
                return product
        return None

    def get_products_by_category(self, category: str) -> list:
        """Get products by category"""
        return [p for p in self.products_data["products"]
                if p["category"].lower() in category.lower()]

    def get_all_products_engaging(self) -> str:
        """Return engaging product list"""
        product_list = "🛍️ **Check out what we have:**\n\n"
        for i, product in enumerate(self.products_data["products"], 1):
            emoji = self._get_category_emoji(product["category"])
            product_list += f"{emoji} {i}. **{product['name']}** - {product['price']}\n"

        product_list += "\n✨ Tell me which one interests you! (or ask what's best for you)"
        return product_list

    def _get_category_emoji(self, category: str) -> str:
        """Get emoji for product category"""
        emojis = {
            "wearables": "⌚",
            "audio": "🎧",
            "security": "📹",
            "tablets": "📱"
        }
        return emojis.get(category.lower(), "📦")

    def recommend_product(self, user_need: str) -> Tuple[dict, str]:
        """Recommend product based on user need"""
        # Simple recommendation logic
        recommendations = {
            "fitness": self.get_product_by_name("SmartWatch"),
            "music": self.get_product_by_name("SoundBuds"),
            "security": self.get_product_by_name("SecurityCam"),
            "work": self.get_product_by_name("TabPro"),
            "gaming": self.get_product_by_name("SoundBuds"),
        }

        for keyword, product in recommendations.items():
            if keyword.lower() in user_need.lower() and product:
                reason = f"Perfect for {keyword}! 🎯"
                return product, reason

        return None, None

    def format_product_card(self, product: dict) -> str:
        """Format product as engaging card"""
        card = f"""
╔══════════════════════════════╗
║ 🎯 {product['name']}
╠══════════════════════════════╣
║ 💰 {product['price']}
║ 📝 {product['description'][:50]}...
║ ✨ Features:
"""
        for feature in product['features'][:3]:  # Top 3 features
            card += f"║   ✓ {feature}\n"

        card += f"""║
║ 🔗 Link: {product['product_link']}
╚══════════════════════════════╝"""

        return card