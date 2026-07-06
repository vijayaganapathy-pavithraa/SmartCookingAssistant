import base64
import io
import random
from PIL import Image

# Predefined fallback ingredients for Simulation Mode
MOCK_INGREDIENTS = {
    "tomato": {
        "name": "Roma Tomato",
        "confidence": 0.95,
        "category": "Vegetable",
        "description": "A firm, elongated tomato variety widely used in sauces, salads, and cooking.",
        "usage": [
            "Provides acidity and body to gravies and sauces.",
            "Can be sautéed, roasted, or eaten raw.",
            "Rich in Lycopene and Vitamin C."
        ],
        "cooking_tip": "Core the tomato, then dice or slice as specified. Cook with onions in a hot pan until softened to create a rich flavor base.",
        "reasoning": "Identified by its distinctive elongated plum shape, smooth glossy red skin, and firm structure matching a Roma tomato."
    },
    "garlic": {
        "name": "Fresh Garlic",
        "confidence": 0.92,
        "category": "Herb / Spice",
        "description": "A pungent bulbous herb known for its intense flavor and aroma.",
        "usage": [
            "Provides a strong aromatic base for almost all savory dishes.",
            "Sauté in oil or butter to release essential oils.",
            "Boosts immune health and reduces blood pressure."
        ],
        "cooking_tip": "Peel and crush or mince. Sauté in oil on low-medium heat for 1-2 minutes until aromatic, but be careful not to burn it (burnt garlic turns bitter).",
        "reasoning": "Detected a small bulb shape with clustered segments (cloves) covered in dry paper-like white skin."
    },
    "onion": {
        "name": "Red Onion",
        "confidence": 0.94,
        "category": "Vegetable",
        "description": "A mild-to-sharp flavored bulbous vegetable, crucial in creating a flavor foundation.",
        "usage": [
            "Forms the flavor base (aromatics) for stews, curries, and stir-fries.",
            "Adds sweetness when caramelized slowly.",
            "High in antioxidants and vitamin B."
        ],
        "cooking_tip": "Peel, cut off the root, and dice. Sauté in oil with a pinch of salt until translucent (about 5 mins) or golden brown for caramelization.",
        "reasoning": "Detected globose bulb with concentric purplish-red skin layers and visible roots."
    },
    "chili": {
        "name": "Chili Powder",
        "confidence": 0.88,
        "category": "Spice",
        "description": "Ground dried red chilies, used to add heat and rich red color to dishes.",
        "usage": [
            "Adds spiciness and warm flavor notes.",
            "Helps balance sweetness and acidity in dishes.",
            "Contains capsaicin which boosts metabolism."
        ],
        "cooking_tip": "Add along with other dry spices. Cook in oil briefly to toasted perfection, but ensure there is liquid or vegetables to prevent burning.",
        "reasoning": "Recognized by its fine, brick-red powdered texture showing small granules and no visible moisture."
    },
    "salt": {
        "name": "Table Salt",
        "confidence": 0.99,
        "category": "Seasoning",
        "description": "A mineral essential for life, used as the fundamental flavor enhancer in cooking.",
        "usage": [
            "Enhances all other natural flavors in a dish.",
            "Draws out moisture from vegetables (like onions and mushrooms).",
            "Essential for preserving foods."
        ],
        "cooking_tip": "Sprinkle evenly. Add in small increments during different cooking stages. Taste as you go to avoid over-salting.",
        "reasoning": "Identified highly reflective, fine crystalline white grains with a uniform dry texture."
    },
    "potato": {
        "name": "Russet Potato",
        "confidence": 0.91,
        "category": "Vegetable",
        "description": "A starchy, versatile tuber ideal for baking, mashing, boiling, or frying.",
        "usage": [
            "Thickens soups and stews due to high starch content.",
            "Absorbs surrounding flavors during slow cooking.",
            "Good source of potassium and carbohydrates."
        ],
        "cooking_tip": "Wash, peel, and cut into cubes of uniform size so they cook evenly. Add to boiling stews or roast in a preheated oven.",
        "reasoning": "Classified by its brown, netted, rough skin and large oblong shape characteristic of russet potatoes."
    },
    "chicken": {
        "name": "Raw Chicken Breast",
        "confidence": 0.96,
        "category": "Poultry",
        "description": "Uncooked lean chicken breast meat. Extremely high risk of cross-contamination and bacterial growth if handled incorrectly.",
        "usage": [
            "Primary protein component in main dishes.",
            "Absorbs marinades and herbs rapidly.",
            "Highly perishable and must be cooked fully."
        ],
        "cooking_tip": "Prepare on a dedicated plastic cutting board. Sauté, bake, or grill until internal temperature reaches 165°F (74°C) to kill bacteria.",
        "reasoning": "Identified pale pink, fibrous muscle fibers with no outer glossy skin, typical of uncooked raw chicken breast."
    },
    "unclear_low": {
        "name": "Unknown Visual Object",
        "confidence": 0.35,
        "category": "Unknown",
        "description": "An object that cannot be resolved due to extreme blurring, low light, or camera distance.",
        "usage": [],
        "cooking_tip": "Reposition and adjust lighting.",
        "reasoning": "The visual inputs show low-frequency noise and high motion blur. Bounding contours cannot be isolated. Confidence is 35%."
    },
    "unclear": {
        "name": "Unidentified Leafy Herb",
        "confidence": 0.62,
        "category": "Herb",
        "description": "A green leafy herb, but the camera capture quality makes it difficult to distinguish.",
        "usage": [
            "Used to garnish dishes or infuse flavors.",
            "Could be cilantro, parsley, or celery leaves."
        ],
        "cooking_tip": "Check the aroma. If it smells like citrus/soap, it is cilantro. If clean/earthy, it is parsley. Do not add to recipe until sure.",
        "reasoning": "Image is slightly out of focus with high reflections. Green serrated leaves are visible, but lack fine venation details needed to distinguish parsley from cilantro. Confidence is low (62%)."
    }
}

