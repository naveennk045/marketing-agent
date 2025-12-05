
import os
import json
from datetime import datetime
from dotenv import load_dotenv
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import Response
from twilio.twiml.messaging_response import MessagingResponse
from twilio.request_validator import RequestValidator
from groq_client import EnhancedProductQAClient
import re

load_dotenv()

# Initialize
app = FastAPI(title="WhatsApp Product Bot - Enhanced", version="2.0.0")
qa_client = EnhancedProductQAClient("products.json")

# Config
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_NUMBER = os.getenv("TWILIO_WHATSAPP_NUMBER")
VERIFICATION_TOKEN = os.getenv("VERIFICATION_TOKEN", "demo_token_123")
DEMO_MODE = os.getenv("DEMO_MODE", "true").lower() == "true"

# Rate limiting
user_requests = {}
RATE_LIMIT = 15

# ========================
# WEBHOOK VERIFICATION
# ========================

@app.get("/")
async def verify_webhook(
        hub_mode: str = None,
        hub_challenge: str = None,
        hub_verify_token: str = None
):
    """Verify WhatsApp webhook"""
    if hub_mode == "subscribe" and hub_verify_token == VERIFICATION_TOKEN:
        return int(hub_challenge)
    raise HTTPException(status_code=403, detail="Invalid verification token")


# ========================
# MAIN MESSAGE HANDLER
# ========================

@app.post("/webhook")
async def handle_whatsapp_message(request: Request):
    """Main webhook handler with enhanced engagement"""

    # Validate Twilio signature
    validator = RequestValidator(TWILIO_AUTH_TOKEN)
    form_data = await request.form()
    twilio_signature = request.headers.get("X-Twilio-Signature", "")

    if not DEMO_MODE:
        if not validator.validate(str(request.url), form_data, twilio_signature):
            raise HTTPException(status_code=403, detail="Invalid Twilio signature")

    # Extract data
    from_number = form_data.get("From", "")
    incoming_message = form_data.get("Body", "").strip()
    media_url = form_data.get("MediaUrl0", None)  # If user sends image
    media_type = form_data.get("MediaContentType0", None)

    # Rate limiting
    if not check_rate_limit(from_number):
        response = MessagingResponse()
        response.message("⏰ Slow down, speed racer! 🏎️ Give me a sec to process your messages.")
        return Response(content=str(response), media_type="application/xml")

    # Route message
    reply_text, image_url = route_message_enhanced(from_number, incoming_message, media_type)

    # Send response
    response = MessagingResponse()

    # Add image if available
    if image_url:
        response.message(reply_text).media(image_url)
    else:
        response.message(reply_text)

    return Response(content=str(response), media_type="application/xml")


# ========================
# ENHANCED MESSAGE ROUTING
# ========================

def route_message_enhanced(user_number: str, message: str, media_type: str = None) -> tuple:
    """Route message and return (text, image_url)"""

    message_lower = message.lower().strip()

    # 1. Greetings
    if message_lower in ["hi", "hello", "hey", "start", "help", "hii", "hiii"]:
        return qa_client.get_engaging_greeting(), None

    # 2. Product list
    elif message_lower in ["products", "list", "show products", "what do you sell", "catalog"]:
        return qa_client.get_all_products_engaging(), None

    # 3. Specific product search with image
    elif any(keyword in message_lower for keyword in ["smartwatch", "watch", "fitnes"]):
        product = qa_client.get_product_by_name("SmartWatch Pro X")
        if product:
            return format_product_with_image(product), product["image_url"]

    elif any(keyword in message_lower for keyword in ["earbuds", "headphone", "audio", "music", "sound"]):
        product = qa_client.get_product_by_name("SoundBuds Ultra")
        if product:
            return format_product_with_image(product), product["image_url"]

    elif any(keyword in message_lower for keyword in ["camera", "security", "monitor"]):
        product = qa_client.get_product_by_name("SecurityCam AI Pro")
        if product:
            return format_product_with_image(product), product["image_url"]

    elif any(keyword in message_lower for keyword in ["tablet", "ipad", "tab", "display"]):
        product = qa_client.get_product_by_name("TabPro 12")
        if product:
            return format_product_with_image(product), product["image_url"]

    # 4. Buy/Order intent
    elif any(keyword in message_lower for keyword in ["buy", "order", "purchase", "apply", "interested", "want"]):
        return handle_purchase_engaging(message), None

    # 5. Help/Recommendation
    elif any(keyword in message_lower for keyword in ["help", "recommend", "suggest", "best", "which"]):
        return handle_recommendation(message), None

    # 6. General Q&A (use Groq)
    else:
        return qa_client.ask_about_product_engaging(message), None


# ========================
# ENHANCED HANDLERS
# ========================

def format_product_with_image(product: dict) -> str:
    """Format product beautifully for WhatsApp"""
    text = f"""
⭐ **{product['name']}** 
💰 {product['price']}

{product['description']}

✨ **Key Features:**
"""
    for feature in product['features'][:4]:  # Show top 4
        text += f"\n  ✓ {feature}"

    text += f"""

🔗 Shop: {product['product_link']}

Ready to grab it? Type 'buy' or let me know if you have questions! 🎯"""

    return text


