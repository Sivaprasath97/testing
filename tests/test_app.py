import unittest

import mongomock

from app import create_app


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        self.client_db = mongomock.MongoClient()
        self.collection = self.client_db["authentication"]["users"]
        self.app = create_app(users_collection=self.collection)
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def test_get_registration_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn('name="name"', html)
        self.assertIn('name="email"', html)
        self.assertIn('name="address"', html)

    def test_register_valid_user(self):
        response = self.client.post(
            "/register",
            data={
                "name": "  Alice Smith  ",
                "email": "Alice@Example.com",
                "address": "123 Maple Street",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("Registration successful!", response.get_data(as_text=True))

        user = self.collection.find_one({"email": "alice@example.com"})
        self.assertIsNotNone(user)
        self.assertEqual(user["name"], "Alice Smith")
        self.assertEqual(user["address"], "123 Maple Street")
        self.assertIn("created_at", user)

    def test_register_invalid_fields(self):
        response = self.client.post(
            "/register",
            data={"name": "", "email": "not-an-email", "address": ""},
        )
        self.assertEqual(response.status_code, 400)
        html = response.get_data(as_text=True)
        self.assertIn("Name is required.", html)
        self.assertIn("A valid email address is required.", html)
        self.assertIn("Address is required.", html)
        self.assertEqual(self.collection.count_documents({}), 0)

    def test_register_duplicate_email(self):
        self.collection.insert_one(
            {
                "name": "Existing User",
                "email": "dup@example.com",
                "address": "1 Main St",
            }
        )
        response = self.client.post(
            "/register",
            data={
                "name": "Another User",
                "email": "DUP@example.com",
                "address": "2 Main St",
            },
        )
        self.assertEqual(response.status_code, 409)
        self.assertIn(
            "An account with this email is already registered.",
            response.get_data(as_text=True),
        )
        self.assertEqual(self.collection.count_documents({}), 1)


if __name__ == "__main__":
    unittest.main()
