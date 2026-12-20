import os
import re
import tempfile
import unittest

import app as dore


class DoreSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        dore.DB_PATH = os.path.join(cls.temp_dir.name, "dore-test.sqlite")
        dore.app.config.update(TESTING=True, SECRET_KEY="test-secret")
        cls.client = dore.app.test_client()

    @classmethod
    def tearDownClass(cls):
        cls.temp_dir.cleanup()

    def csrf(self, path):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        match = re.search(rb'name="csrf_token" value="([^"]+)"', response.data)
        self.assertIsNotNone(match, "CSRF token should be rendered")
        return match.group(1).decode()

    def test_public_pages_and_seed_prices(self):
        for path in ["/", "/catalogo", "/servicios", "/servicios/landing-pages", "/servicios/sitios-corporativos", "/precios", "/condiciones", "/cotizador", "/contacto", "/health"]:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)
        response = self.client.get("/precios")
        self.assertIn(b"$65.000", response.data)
        self.assertIn(b"$120.000", response.data)

    def test_quote_submission_and_pdf(self):
        token = self.csrf("/cotizador")
        response = self.client.post("/cotizador", data={
            "csrf_token": token,
            "customer": "Cliente de prueba",
            "category": "restaurantes",
            "style": "Noir",
            "description": "Sitio de prueba para validar el cotizador"
        })
        self.assertEqual(response.status_code, 200)
        match = re.search(rb"DO-[A-F0-9]{24}", response.data)
        self.assertIsNotNone(match)
        quote_id = match.group(0).decode()
        pdf = self.client.get(f"/presupuesto/{quote_id}/pdf")
        self.assertEqual(pdf.status_code, 200)
        self.assertEqual(pdf.mimetype, "application/pdf")
        self.assertTrue(pdf.data.startswith(b"%PDF"))

    def test_contact_form_stores_inquiry(self):
        token = self.csrf("/contacto")
        response = self.client.post("/contacto", data={
            "csrf_token": token,
            "name": "Persona de prueba",
            "email": "prueba@example.com",
            "project_type": "Landing page",
            "description": "Consulta de prueba"
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"IN-", response.data)

    def test_admin_pricing_and_quotes_are_protected(self):
        self.assertIn(self.client.get("/admin/precios").status_code, (302, 303))
        token = self.csrf("/admin")
        login = self.client.post("/admin", data={"csrf_token": token, "password": os.environ.get("ADMIN_PASSWORD", "ci-test-password")})
        self.assertIn(login.status_code, (302, 303))
        self.assertEqual(self.client.get("/admin/precios").status_code, 200)
        self.assertEqual(self.client.get("/admin/presupuestos").status_code, 200)


if __name__ == "__main__":
    unittest.main()