def handle_purchase_engaging(message: str) -> str:
    """Handle purchase with engaging tone"""

    # Extract product name
    product_name = extract_product_name(message)

    if product_name:
        product = qa_client.get_product_by_name(product_name)
        if product:
            return f"""🎉 **Awesome choice!** {product['name']}

💰 Price: {product['price']}
📦 In stock & ready to ship!

🛒 **Get it here:** {product['product_link']}

Any questions before you buy? I'm here to help! 💬"""

    # Generic buy response if product not identified
    return """🛒 Which one caught your eye?

⌚ SmartWatch Pro X - $199.99
🎧 SoundBuds Ultra - $149.99
📹 SecurityCam AI Pro - $299.99
📱 TabPro 12 - $499.99

Tell me which one and I'll give you the link! 🚀"""


def handle_recommendation(message: str) -> str:
    """Handle recommendation requests"""

    recommendations_map = {
        "fitness": ("SmartWatch Pro X", "📊 Perfect for tracking workouts & health!"),
        "music": ("SoundBuds Ultra", "🎵 Crystal clear audio with ANC!"),
        "security": ("SecurityCam AI Pro", "🔒 Keep your space secure 24/7!"),
        "work": ("TabPro 12", "💼 Great for productivity!"),
        "gaming": ("SoundBuds Ultra", "🎮 Low latency for gaming!"),
        "budget": ("SoundBuds Ultra", "💵 Best value for money!"),
        "premium": ("TabPro 12", "👑 Top of the line!"),
    }

    message_lower = message.lower()

    for keyword, (product_name, reason) in recommendations_map.items():
        if keyword in message_lower:
            product = qa_client.get_product_by_name(product_name)
            if product:
                return f"""{reason}

**{product['name']}** - {product['price']}
{product['description'][:60]}...

Want to see more? Type the product name! 🤩"""

    # Default recommendation
    return """Tell me what you're looking for! 🔍

Are you interested in:
⌚ Fitness tracking?
🎧 Audio & music?
📹 Home security?
💼 Productivity?
🎮 Gaming?
💰 Budget-friendly?

Just let me know! 😊"""


def extract_product_name(message: str) -> str:
    """Extract product name from message"""
    keywords = {
        "smartwatch": "SmartWatch Pro X",
        "watch": "SmartWatch Pro X",
        "earbuds": "SoundBuds Ultra",
        "headphones": "SoundBuds Ultra",
        "audio": "SoundBuds Ultra",
        "music": "SoundBuds Ultra",
        "camera": "SecurityCam AI Pro",
        "security": "SecurityCam AI Pro",
        "monitor": "SecurityCam AI Pro",
        "tablet": "TabPro 12",
        "ipad": "TabPro 12",
        "tab": "TabPro 12",
    }

    message_lower = message.lower()
    for keyword, product_name in keywords.items():
        if keyword in message_lower:
            return product_name

    return None


# ========================
# RATE LIMITING
# ========================

def check_rate_limit(user_number: str) -> bool:
    """Check rate limit"""
    now = datetime.now().timestamp()

    if user_number not in user_requests:
        user_requests[user_number] = []

    user_requests[user_number] = [
        req_time for req_time in user_requests[user_number]
        if now - req_time < 60
    ]

    if len(user_requests[user_number]) >= RATE_LIMIT:
        return False

    user_requests[user_number].append(now)
    return True


# ========================
# PRODUCT LAUNCH (ADMIN)
# ========================

@app.post("/launch-product")
async def launch_product(product_id: str = Form(...)):
    """Admin: Launch product with image"""

    with open("products.json", "r") as f:
        products_data = json.load(f)

    product = next(
        (p for p in products_data["products"] if p["id"] == product_id),
        None
    )

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    launch_message = f"""🚀 **NEW PRODUCT ALERT!** 🚀

{format_product_with_image(product)}"""

    print(f"\n📢 PRODUCT LAUNCH: {product['name']}")
    print(f"Image: {product['image_url']}")
    print(f"Message:\n{launch_message}\n")

    return {
        "status": "success",
        "product": product['name'],
        "image": product['image_url'],
        "timestamp": datetime.now().isoformat()
    }


# ========================
# ADMIN ENDPOINTS
# ========================

@app.get("/admin/products")
async def get_all_products():
    """Get all products"""
    with open("products.json", "r") as f:
        return json.load(f)


@app.get("/admin/status")
async def get_bot_status():
    """Get bot status"""
    return {
        "status": "running ✅",
        "version": "2.0 - Enhanced with Images",
        "mode": "DEMO" if DEMO_MODE else "PRODUCTION",
        "features": [
            "Image support",
            "Engaging conversations",
            "Product recommendations",
            "Rate limiting"
        ],
        "timestamp": datetime.now().isoformat()
    }


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle errors gracefully"""
    print(f"❌ Error: {str(exc)}")
    response = MessagingResponse()
    response.message("Oops! 😅 Something went wrong. Try again in a sec!")
    return Response(content=str(response), media_type="application/xml")


if __name__ == "__main__":
    print("""
    🤖 Enhanced WhatsApp Product Bot Starting...
    
    New Features:
    ✅ Product images in WhatsApp
    ✅ Engaging conversations
    ✅ Smart recommendations
    ✅ Better product discovery
    
    Run: uvicorn main_enhanced.py --reload --host 0.0.0.0 --port 8000
    """)