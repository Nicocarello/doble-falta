import secrets
import string
import subprocess
from playwright.sync_api import sync_playwright

REPO = "Nicocarello/doble-falta"
SECRET_NAME = "TENNIS_API_KEY"  # Cambialo si tu secret en este repo tiene otro nombre


def generate_credentials() -> tuple[str, str]:
    rand_id = secrets.token_hex(6)
    email = f"doblefalta_news_{rand_id}@gmail.com"
    alphabet = string.ascii_letters + string.digits
    password = "".join(secrets.choice(alphabet) for _ in range(14))
    return email, password


def fetch_new_api_key(email: str, password: str) -> str:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        # 1. Crear cuenta nueva independiente
        page.goto("https://api-tennis.com/register", wait_until="networkidle")
        page.fill('form#register input[name="email"]', email)
        page.fill('form#register input[name="password"]', password)
        page.fill('form#register input[name="passwordAgain"]', password)
        page.click('form#register button[type="submit"]')
        page.wait_for_load_state("networkidle")

        # 2. Iniciar sesión si no redirige directo al panel
        key_selector = "p.w-100.text-center.text-break"
        if page.locator(key_selector).count() == 0:
            page.goto("https://api-tennis.com/login", wait_until="networkidle")
            page.fill('input[name="email"]', email)
            page.fill('input[name="password"]', password)
            page.click('button[type="submit"]')
            page.wait_for_load_state("networkidle")

        # 3. Extraer la nueva API Key
        key_locator = page.locator(key_selector).first
        key_locator.wait_for(state="visible", timeout=15000)
        api_key = key_locator.inner_text().strip()

        browser.close()

        if len(api_key) != 64 or " " in api_key:
            raise ValueError(f"El texto extraído no parece una API key válida: '{api_key}'")

        return api_key


def update_github_secret(api_key: str) -> None:
    subprocess.run(
        ["gh", "secret", "set", SECRET_NAME, "--repo", REPO, "--body", api_key],
        check=True,
    )
    print(f"Secreto {SECRET_NAME} actualizado correctamente en {REPO}.")


if __name__ == "__main__":
    email, password = generate_credentials()
    print(f"Creando cuenta temporal independiente: {email}")
    new_key = fetch_new_api_key(email, password)
    update_github_secret(new_key)
