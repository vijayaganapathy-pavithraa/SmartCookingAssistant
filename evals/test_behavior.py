import json
import unittest
from app import app

class TestBehaviorCookingAssistant(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        self.client = app.test_client()
        
        # Load a default active recipe for cross-referencing
        self.test_recipe = {
            "title": "Classic Tomato Garlic Pasta",
            "ingredients": [
                {"name": "Roma Tomato", "quantity": "3", "unit": "whole"},
                {"name": "Fresh Garlic", "quantity": "4", "unit": "cloves"}
            ],
            "steps": ["Chop tomato", "Mince garlic", "Sauté"]
        }
        self.client.post('/api/active-recipe',
                         data=json.dumps(self.test_recipe),
                         content_type='application/json')

    def test_high_confidence_ingredient(self):
        """Test high confidence detection (>0.85) does not require manual confirmation."""
        payload = {"simulated_hint": "tomato"}
        response = self.client.post('/api/detect-ingredient',
                                    data=json.dumps(payload),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        
        self.assertEqual(data['name'], "Roma Tomato")
        self.assertGreaterEqual(data['confidence'], 0.85)
        self.assertFalse(data['requires_confirmation'])
        self.assertTrue(data['needed_for_recipe'])
        self.assertEqual(data['recipe_quantity'], "3 whole")
        self.assertIn("reasoning", data)
        self.assertIsInstance(data['reasoning'], str)
        self.assertTrue(len(data['reasoning']) > 0)

    def test_low_confidence_ingredient(self):
        """Test low confidence detection (<0.85) requires safety confirmation."""
        payload = {"simulated_hint": "unclear"}
        response = self.client.post('/api/detect-ingredient',
                                    data=json.dumps(payload),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        
        self.assertEqual(data['name'], "Unidentified Leafy Herb")
        self.assertLess(data['confidence'], 0.85)
        self.assertTrue(data['requires_confirmation'])
        self.assertFalse(data['needed_for_recipe']) # Leafy herb not in garlic pasta recipe
        self.assertIn("reasoning", data)
        self.assertIn("focus", data['reasoning'].lower())

    def test_missing_recipe_ingredient_scan(self):
        """Test scanning onion (not in pasta recipe) correctly marks needed_for_recipe=False."""
        payload = {"simulated_hint": "onion"}
        response = self.client.post('/api/detect-ingredient',
                                    data=json.dumps(payload),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        
        self.assertEqual(data['name'], "Red Onion")
        self.assertFalse(data['needed_for_recipe'])
        self.assertEqual(data['recipe_quantity'], "N/A (Not in recipe)")

    def test_empty_scan_payload(self):
        """Test scanning with missing payload returns bad request."""
        response = self.client.post('/api/detect-ingredient',
                                    data=json.dumps({}),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 400)

if __name__ == '__main__':
    unittest.main()