def detect_ingredient(image_b64, filename, simulated_hint, has_gemini, active_recipe):
    """
    Classifies ingredients using Gemini Vision API or Local Mock Database.
    Applies safety rules: confidence rejections and uncooked meat warnings.
    """
    
    # Helper to check matching ingredient in the active recipe
    def find_recipe_match(ingredient_name):
        if not active_recipe or not active_recipe.get("ingredients"):
            return None
            
        ing_name_lower = ingredient_name.lower()
        for ing in active_recipe["ingredients"]:
            ring_name = ing["name"].lower()
            if ring_name in ing_name_lower or ing_name_lower in ring_name:
                return ing
        return None

    # 1. Gemini AI Flow
    if has_gemini and image_b64:
        try:
            import google.generativeai as genai
            
            # Decode base64 image
            if "," in image_b64:
                image_b64 = image_b64.split(",")[1]
            image_bytes = base64.b64decode(image_b64)
            img = Image.open(io.BytesIO(image_bytes))

            prompt = f"""
            You are the Smart Cooking Assistant, a friendly and safety-conscious AI guide. Your target users are youngsters living alone for the first time who need encouraging, easy-to-follow guidance.
            
            Identify the cooking ingredient shown in this image.
            Provide detailed information. You must format your response strictly as a JSON object with the following schema:
            {{
                "name": "Official Ingredient Name",
                "confidence": 0.85,
                "category": "Spice, Vegetable, Herb, Meat, Poultry, Fish, Seasoning, Grain, etc.",
                "description": "Short explanation of what this ingredient is.",
                "usage": [
                    "Point 1 about its cooking purpose",
                    "Point 2 about its flavor contribution",
                    "Point 3 about nutrition or culinary role"
                ],
                "cooking_tip": "Direct guidance on how to chop, spice, prepare, or cook this ingredient.",
                "reasoning": "Detailed visual explanation of why you identified this ingredient (key colors, shapes, textures)."
            }}
            
            Keep the "name" concise and clear (e.g. "Roma Tomato", "Cumin", "Garlic", "Salt").
            Be encouraging, educational, and safety-conscious in your tips.
            Return ONLY the valid JSON, no markdown blocks.
            """

            model = genai.GenerativeModel('gemini-2.5-flash')
            response = model.generate_content([prompt, img])
            text_response = response.text.strip()
            
            # Clean markdown code blocks
            if text_response.startswith("```json"):
                text_response = text_response.split("```json")[1].split("```")[0].strip()
            elif text_response.startswith("```"):
                text_response = text_response.split("```")[1].split("```")[0].strip()

            result = json.loads(text_response)
            
            # Enforce strict confidence rejection limit (<0.50)
            confidence = result.get("confidence", 1.0)
            if confidence < 0.50:
                return {
                    "rejected": True,
                    "error": "Unknown ingredient. The visual inputs are too unclear to identify this safely. Please adjust lighting/alignment and try scanning again."
                }

            # Enforce safety confirmation flag (<0.85)
            result["requires_confirmation"] = confidence < 0.85
            result["rejected"] = False

            # Inject uncooked food safety warnings (Meat, Poultry, Fish)
            cat = result.get("category", "").lower()
            if any(k in cat for k in ["meat", "poultry", "fish"]):
                safe_warn = "⚠️ Safety Warning: Wash hands and all surfaces thoroughly after handling raw meat/poultry/fish to prevent cross-contamination. "
                if "poultry" in cat:
                    safe_warn += "Ensure poultry reaches a safe internal temperature of 165°F (74°C). "
                elif "fish" in cat:
                    safe_warn += "Ensure fish reaches a safe internal temperature of 145°F (63°C). "
                else:
                    safe_warn += "Ensure red meats reach a safe internal temperature of 145°F (63°C). "
                result["cooking_tip"] = safe_warn + result.get("cooking_tip", "")

            # Cross-reference with active recipe
            match = find_recipe_match(result["name"])
            if match:
                result["needed_for_recipe"] = True
                result["recipe_quantity"] = f"{match['quantity']} {match['unit']}".strip()
                result["how_to_add"] = f"Measure {match['quantity']} {match['unit']} of {result['name']}. {result['cooking_tip']}"
            else:
                result["needed_for_recipe"] = False
                result["recipe_quantity"] = "N/A (Not in recipe)"
                result["how_to_add"] = f"This ingredient is not listed in the current recipe. You can set it aside or add to taste if suitable. Preparation tip: {result['cooking_tip']}"

            return result

        except Exception as e:
            print(f"Gemini Vision call failed: {e}. Falling back to simulation mode.")

    # 2. Local Simulation / Mock Flow
    target_key = None
    if simulated_hint:
        target_key = simulated_hint
    elif filename:
        for key in MOCK_INGREDIENTS.keys():
            if key in filename.lower():
                target_key = key
                break

    if not target_key or target_key not in MOCK_INGREDIENTS:
        recipe_ing_names = [ing["name"].lower() for ing in active_recipe.get("ingredients", [])]
        matched_keys = [k for k in MOCK_INGREDIENTS.keys() if any(k in ring for ring in recipe_ing_names) and k != "unclear_low"]
        
        if matched_keys:
            target_key = random.choice(matched_keys)
        else:
            # Avoid picking the rejected mock by default
            keys = [k for k in MOCK_INGREDIENTS.keys() if k != "unclear_low"]
            target_key = random.choice(keys)

    mock_data = MOCK_INGREDIENTS[target_key].copy()
    confidence = mock_data.get("confidence", 1.0)
    
    # Enforce strict confidence rejection limit (<0.50)
    if confidence < 0.50:
        return {
            "rejected": True,
            "error": "Unknown ingredient. The visual inputs are too unclear to identify this safely. Please adjust lighting/alignment and try scanning again."
        }

    # Enforce safety confirmation flag (<0.85)
    mock_data["requires_confirmation"] = confidence < 0.85
    mock_data["rejected"] = False

    # Inject uncooked food safety warnings (Meat, Poultry, Fish)
    cat = mock_data.get("category", "").lower()
    if any(k in cat for k in ["meat", "poultry", "fish"]):
        safe_warn = "⚠️ Safety Warning: Wash hands and all surfaces thoroughly after handling raw meat/poultry/fish to prevent cross-contamination. "
        if "poultry" in cat:
            safe_warn += "Ensure poultry reaches a safe internal temperature of 165°F (74°C). "
        elif "fish" in cat:
            safe_warn += "Ensure fish reaches a safe internal temperature of 145°F (63°C). "
        else:
            safe_warn += "Ensure red meats reach a safe internal temperature of 145°F (63°C). "
        mock_data["cooking_tip"] = safe_warn + mock_data.get("cooking_tip", "")

    # Cross-reference with active recipe
    match = find_recipe_match(mock_data["name"])
    if match:
        mock_data["needed_for_recipe"] = True
        mock_data["recipe_quantity"] = f"{match['quantity']} {match['unit']}".strip()
        mock_data["how_to_add"] = f"Measure {match['quantity']} {match['unit']} of {mock_data['name']}. {mock_data['cooking_tip']}"
    else:
        mock_data["needed_for_recipe"] = False
        mock_data["recipe_quantity"] = "N/A (Not in recipe)"
        mock_data["how_to_add"] = f"This ingredient is not listed in the current recipe. You can set it aside or add to taste if suitable. Preparation tip: {mock_data['cooking_tip']}"

    return mock_data
