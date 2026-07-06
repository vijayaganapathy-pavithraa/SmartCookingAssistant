import re
import json

def parse_recipe_text_fallback(text):
    """
    Parses recipe text using regular expressions and heuristics.
    """
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    if not lines:
        return {"title": "Unknown Recipe", "ingredients": [], "steps": []}
    
    title = lines[0]
    ingredients = []
    steps = []
    
    current_section = None
    
    for line in lines[1:]:
        lower_line = line.lower()
        clean_header = lower_line.strip(':*#- ')
        
        if clean_header in ["ingredients", "ingredient", "ingredients list", "what you need"]:
            current_section = "ingredients"
            continue
        elif clean_header in ["steps", "step", "instructions", "instruction", "directions", "direction", "method", "methods", "preparation", "prep"]:
            current_section = "steps"
            continue
        
        if current_section == "ingredients":
            # Match quantity like "200 g", "3 whole", "4 cloves", "1 tsp", "1/2 cup"
            match = re.match(r'^([\d\/\.\s\-½⅓¼¾]+)\s*(cloves|clove|cups|cup|tbsp|tsp|g|kg|ml|l|pieces|piece|whole|medium|large|small)?\s+(.+)$', line, re.IGNORECASE)
            if match:
                qty = match.group(1).strip()
                unit = match.group(2).strip() if match.group(2) else ""
                name = match.group(3).strip()
                ingredients.append({"name": name, "quantity": qty, "unit": unit})
            else:
                # Fallback if regex doesn't match clean quantity
                ingredients.append({"name": line, "quantity": "to taste", "unit": ""})
        elif current_section == "steps" or (not current_section and len(steps) > 0):
            # Clean up leading step numbers like "1.", "Step 1:"
            cleaned_step = re.sub(r'^(step\s*\d+[:\.-]?|\d+[:\.-]?)\s*', '', line, flags=re.IGNORECASE).strip()
            steps.append(cleaned_step)
        else:
            # If we don't know where it belongs, check if it looks like an ingredient or step
            if any(char.isdigit() for char in line) and len(line) < 50:
                # Guess ingredient
                match = re.match(r'^([\d\/\.\s\-½⅓¼¾]+)\s*(cloves|clove|cups|cup|tbsp|tsp|g|kg|ml|l|pieces|piece|whole|medium|large|small)?\s+(.+)$', line, re.IGNORECASE)
                if match:
                    ingredients.append({"name": match.group(3).strip(), "quantity": match.group(1).strip(), "unit": match.group(2) or ""})
                else:
                    ingredients.append({"name": line, "quantity": "to taste", "unit": ""})
            else:
                steps.append(line)
                
    if not steps and len(lines) > 2:
        # If no steps detected but we have lines, split lines between ingredients and steps
        half = len(lines) // 2
        ingredients = [{"name": l, "quantity": "as needed", "unit": ""} for l in lines[1:half]]
        steps = lines[half:]

    return {
        "title": title,
        "ingredients": ingredients,
        "steps": steps
    }

def parse_recipe_text_gemini(text, has_gemini):
    """
    Parses recipe text using Gemini API with persona instructions.
    """
    if not has_gemini:
        return parse_recipe_text_fallback(text)
        
    import google.generativeai as genai
    
    prompt = f"""
    You are the Smart Cooking Assistant, a friendly and safety-conscious AI guide. Your target users are youngsters living alone for the first time who need encouraging, easy-to-follow guidance.
    
    Analyze the following cooking recipe text. Extract the recipe details and format them strictly as a JSON object with the following structure:
    {{
        "title": "Name of the Recipe",
        "ingredients": [
            {{"name": "Ingredient Name", "quantity": "Numeric/fraction quantity", "unit": "Unit like g, cup, cloves, tsp, etc. or empty string if not applicable"}}
        ],
        "steps": [
            "Cooking instruction step 1",
            "Cooking instruction step 2"
        ]
    }}
    
    Ensure ingredient names are clear and simplified (e.g. "Roma Tomato" or "Fresh Garlic").
    Write clear, simple steps that are encouraging, avoid culinary jargon, and explain why things are done.
    Return ONLY valid JSON content. Do not include markdown formatting or backticks in the response.

    Recipe Text:
    {text}
    """
    try:
        model = genai.GenerativeModel('gemini-2.5-flash')
        response = model.generate_content(prompt)
        text_response = response.text.strip()
        
        # Clean markdown code blocks if any
        if text_response.startswith("```json"):
            text_response = text_response.split("```json")[1].split("```")[0].strip()
        elif text_response.startswith("```"):
            text_response = text_response.split("```")[1].split("```")[0].strip()
            
        data = json.loads(text_response)
        return data
    except Exception as e:
        print(f"Gemini recipe parsing failed: {e}. Falling back to standard parser.")
        return parse_recipe_text_fallback(text)
