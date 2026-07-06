import json
import unittest
from app import app, ACTIVE_RECIPE, MOCK_INGREDIENTS

class TestFunctionalCookingAssistant(unittest.TestCase):
    def setUp(self):
        # Configure app for testing
        app.config['TESTING'] = True
        self.client = app.test_client()
        
        # Reset ACTIVE_RECIPE state
        global ACTIVE_RECIPE
        import app as app_module
        app_module.ACTIVE_RECIPE = {
            "title": "No Recipe Loaded",
            "ingredients": [],
            "steps": []
        }

    def test_config_endpoint(self):
        """Test configuration endpoint returns status and is_gemini flag."""
        response = self.client.get('/api/config')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('has_gemini', data)
        self.assertIn('message', data)

    def test_samples_endpoint(self):
        """Test default recipe samples list is loaded."""
        response = self.client.get('/api/samples')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIsInstance(data, list)
        self.assertGreater(len(data), 0)
        self.assertEqual(data[0]['title'], "Classic Tomato Garlic Pasta")

    def test_upload_recipe_text(self):
        """Test recipe text parser correctly extracts structured JSON."""
        recipe_payload = {
            "recipe_text": "Spiced Soup\nIngredients\n2 potatoes\n1 onion\nSteps\n1. Chop ingredients\n2. Boil soup"
        }
        response = self.client.post('/api/upload-recipe', 
                                    data=json.dumps(recipe_payload),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'success')
        recipe = data['recipe']
        self.assertEqual(recipe['title'], "Spiced Soup")
        
        # Check ingredient extraction
        self.assertEqual(len(recipe['ingredients']), 2)
        self.assertEqual(recipe['ingredients'][0]['name'], 'potatoes')
        self.assertEqual(recipe['ingredients'][0]['quantity'], '2')
        self.assertEqual(recipe['ingredients'][1]['name'], 'onion')
        self.assertEqual(recipe['ingredients'][1]['quantity'], '1')
        
        # Check steps extraction
        self.assertEqual(len(recipe['steps']), 2)
        self.assertEqual(recipe['steps'][0], "Chop ingredients")

    def test_active_recipe_session(self):
        """Test active recipe session POST and GET."""
        test_recipe = {
            "title": "Test Salad",
            "ingredients": [
                {"name": "cucumber", "quantity": "1", "unit": "whole"}
            ],
            "steps": ["Slice cucumber", "Serve"]
        }
        
        # Set active recipe
        post_res = self.client.post('/api/active-recipe',
                                    data=json.dumps(test_recipe),
                                    content_type='application/json')
        self.assertEqual(post_res.status_code, 200)
        
        # Get active recipe and verify
        get_res = self.client.get('/api/active-recipe')
        self.assertEqual(get_res.status_code, 200)
        data = json.loads(get_res.data)
        self.assertEqual(data['title'], "Test Salad")
        self.assertEqual(data['ingredients'][0]['name'], "cucumber")

if __name__ == '__main__':
    unittest.main()
